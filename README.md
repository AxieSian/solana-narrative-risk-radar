# Solana Narrative & New-Pool Risk Radar

A bilingual (English / 繁體中文) analytics dashboard that combines **CoinGecko**
market data with **Solana on-chain** new-pool data to answer one research
question: *where is narrative attention rotating, and how risky do the newest
Solana pools actually look?*

Built for the CoinGecko × Superteam **Long Tail: Analytics, Data & Media**
track. It is a research-triage tool — **not** a trading-signal product. There
are no buy/sell recommendations and no return promises anywhere in the app.

![Dashboard overview — live CoinGecko data, summary cards and narrative rotation](docs/screenshot-overview.png)

## What it shows

1. **Narrative rotation** — CoinGecko categories ranked by market cap, with a
   diverging bar chart of 24h market-cap change (AI, DePIN, RWA, payments…).
2. **Solana ecosystem coins** — the largest `solana-ecosystem` assets from
   CoinGecko with price, 24h/7d change, market cap, volume and 7-day
   sparklines. Searchable. (Note: CoinGecko's category includes bridged and
   stable assets; totals are not "native Solana value", and the UI says so.)
3. **Trending searches** — CoinGecko trending coins with market-cap rank and
   24h change. Attention is not endorsement.
4. **New Solana pool risk radar** — freshly created Solana DEX pools with a
   transparent red-flag score (see Methodology). Filter by minimum liquidity,
   search by pool/DEX, sort by risk / liquidity / age / volume. Each live pool
   links out to its GeckoTerminal page.
5. **Summary cards** — categories tracked, tracked Solana-ecosystem market
   cap, new-pool count, median new-pool liquidity, and the share of new pools
   carrying high/extreme red flags.

The whole UI toggles between English and 繁體中文 (top-right), including risk
factor labels and methodology text. Language choice persists in
`localStorage`.

## Quick start (zero dependencies)

Requirements: **Python 3.9+** only. No `pip install`, no `npm install`, no
build step — the backend is Python standard library (`http.server` +
`urllib`) and the frontend is vanilla HTML/CSS/JS.

```bash
cd long-tail-radar
cp .env.example .env     # then paste your CoinGecko key into .env (optional)
./start.sh               # or: python3 server.py
# open http://127.0.0.1:8765
```

It also runs with **no API key at all**: CoinGecko sections first try keyless
requests, the Solana pool section uses GeckoTerminal's keyless public API,
and anything that fails falls back to clearly labelled sample data (below).

## Deploying the live demo (free)

A `render.yaml` Blueprint is included for [Render](https://render.com)'s free
tier: connect the GitHub repo, and when prompted paste your CoinGecko key into
the `COINGECKO_API_KEY` environment variable in Render's dashboard (it is
marked `sync: false`, so it is never stored in git). The Blueprint sets
`HOST=0.0.0.0` and `COINGECKO_API_PLAN=pro` — the hackathon's complimentary
**Analyst** access is a Pro-tier plan, so it must use the `pro-api` host and
`x-cg-pro-api-key` header. A `Procfile` is also included for Procfile-based
hosts. Note the free tier sleeps when idle; the first load after a nap can
take ~30–60s, and the 120s server cache keeps API usage polite.

## Configuration (`.env`)

Copy `.env.example` to `.env`. `.env` is git-ignored; never commit a real key.

| Variable | Required | Meaning |
|---|---|---|
| `COINGECKO_API_KEY` | Recommended | Your CoinGecko API key. Read only by the local server, sent only to CoinGecko, never exposed to the browser. |
| `COINGECKO_API_PLAN` | No (default `demo`) | `demo` → `https://api.coingecko.com/api/v3` with header `x-cg-demo-api-key`. `pro` → `https://pro-api.coingecko.com/api/v3` with header `x-cg-pro-api-key`. |
| `HOST` / `PORT` | No | Bind address, default `127.0.0.1:8765` (localhost only). |
| `CACHE_TTL_SECONDS` | No (default `60`) | In-memory cache for upstream responses; keeps demo traffic polite. |
| `FORCE_SAMPLE_DATA` | No | Set to `1` to force labelled sample data everywhere (screenshots, offline demo, testing the fallback UI). |

