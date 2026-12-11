#!/usr/bin/env python3
"""
Solana Narrative & New-Pool Risk Radar — zero-dependency backend.

Uses only the Python 3 standard library (http.server + urllib).
Run:  python3 server.py            (then open http://127.0.0.1:8765)

Data sources
------------
* CoinGecko API (core): categories / narrative rotation, Solana-ecosystem
  coins, trending search. Key read from COINGECKO_API_KEY env var only;
  it is never sent to the browser. Plan via COINGECKO_API_PLAN=demo|pro.
* GeckoTerminal API (CoinGecko's on-chain product, keyless public tier):
  new Solana DEX pools — liquidity (reserve), pool age, volume, price
  change, transaction counts. This is the substantive Solana integration:
  every pool shown is a real Solana on-chain pool when live data loads.

Graceful degradation: CoinGecko sections that cannot be fetched live
fall back to clearly-labelled SAMPLE data. The pools section NEVER
falls back to fictional sample pools in normal operation: it serves
fresh real data, clearly-labelled stale real data (stale-while-error,
max 6h, with its fetch timestamp), or an explicit "unavailable"
state with an empty list when GeckoTerminal is rate-limited/down and
no real cache exists. Fictional sample pools appear only when
FORCE_SAMPLE_DATA is explicitly set (offline UI testing).
Nothing here is financial advice; risk scores are a transparent
heuristic for triage, not a recommendation to buy or sell anything.
"""

import json
import os
import statistics
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
SAMPLE_PATH = ROOT / "data" / "sample_data.json"

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8765"))
CACHE_TTL = int(os.environ.get("CACHE_TTL_SECONDS", "60"))
FORCE_SAMPLE = os.environ.get("FORCE_SAMPLE_DATA", "").strip() in ("1", "true", "yes")
HTTP_TIMEOUT = 8

CG_KEY = os.environ.get("COINGECKO_API_KEY", "").strip()
CG_PLAN = os.environ.get("COINGECKO_API_PLAN", "demo").strip().lower()
if CG_PLAN not in ("demo", "pro"):
    CG_PLAN = "demo"
CG_BASE = (
    "https://pro-api.coingecko.com/api/v3"
    if CG_PLAN == "pro"
    else "https://api.coingecko.com/api/v3"
)
GT_BASE = "https://api.geckoterminal.com/api/v2"

# Pools (keyless GeckoTerminal) politeness / degradation knobs.
# Successful pool responses are cached 5 min so page views do not each
# hit the upstream; on upstream failure real cached data may be served
# stale for up to 6h (labelled stale with its timestamp, never "live");
# after a failure the upstream is left alone for a cooldown period
# instead of being retried by every visitor (respects rate limits).
POOLS_CACHE_TTL = int(os.environ.get("POOLS_CACHE_TTL_SECONDS", "300"))
POOLS_STALE_MAX = int(os.environ.get("POOLS_STALE_MAX_SECONDS", str(6 * 3600)))
UPSTREAM_COOLDOWN = int(os.environ.get("UPSTREAM_COOLDOWN_SECONDS", "120"))
DEFAULT_STALE_MAX = 900  # CoinGecko sections: stale-if-error <=15 min

_cache = {}  # url -> {"expires_at": epoch, "fetched_at": epoch, "payload": ...}
_failures = {}  # url -> {"retry_not_before": epoch, "error": Exception}
_url_locks = {}
_locks_guard = threading.Lock()
MAX_UPSTREAM_BYTES = 2_000_000

# --- HTTP hardening (security audit 2026-12-12) ---
CSP = ("default-src 'self'; script-src 'self'; "
       "style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; "
       "connect-src 'self'; font-src 'self' data:; object-src 'none'; "
       "base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
SECURITY_HEADERS = [
    ("Content-Security-Policy", CSP),
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "no-referrer"),
]
_rate = {}  # ip -> [timestamps]
_rate_lock = threading.Lock()
RATE_LIMIT = 60  # API requests per IP per minute


def rate_limited(ip):
    now = time.time()
    with _rate_lock:
        hits = [t for t in _rate.get(ip, []) if now - t < 60]
        hits.append(now)
        _rate[ip] = hits
        if len(_rate) > 10000:
            _rate.clear()
            _rate[ip] = hits
        return len(hits) > RATE_LIMIT


def log_error(context, exc):
    print(f"[error] {context}: {type(exc).__name__}: {exc}", file=sys.stderr)


def _lock_for(url):
    with _locks_guard:
        return _url_locks.setdefault(url, threading.Lock())


def load_env_file():
    """Minimal .env loader (KEY=VALUE lines). Real env vars win."""
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_env_file()
# Re-read after .env load so a local .env works without exporting.
CG_KEY = os.environ.get("COINGECKO_API_KEY", "").strip()
CG_PLAN = os.environ.get("COINGECKO_API_PLAN", "demo").strip().lower()
if CG_PLAN not in ("demo", "pro"):
    CG_PLAN = "demo"
CG_BASE = (
    "https://pro-api.coingecko.com/api/v3"
    if CG_PLAN == "pro"
    else "https://api.coingecko.com/api/v3"
)
HOST = os.environ.get("HOST", HOST)
PORT = int(os.environ.get("PORT", PORT))
FORCE_SAMPLE = os.environ.get("FORCE_SAMPLE_DATA", "").strip() in ("1", "true", "yes")


def fetch_json_meta(url, headers=None, ttl=None, stale_max=DEFAULT_STALE_MAX):
    """GET JSON with cache, throttling and honest stale-while-error.

    Returns (payload, fetched_at_epoch, served_stale).
    - Fresh cache (within ttl): returned without touching upstream.
    - 429: never retried in a tight loop; upstream is left alone for a
      cooldown (Retry-After honoured, clamped), during which callers
      get stale real data if available, else the original error.
    - 5xx / timeout / network: one retry after a short backoff.
    - On failure, real cached data up to stale_max old is returned with
      served_stale=True so callers can label it (never as live).
    - Concurrent requests for the same URL share one upstream call.
    Raises the upstream error when no usable real data exists.
    """
    ttl = CACHE_TTL if ttl is None else ttl
    with _lock_for(url):
        now = time.time()
        hit = _cache.get(url)
        if hit and hit["expires_at"] > now:
            return hit["payload"], hit["fetched_at"], False
        failure = _failures.get(url)
        if failure and failure["retry_not_before"] > now:
            if hit and now - hit["fetched_at"] <= stale_max:
                return hit["payload"], hit["fetched_at"], True
            raise failure["error"]
        last_exc = None
        for attempt in range(2):
            req = urllib.request.Request(
                url,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "long-tail-radar/0.1 (hackathon MVP)",
                    **(headers or {}),
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
                    body = resp.read(MAX_UPSTREAM_BYTES + 1)
                if len(body) > MAX_UPSTREAM_BYTES:
                    raise ValueError("upstream response too large")
                payload = json.loads(body.decode("utf-8"))
                fetched_at = time.time()
                _cache[url] = {
                    "expires_at": fetched_at + ttl,
                    "fetched_at": fetched_at,
                    "payload": payload,
                }
                _failures.pop(url, None)
                return payload, fetched_at, False
            except Exception as exc:  # HTTPError, URLError, timeout, bad JSON
                last_exc = exc
                status = getattr(exc, "code", None)
                if status == 429:
                    retry_after = None
                    hdrs = getattr(exc, "headers", None)
                    if hdrs is not None:
                        try:
                            retry_after = float(hdrs.get("Retry-After"))
                        except (TypeError, ValueError):
                            retry_after = None
                    cooldown = max(UPSTREAM_COOLDOWN, retry_after or 0)
                    cooldown = min(cooldown, 1800)
                    _failures[url] = {
                        "retry_not_before": time.time() + cooldown,
                        "error": exc,
                    }
                    break  # do not hammer a rate-limited upstream
                if status is not None and status < 500:
                    _failures[url] = {
                        "retry_not_before": time.time() + UPSTREAM_COOLDOWN,
                        "error": exc,
                    }
                    break  # permanent client error: retrying will not help
                if attempt == 0:
                    time.sleep(1.0)  # transient 5xx/timeout: one retry
        if last_exc is not None and getattr(last_exc, "code", None) != 429:
            _failures[url] = {
                "retry_not_before": time.time() + UPSTREAM_COOLDOWN,
                "error": last_exc,
            }
        hit = _cache.get(url)
        if hit and time.time() - hit["fetched_at"] <= stale_max:
            return hit["payload"], hit["fetched_at"], True
        raise last_exc


def fetch_json(url, headers=None, ttl=None, stale_max=DEFAULT_STALE_MAX):
    """Payload-only wrapper around fetch_json_meta (CoinGecko sections)."""
    payload, _fetched_at, _stale = fetch_json_meta(
        url, headers, ttl=ttl, stale_max=stale_max
    )
    return payload


def cg_headers():
    if not CG_KEY:
        return {}
    header = "x-cg-pro-api-key" if CG_PLAN == "pro" else "x-cg-demo-api-key"
    return {header: CG_KEY}


def sample():
    return json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))