Environment variables exported in the shell take precedence over `.env`.

## How CoinGecko is used (core data source)

All market data comes from the CoinGecko API, proxied through the local
backend so the key never reaches the browser and CORS is a non-issue:

| Dashboard section | CoinGecko endpoint |
|---|---|
| Narrative rotation | `GET /coins/categories?order=market_cap_desc` |
| Solana ecosystem coins | `GET /coins/markets?vs_currency=usd&category=solana-ecosystem&order=market_cap_desc&per_page=20&sparkline=true&price_change_percentage=24h,7d` |
| Trending searches | `GET /search/trending` |

Auth follows the official scheme: Demo-plan keys use the
`x-cg-demo-api-key` header against `api.coingecko.com`; Pro-plan keys use
`x-cg-pro-api-key` against `pro-api.coingecko.com` (switch with
`COINGECKO_API_PLAN`). Responses are cached in memory for
`CACHE_TTL_SECONDS` and fetched concurrently so one slow section cannot stall
the page.

**Attribution:** "Data provided by CoinGecko" is shown in the page footer, as
required. Keep it there in any fork or deployment.

## How Solana is used (substantive on-chain integration)

The risk radar is built on **real Solana on-chain DEX pool data** via the
**GeckoTerminal API** (CoinGecko's on-chain data product, keyless public
tier):

```
GET https://api.geckoterminal.com/api/v2/networks/solana/new_pools?page=1
GET https://api.geckoterminal.com/api/v2/networks/solana/new_pools?page=2
```

For each newly created Solana pool we use: pool name and address, DEX id
(e.g. pump.fun, Raydium, Meteora, PumpSwap), `reserve_in_usd` (liquidity),
`pool_created_at` (→ pool age), 24h volume, 1h/24h price change, 24h
buy/sell transaction counts, FDV and market cap. These feed the risk score
and the filters/sorts; every live row links to
`https://www.geckoterminal.com/solana/pools/<address>` for independent
verification.

Why this counts as substantive Solana usage: the product's core risk view is
impossible without Solana chain state — it tracks pools as they are created
on Solana, across Solana DEXes, and quantifies how thin/young/volatile they
are. A typical live snapshot is sobering: the newest pools are mostly
seconds-to-minutes old with roughly $1–2k median liquidity, which is exactly
the kind of evidence a research dashboard should surface instead of hype.

No wallet connection, signing, or transactions are performed — this is a
read-only analytics product, so it never asks for keys or signatures.

## Risk-score methodology (transparent heuristic)

Score 0–100, higher = more visible red flags. It is a triage aid, **not** a
safety rating and **not** a recommendation. "Fewer flags" never means "safe".

| Signal | Points |
|---|---|
| Liquidity < $5k / < $25k / < $100k | +35 / +25 / +12 |
| Pool age < 2h / < 12h / < 48h | +25 / +15 / +7 |
| 24h volume > 3× liquidity / > 1× | +15 / +7 |
| \|24h price change\| > 100% / > 40% / > 15% | +15 / +9 / +4 |
| 24h transactions < 50 / < 200 | +10 / +4 |

Labels: ≥65 EXTREME, ≥45 HIGH, ≥25 ELEVATED, otherwise FEWER FLAGS. The UI
lists the exact factors behind every score, in both languages, and the
methodology section in the app repeats this table. The score cannot see
locked liquidity, mint/freeze authority, holder concentration or contract
risk — those must be checked separately.

## Degradation policy (no fabricated "results")

The **pools section never falls back to fictional sample pools** in normal
operation. GeckoTerminal's keyless API is rate-limited (429) fairly often,
so pools use, in order: fresh real data (5-minute cache,
`POOLS_CACHE_TTL_SECONDS`); clearly-labelled **stale** real data
(stale-while-error up to 6 hours, `POOLS_STALE_MAX_SECONDS`, shown with its
fetch timestamp and a STALE badge — never as LIVE); or an explicit
**unavailable** state (empty list + bilingual notice) when no real cache
exists, e.g. right after a restart during a rate-limit window. After a
429 the upstream is left alone for a cooldown (`UPSTREAM_COOLDOWN_SECONDS`,
default 120s, `Retry-After` honoured) instead of being retried by every
visitor. `meta.pools` in the API reports `status`
(`live`/`stale`/`unavailable`/`sample`), `fetched_at`, and `age_seconds`.