def num(value):
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------
# Section fetchers. Each returns (data, source) where source is
# "live" or "sample"; failures never raise past this layer.
# --------------------------------------------------------------------------

def fetch_categories():
    url = f"{CG_BASE}/coins/categories?order=market_cap_desc"
    raw, fetched_at, stale = fetch_json_meta(url, cg_headers())
    rows = []
    for c in raw[:12]:
        rows.append(
            {
                "id": c.get("id"),
                "name": c.get("name"),
                "market_cap": num(c.get("market_cap")),
                "market_cap_change_24h": num(c.get("market_cap_change_24h")),
                "volume_24h": num(c.get("volume_24h")),
                # top_3_coins are image URLs in the API; keep only the count.
                "top_coins_count": len(c.get("top_3_coins") or []),
            }
        )
    if not rows:
        raise ValueError("empty categories response")
    return rows, fetched_at, stale


def fetch_solana_coins():
    qs = urllib.parse.urlencode(
        {
            "vs_currency": "usd",
            "category": "solana-ecosystem",
            "order": "market_cap_desc",
            "per_page": 20,
            "page": 1,
            "sparkline": "true",
            "price_change_percentage": "24h,7d",
        }
    )
    raw, fetched_at, stale = fetch_json_meta(f"{CG_BASE}/coins/markets?{qs}", cg_headers())
    rows = []
    for c in raw:
        spark = ((c.get("sparkline_in_7d") or {}).get("price")) or []
        # Down-sample sparkline to ~28 points for a light payload.
        if len(spark) > 28:
            step = len(spark) / 28
            spark = [spark[int(i * step)] for i in range(28)]
        rows.append(
            {
                "id": c.get("id"),
                "name": c.get("name"),
                "symbol": (c.get("symbol") or "").upper(),
                "image": c.get("image"),
                "current_price": num(c.get("current_price")),
                "market_cap": num(c.get("market_cap")),
                "total_volume": num(c.get("total_volume")),
                "price_change_percentage_24h": num(
                    c.get("price_change_percentage_24h_in_currency")
                    or c.get("price_change_percentage_24h")
                ),
                "price_change_percentage_7d_in_currency": num(
                    c.get("price_change_percentage_7d_in_currency")
                ),
                "sparkline_7d": spark,
            }
        )
    if not rows:
        raise ValueError("empty solana-ecosystem response")
    return rows, fetched_at, stale


def fetch_trending():
    raw, fetched_at, stale = fetch_json_meta(f"{CG_BASE}/search/trending", cg_headers())
    rows = []
    for entry in (raw.get("coins") or [])[:10]:
        item = entry.get("item") or {}
        data = item.get("data") or {}
        rows.append(
            {
                "id": item.get("id"),
                "name": item.get("name"),
                "symbol": (item.get("symbol") or "").upper(),
                "market_cap_rank": item.get("market_cap_rank"),
                "price_change_percentage_24h": num(
                    data.get("price_change_percentage_24h", {}).get("usd")
                    if isinstance(data.get("price_change_percentage_24h"), dict)
                    else None
                ),
                "thumb": item.get("thumb"),
            }
        )
    if not rows:
        raise ValueError("empty trending response")
    return rows, fetched_at, stale


def risk_assessment(pool):
    """
    Transparent triage heuristic (0 = fewer visible red flags,
    100 = many). NOT a safety rating and NOT a recommendation.
    Factors: liquidity depth, pool age, volume-vs-liquidity churn,
    24h price swing, transaction count.
    """
    score = 0
    factors = []
    liq = pool.get("reserve_in_usd") or 0
    age = pool.get("age_hours")
    vol = pool.get("volume_usd_h24") or 0
    change = abs(pool.get("price_change_h24") or 0)
    txns = pool.get("txns_h24") or 0

    if liq < 5_000:
        score += 35
        factors.append("very_low_liquidity")
    elif liq < 25_000:
        score += 25
        factors.append("low_liquidity")
    elif liq < 100_000:
        score += 12
        factors.append("thin_liquidity")

    if age is not None:
        if age < 2:
            score += 25
            factors.append("brand_new_pool")
        elif age < 12:
            score += 15
            factors.append("very_young_pool")
        elif age < 48:
            score += 7
            factors.append("young_pool")

    if liq > 0 and vol / liq > 3:
        score += 15
        factors.append("volume_far_exceeds_liquidity")
    elif liq > 0 and vol / liq > 1:
        score += 7
        factors.append("high_churn")

    if change > 100:
        score += 15
        factors.append("extreme_price_swing_24h")
    elif change > 40:
        score += 9
        factors.append("large_price_swing_24h")
    elif change > 15:
        score += 4
        factors.append("notable_price_swing_24h")

    if txns < 50:
        score += 10
        factors.append("very_few_transactions")
    elif txns < 200:
        score += 4
        factors.append("few_transactions")

    score = min(score, 100)
    if score >= 65:
        level = "extreme"
    elif score >= 45:
        level = "high"
    elif score >= 25:
        level = "elevated"
    else:
        level = "lower_visible_flags"
    return {"risk_score": score, "risk_level": level, "risk_factors": factors}


def fetch_pools():
    """New Solana pools from GeckoTerminal (keyless public API).

    Returns (rows, meta) where meta carries the oldest page fetch
    timestamp, whether any page was served stale, and a partial-page
    error if page 2 failed. Raises when no real pool data is usable;
    callers turn that into an explicit unavailable state — fictional
    sample pools are never substituted here.
    """
    entries = []
    fetched_ats = []
    any_stale = False
    partial_error = None
    for page in (1, 2):  # two pages: newest pools skew to seconds-old dust
        try:
            raw, fetched_at, stale = fetch_json_meta(
                f"{GT_BASE}/networks/solana/new_pools?page={page}",
                {"Accept": "application/json;version=20230302"},
                ttl=POOLS_CACHE_TTL,
                stale_max=POOLS_STALE_MAX,
            )
            entries.extend(raw.get("data") or [])
            fetched_ats.append(fetched_at)
            any_stale = any_stale or stale
        except Exception as exc:
            if page == 1:
                raise
            log_error("pools page 2 failed (partial data)", exc)
            partial_error = "upstream_unavailable"
            break
    now = datetime.now(timezone.utc)
    rows = []
    seen = set()
    for entry in entries:
        a = entry.get("attributes") or {}
        rel = entry.get("relationships") or {}
        dex_id = ((rel.get("dex") or {}).get("data") or {}).get("id")
        created = a.get("pool_created_at")
        age_hours = None
        if created:
            try:
                dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                age_hours = max((now - dt).total_seconds() / 3600, 0)
            except ValueError:
                age_hours = None
        tx = (a.get("transactions") or {}).get("h24") or {}
        buys, sells = tx.get("buys") or 0, tx.get("sells") or 0
        address = a.get("address")
        pool = {
            "name": a.get("name"),
            "address": address,
            "dex": dex_id,
            "base_token_price_usd": num(a.get("base_token_price_usd")),
            "reserve_in_usd": num(a.get("reserve_in_usd")),
            "volume_usd_h24": num((a.get("volume_usd") or {}).get("h24")),
            "price_change_h24": num(
                (a.get("price_change_percentage") or {}).get("h24")
            ),
            "price_change_h1": num(
                (a.get("price_change_percentage") or {}).get("h1")
            ),
            "pool_created_at": created,
            "age_hours": age_hours,
            "txns_h24": buys + sells,
            "buys_h24": buys,
            "sells_h24": sells,
            "fdv_usd": num(a.get("fdv_usd")),
            "market_cap_usd": num(a.get("market_cap_usd")),
            "url": (
                f"https://www.geckoterminal.com/solana/pools/{address}"
                if address
                else None
            ),
        }
        if address in seen:
            continue
        seen.add(address)
        pool.update(risk_assessment(pool))
        rows.append(pool)
    if not rows:
        raise ValueError("empty new_pools response")
    oldest = min(fetched_ats) if fetched_ats else time.time()
    meta = {
        "status": "stale" if any_stale else "live",
        "stale": any_stale,
        "fetched_at": datetime.fromtimestamp(oldest, timezone.utc).isoformat(),
        "age_seconds": max(0, int(time.time() - oldest)),
        "partial": partial_error is not None,
        "error": partial_error,
    }
    return rows, meta