CoinGecko sections that cannot be fetched live still fall back to
`data/sample_data.json`, fictional and labelled SAMPLE everywhere (badge,
banner, `meta.sources`). Fictional sample pools appear only under explicit
`FORCE_SAMPLE_DATA=1` (offline UI testing/screenshots).

## Architecture

```
Browser (static/index.html + styles.css + app.js, EN/繁中)
   │  GET /api/overview
   ▼
server.py  (Python stdlib only, binds 127.0.0.1 by default)
   ├─ CoinGecko API      categories · solana-ecosystem markets · trending
   ├─ GeckoTerminal API  Solana new_pools (pages 1–2, de-duplicated)
   ├─ risk_assessment()  transparent red-flag heuristic
   ├─ in-memory cache (60s CoinGecko / 5min pools), concurrent fetch, 8s timeout
   ├─ pools: stale-labelled real cache (≤6h) or explicit unavailable state
   └─ CoinGecko sections: fallback → data/sample_data.json (labelled SAMPLE)
```

Local API endpoints: `/api/health`, `/api/overview`, `/api/categories`,
`/api/solana-coins`, `/api/trending`, `/api/pools`. Static files are served
from `static/` with path-traversal protection. The CoinGecko key exists only
in the server process environment.

## Screenshots

Captured from the live demo (CoinGecko API key configured, all sections
"● LIVE"):

- ![Overview](docs/screenshot-overview.png) — dashboard top with summary cards
- ![Narrative rotation](docs/screenshot-narrative.png) — CoinGecko category chart
- ![New-pool risk radar](docs/screenshot-pools.png) — pool risk table, min-liquidity filtered to $10k
- ![繁體中文介面](docs/screenshot-zh.png) — Traditional Chinese UI

## Limitations

- GeckoTerminal's `new_pools` feed is dominated by launchpad pools that are
  seconds old with dust liquidity; that is real, but it means the "median
  liquidity" and high-flag share describe the newest slice of Solana, not all
  Solana DEX activity. Use the liquidity filter to inspect deeper pools.
- CoinGecko's `solana-ecosystem` category includes bridged/stable assets
  (e.g. major stablecoins), so the tracked market-cap sum overstates
  Solana-native value. The UI discloses this.
- Keyless CoinGecko access is rate-limited and may return 401/429 for some
  endpoints; a free Demo key is strongly recommended for a live demo.
- Risk score is heuristic and backward-looking; it does not audit contracts,
  liquidity locks, authorities, or holder distribution.
- Data refreshes on page load / Refresh click (with 60s server cache); there
  is no websocket streaming in this MVP.
- Localhost-first: there is no auth, so do not expose the server publicly
  without putting it behind a proper reverse proxy. (Your API key stays
  server-side either way, but strangers could burn your rate limit.)

## Disclaimer

For research and education only. **Not financial advice.** Nothing here is a
recommendation to buy, sell, or hold any asset, and no returns are promised
or implied. Crypto assets — especially brand-new pools — can go to zero.
Always do your own research and verify pool details independently before any
decision.

## Project layout

```
long-tail-radar/
├── server.py            # zero-dependency backend + API proxy + risk scoring
├── start.sh             # ./start.sh  (== python3 server.py)
├── static/
│   ├── index.html       # bilingual UI shell
│   ├── styles.css
│   └── app.js           # i18n dictionary, charts, tables, filters
├── data/
│   └── sample_data.json # fictional, clearly-labelled fallback data
├── docs/                # screenshots go here (see above)
├── .env.example         # copy to .env; no real keys in the repo
├── .gitignore           # excludes .env
├── DEMO_SCRIPT.md       # 3-minute demo video script
└── README.md
```