def section(name, fetcher, sample_key):
    """Run a fetcher; return (data, source, error_code, fetched_at).

    source is live / stale / sample — stale real data is never
    labelled live (audit R4). Error detail goes to the server log;
    clients only see a code (audit R2).
    """
    try:
        if FORCE_SAMPLE:
            raise RuntimeError("FORCE_SAMPLE_DATA is set (demo/testing)")
        data, fetched_at, stale = fetcher()
        return data, ("stale" if stale else "live"), None, fetched_at
    except Exception as exc:  # network, HTTP, parse — all degrade the same way
        log_error(f"section {name} fell back to SAMPLE", exc)
        data = sample()[sample_key]
        if sample_key == "pools":
            for pool in data:
                pool.update(risk_assessment(pool))
        return data, "sample", "upstream_unavailable", None


def pools_section():
    """Pools with honest degradation: live / stale / unavailable.

    Fictional sample pools are returned ONLY under explicit
    FORCE_SAMPLE_DATA (offline UI testing), never as a silent
    fallback for rate limits or upstream failures.
    Returns (rows, source, error, meta).
    """
    if FORCE_SAMPLE:
        data = sample()["pools"]
        for pool in data:
            pool.update(risk_assessment(pool))
        meta = {
            "status": "sample",
            "stale": False,
            "fetched_at": None,
            "age_seconds": None,
            "partial": False,
            "error": None,
        }
        return data, "sample", None, meta
    try:
        rows, meta = fetch_pools()
        return rows, meta["status"], meta["error"], meta
    except Exception as exc:
        log_error("pools unavailable", exc)
        meta = {
            "status": "unavailable",
            "stale": False,
            "fetched_at": None,
            "age_seconds": None,
            "partial": False,
            "error": "upstream_unavailable",
        }
        return [], "unavailable", "upstream_unavailable", meta


def build_overview():
    # Fetch sections concurrently so one slow upstream cannot stall the page.
    jobs = {
        "categories": (fetch_categories, "categories"),
        "solana_coins": (fetch_solana_coins, "solana_coins"),
        "trending": (fetch_trending, "trending"),
    }
    with ThreadPoolExecutor(max_workers=4) as pool_exec:
        futures = {
            name: pool_exec.submit(section, name, fetcher, sample_key)
            for name, (fetcher, sample_key) in jobs.items()
        }
        pools_future = pool_exec.submit(pools_section)
        results = {name: fut.result() for name, fut in futures.items()}
        pools, pool_src, pool_err, pool_meta = pools_future.result()
    categories, cat_src, cat_err, cat_at = results["categories"]
    coins, coin_src, coin_err, coin_at = results["solana_coins"]
    trending, trend_src, trend_err, trend_at = results["trending"]

    sources = {
        "categories": cat_src,
        "solana_coins": coin_src,
        "trending": trend_src,
        "pools": pool_src,
    }
    errors = {
        k: v
        for k, v in {
            "categories": cat_err,
            "solana_coins": coin_err,
            "trending": trend_err,
            "pools": pool_err,
        }.items()
        if v
    }
    live_count = sum(1 for v in sources.values() if v == "live")
    sample_count = sum(1 for v in sources.values() if v == "sample")
    mode = (
        "live"
        if live_count == len(sources)
        else ("sample" if sample_count == len(sources) else "mixed")
    )
    # Honest freshness: meta.fetched_at is the oldest real section
    # fetch time shown, not "now" (audit R4).
    real_ats = [t for t in (cat_at, coin_at, trend_at) if t]
    if pool_meta.get("fetched_at"):
        real_ats.append(
            datetime.fromisoformat(pool_meta["fetched_at"]).timestamp())
    oldest_real = min(real_ats) if real_ats else None

    liqs = [p["reserve_in_usd"] for p in pools if p.get("reserve_in_usd")]
    high_risk = [p for p in pools if p.get("risk_level") in ("high", "extreme")]
    summary = {
        "categories_tracked": len(categories),
        "solana_coins_tracked": len(coins),
        "solana_coins_market_cap": sum(c.get("market_cap") or 0 for c in coins),
        "new_pools_tracked": len(pools),
        "median_pool_liquidity_usd": statistics.median(liqs) if liqs else None,
        "high_risk_pool_share": (len(high_risk) / len(pools)) if pools else None,
    }
    return {
        "meta": {
            "mode": mode,
            "sources": sources,
            "errors": errors,
            # Pools freshness: status live|stale|unavailable|sample,
            # fetched_at/age_seconds describe the real pool data shown
            # (null when unavailable); stale data is never labelled live.
            "pools": pool_meta,
            "fetched_at": (
                datetime.fromtimestamp(oldest_real, timezone.utc).isoformat()
                if oldest_real
                else datetime.now(timezone.utc).isoformat()
            ),
            "attribution": "Data provided by CoinGecko and GeckoTerminal",
            "disclaimer": "For research and education only. Not financial advice.",
        },
        "summary": summary,
        "categories": categories,
        "solana_coins": coins,
        "trending": trending,
        "pools": pools,
    }


# --------------------------------------------------------------------------
# HTTP layer
# --------------------------------------------------------------------------

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "Server"
    sys_version = ""
    timeout = 15  # drop slow/stalled connections (slowloris guard)

    def log_message(self, fmt, *args):  # keep terminal readable
        print(f"{self.address_string()} - {fmt % args}")

    def client_ip(self):
        fwd = self.headers.get("X-Forwarded-For", "")
        return fwd.split(",")[0].strip() or self.client_address[0]

    def send_security_headers(self):
        for name, value in SECURITY_HEADERS:
            self.send_header(name, value)

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path.startswith("/api/") and rate_limited(self.client_ip()):
            return self.send_json({"error": "rate_limited"}, status=429)
        if path == "/api/health":
            return self.send_json({"ok": True})
        if path == "/api/overview":
            return self.send_json(build_overview())
        if path in ("/api/categories", "/api/solana-coins", "/api/trending", "/api/pools"):
            overview = build_overview()
            key = {
                "/api/categories": "categories",
                "/api/solana-coins": "solana_coins",
                "/api/trending": "trending",
                "/api/pools": "pools",
            }[path]
            return self.send_json(
                {
                    "meta": overview["meta"],
                    "source": overview["meta"]["sources"][key],
                    key: overview[key],
                }
            )
        if path.startswith("/api/"):
            return self.send_json({"error": "unknown endpoint"}, status=404)
        return self.serve_static(path)

    def serve_static(self, path):
        if path in ("/", ""):
            path = "/index.html"
        target = (STATIC / path.lstrip("/")).resolve()
        if STATIC.resolve() not in target.parents and target != STATIC.resolve():
            return self.send_json({"error": "forbidden"}, status=403)
        if not target.is_file() or target.suffix not in CONTENT_TYPES:
            return self.send_json({"error": "not found"}, status=404)
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", CONTENT_TYPES[target.suffix])
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_security_headers()
        self.end_headers()
        self.wfile.write(body)


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Long Tail Radar running at http://{HOST}:{PORT}")
    print(
        "CoinGecko key: "
        + (f"configured ({CG_PLAN} plan)" if CG_KEY else "NOT set — CoinGecko sections will try keyless, then fall back to labelled SAMPLE data")
    )
    print("Solana pools: GeckoTerminal public API (keyless); stale-labelled cache or explicit unavailable state if rate-limited — never fictional sample pools.")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
