"use strict";
/* Solana Narrative & New-Pool Risk Radar — bilingual UI.
   All data comes from the local /api/overview proxy; no API key ever
   reaches the browser. Sample sections are labelled by the server. */

const I18N = {
  en: {
    title: "Solana Narrative & New-Pool Risk Radar",
    subtitle: "CoinGecko narrative rotation × Solana on-chain new-pool risk — research triage, not trading signals.",
    refresh: "↻ Refresh", narratives: "Narrative rotation (CoinGecko categories)",
    narratives_hint: "24h market-cap change by category. Rotation describes where attention moved — it does not predict what happens next.",
    solana_coins: "Solana ecosystem coins (CoinGecko)",
    solana_coins_hint: "Largest Solana-ecosystem assets by market cap, with 7-day sparklines. Category as classified by CoinGecko — it includes bridged and stable assets, so totals are not “native Solana value”.",
    trending: "Trending searches (CoinGecko)",
    trending_hint: "What people are searching for right now. Attention is not endorsement.",
    pools: "New Solana pools — risk radar (GeckoTerminal on-chain data)",
    pools_hint: "Freshly created Solana DEX pools scored by visible red flags: thin liquidity, very young age, churn, extreme swings. A lower score is NOT “safe”. Most new pools fail; treat every row as high-risk until independently verified.",
    search_coins: "Search coins…", search_pools: "Search pools / DEX…",
    min_liq: "Min liquidity", sort_by: "Sort by",
    sort_risk: "Risk score (high → low)", sort_liq: "Liquidity (high → low)",
    sort_age: "Age (newest first)", sort_vol: "24h volume (high → low)",
    methodology: "How the risk score works",
    m1: "Liquidity (reserve in USD): under $5k adds 35 pts; under $25k adds 25; under $100k adds 12. Thin liquidity means exits can move price violently.",
    m2: "Pool age: under 2h adds 25 pts; under 12h adds 15; under 48h adds 7. New pools have no track record and are a common rug-pull venue.",
    m3: "Churn: 24h volume more than 3× liquidity adds 15 pts; more than 1× adds 7.",
    m4: "24h price swing: over ±100% adds 15 pts; over ±40% adds 9; over ±15% adds 4.",
    m5: "Transactions: fewer than 50 in 24h adds 10 pts; fewer than 200 adds 4.",
    m_note: "The score only summarises these visible indicators. It cannot detect locked liquidity, mint/freeze authority, holder concentration or contract risk — check those separately before any decision.",
    loading: "Loading market & on-chain data…",
    load_error: "Could not load data from the local server.", retry: "Retry",
    attribution_note: "CoinGecko sample sections, when shown, are fictional and labelled SAMPLE. The pools section never shows fictional data: it shows real data, labelled stale data, or an unavailable notice.",
    disclaimer: "For research and education only. Not financial advice. No buy/sell recommendations, no return promises. Crypto assets — especially brand-new pools — can go to zero. Do your own research.",
    live: "● LIVE", sample: "⚠ SAMPLE DATA", stale: "◐ STALE DATA", unavailable: "○ UNAVAILABLE",
    pools_unavailable: "Live new-pool data is temporarily unavailable (upstream rate limit). No fictional data is shown — please try again later.",
    pools_stale_note: (when, mins) => `Showing real pool data fetched at ${when} (${mins} min ago). Upstream is rate-limited, so this is labelled STALE, not live.`,
    banner_sample: "⚠ SAMPLE DATA MODE — one or more sections below use fictional sample data (no CoinGecko API key, rate limit, or network issue). Sample numbers are invented for UI demonstration and are NOT market data.",
    banner_mixed: "⚠ MIXED DATA — sections are labelled individually: LIVE, STALE (real but older), UNAVAILABLE, or SAMPLE (fictional, CoinGecko sections only). Never treat SAMPLE numbers as market data.",
    updated: "Updated", key_on: "CoinGecko API key configured", key_off: "No CoinGecko API key configured (keyless attempt + sample fallback for CoinGecko sections)",
    card_categories: "Categories tracked", card_categories_sub: "CoinGecko narrative rotation",
    card_sol_mcap: "Solana-ecosystem mcap (tracked)", card_sol_sub: "sum of listed coins",
    card_pools: "New Solana pools", card_pools_sub: "latest page from GeckoTerminal",
    card_median_liq: "Median pool liquidity", card_median_sub: "half of new pools are thinner than this",
    card_high_risk: "High/extreme-flag pools", card_high_sub: "share of tracked new pools",
    th_category: "Category", th_mcap: "Market cap", th_change24: "Mcap Δ 24h", th_vol24: "Volume 24h",
    th_coin: "Coin", th_price: "Price", th_7d: "7d", th_trend7: "7-day trend",
    th_pool: "Pool (Solana)", th_dex: "DEX", th_age: "Age", th_liq: "Liquidity",
    th_pool_vol: "Vol 24h", th_pool_change: "Price Δ 24h", th_txns: "Txns 24h", th_risk: "Risk flags",
    rank: "rank", no_results: "No rows match the current filter.",
    pools_showing: (a, b) => `Showing ${a} of ${b} pools.`,
    age_min: "min", age_h: "h", age_d: "d",
    risk_extreme: "EXTREME", risk_high: "HIGH", risk_elevated: "ELEVATED", risk_lower_visible_flags: "FEWER FLAGS",
    f_very_low_liquidity: "very low liquidity", f_low_liquidity: "low liquidity", f_thin_liquidity: "thin liquidity",
    f_brand_new_pool: "brand-new pool", f_very_young_pool: "very young pool", f_young_pool: "young pool",
    f_volume_far_exceeds_liquidity: "volume ≫ liquidity", f_high_churn: "high churn",
    f_extreme_price_swing_24h: "extreme 24h swing", f_large_price_swing_24h: "large 24h swing",
    f_notable_price_swing_24h: "notable 24h swing", f_very_few_transactions: "very few txns", f_few_transactions: "few txns",
  },
  zh: {
    title: "Solana 板塊輪動與新池風險雷達",
    subtitle: "CoinGecko 板塊輪動 × Solana 鏈上新池風險——研究分流工具，不是交易訊號。",
    refresh: "↻ 重新整理", narratives: "板塊輪動（CoinGecko 類別）",
    narratives_hint: "各類別 24 小時市值變化。輪動只描述注意力往哪裡移動，不預測接下來會發生什麼。",
    solana_coins: "Solana 生態幣種（CoinGecko）",
    solana_coins_hint: "依市值排序的最大 Solana 生態資產，附 7 日走勢小圖。分類依 CoinGecko 定義，包含跨鏈與穩定資產，總額不等於「Solana 原生價值」。",
    trending: "熱搜趨勢（CoinGecko）",
    trending_hint: "大家現在正在搜尋什麼。被關注不等於被背書。",
    pools: "Solana 新池——風險雷達（GeckoTerminal 鏈上數據）",
    pools_hint: "剛建立的 Solana DEX 流動性池，依可見紅旗評分：流動性薄、池齡極短、換手過高、價格劇烈波動。分數較低不代表「安全」。多數新池會失敗；每一列都應先視為高風險，直到獨立查證。",
    search_coins: "搜尋幣種…", search_pools: "搜尋池子 / DEX…",
    min_liq: "最低流動性", sort_by: "排序",
    sort_risk: "風險分數（高 → 低）", sort_liq: "流動性（高 → 低）",
    sort_age: "池齡（最新優先）", sort_vol: "24h 成交量（高 → 低）",
    methodology: "風險分數怎麼算",
    m1: "流動性（池內儲備，美元）：低於 $5k 加 35 分；低於 $25k 加 25 分；低於 $100k 加 12 分。流動性薄代表出場時價格可能劇烈滑動。",
    m2: "池齡：小於 2 小時加 25 分；小於 12 小時加 15 分；小於 48 小時加 7 分。新池沒有歷史紀錄，也是 rug pull 的常見場景。",
    m3: "換手：24h 成交量超過流動性 3 倍加 15 分；超過 1 倍加 7 分。",
    m4: "24h 價格波動：超過 ±100% 加 15 分；超過 ±40% 加 9 分；超過 ±15% 加 4 分。",
    m5: "交易筆數：24h 少於 50 筆加 10 分；少於 200 筆加 4 分。",
    m_note: "分數只彙總這些可見指標，無法偵測流動性是否鎖定、mint/freeze 權限、持有人集中度或合約風險——做任何決定前請另外查證。",
    loading: "正在載入市場與鏈上數據…",
    load_error: "無法從本機伺服器載入數據。", retry: "重試",
    attribution_note: "CoinGecko 範例區塊若出現，內容皆為虛構並標示 SAMPLE。新池區塊永不顯示虛構數據：只顯示真實數據、標示為舊數據的真實快取，或無法取得的提示。",
    disclaimer: "僅供研究與教育用途，不是財務建議。沒有買賣推薦，也沒有收益保證。加密資產——尤其是全新池子——可能歸零。請自行研究（DYOR）。",
    live: "● 即時數據", sample: "⚠ 範例數據", stale: "◐ 舊數據（STALE）", unavailable: "○ 暫時無法取得",
    pools_unavailable: "暫時無法取得即時新池數據（上游限流），請稍後再試。此處不顯示任何虛構數據。",
    pools_stale_note: (when, mins) => `顯示 ${when} 取得的真實新池數據（約 ${mins} 分鐘前）。上游限流中，因此標示為舊數據（STALE），不是即時數據。`,
    banner_sample: "⚠ 範例數據模式——下方一個或多個區塊使用虛構範例數據（未設定 CoinGecko API key、觸發速率限制或網路問題）。範例數字僅供介面展示，不是市場數據。",
    banner_mixed: "⚠ 混合數據——各區塊分別標示：即時、舊數據（真實但較舊）、暫時無法取得，或範例（虛構，僅 CoinGecko 區塊）。切勿把 SAMPLE 數字當成市場數據。",
    updated: "更新時間", key_on: "已設定 CoinGecko API key", key_off: "未設定 CoinGecko API key（CoinGecko 區塊嘗試免 key 請求，失敗則用範例數據）",
    card_categories: "追蹤類別數", card_categories_sub: "CoinGecko 板塊輪動",
    card_sol_mcap: "Solana 生態市值（追蹤範圍）", card_sol_sub: "列表幣種市值總和",
    card_pools: "Solana 新池數", card_pools_sub: "GeckoTerminal 最新一頁",
    card_median_liq: "新池流動性中位數", card_median_sub: "一半的新池比這個更薄",
    card_high_risk: "高／極高紅旗池占比", card_high_sub: "占追蹤新池比例",
    th_category: "類別", th_mcap: "市值", th_change24: "市值 Δ 24h", th_vol24: "24h 成交量",
    th_coin: "幣種", th_price: "價格", th_7d: "7 日", th_trend7: "7 日走勢",
    th_pool: "池子（Solana）", th_dex: "DEX", th_age: "池齡", th_liq: "流動性",
    th_pool_vol: "24h 量", th_pool_change: "價格 Δ 24h", th_txns: "24h 筆數", th_risk: "風險紅旗",
    rank: "排名", no_results: "沒有符合目前篩選條件的列。",
    pools_showing: (a, b) => `顯示 ${a} / ${b} 個池子。`,
    age_min: "分鐘", age_h: "小時", age_d: "天",
    risk_extreme: "極高", risk_high: "高", risk_elevated: "偏高", risk_lower_visible_flags: "紅旗較少",
    f_very_low_liquidity: "流動性極低", f_low_liquidity: "流動性低", f_thin_liquidity: "流動性偏薄",
    f_brand_new_pool: "全新池", f_very_young_pool: "池齡極短", f_young_pool: "池齡短",
    f_volume_far_exceeds_liquidity: "成交量≫流動性", f_high_churn: "換手過高",
    f_extreme_price_swing_24h: "24h 極端波動", f_large_price_swing_24h: "24h 大幅波動",
    f_notable_price_swing_24h: "24h 明顯波動", f_very_few_transactions: "交易筆數極少", f_few_transactions: "交易筆數少",
  },
};

let lang = localStorage.getItem("radar-lang") || "en";
let DATA = null;
const t = (k) => (I18N[lang] && I18N[lang][k]) || I18N.en[k] || k;
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

function fmtUsd(v) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  const abs = Math.abs(v);
  if (abs >= 1e12) return "$" + (v / 1e12).toFixed(2) + "T";
  if (abs >= 1e9) return "$" + (v / 1e9).toFixed(2) + "B";
  if (abs >= 1e6) return "$" + (v / 1e6).toFixed(2) + "M";
  if (abs >= 1e3) return "$" + (v / 1e3).toFixed(1) + "k";
  return "$" + v.toFixed(abs < 1 ? 6 : 2);
}
function fmtPct(v) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  const sign = v > 0 ? "+" : "";
  return `<span class="${v >= 0 ? "up" : "down"}">${sign}${v.toFixed(1)}%</span>`;
}
function fmtAge(hours) {
  if (hours === null || hours === undefined) return "—";
  if (hours < 1) return Math.max(1, Math.round(hours * 60)) + " " + t("age_min");
  if (hours < 48) return hours.toFixed(1) + " " + t("age_h");
  return (hours / 24).toFixed(1) + " " + t("age_d");
}
function sparkline(points) {
  if (!points || points.length < 2) return "—";
  const min = Math.min(...points), max = Math.max(...points), range = max - min || 1;
  const w = 110, h = 30;
  const pts = points.map((p, i) =>
    `${(i / (points.length - 1) * w).toFixed(1)},${(h - 3 - (p - min) / range * (h - 6)).toFixed(1)}`).join(" ");
  const color = points[points.length - 1] >= points[0] ? "#14f195" : "#ff5c7a";
  return `<svg width="${w}" height="${h}" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="${color}" stroke-width="1.8"/></svg>`;
}

function applyStaticI18n() {
  document.documentElement.lang = lang === "zh" ? "zh-Hant" : "en";
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
  $("lang-en").classList.toggle("active", lang === "en");
  $("lang-zh").classList.toggle("active", lang === "zh");
}

function render() {
  if (!DATA) return;
  const { meta, summary, categories, solana_coins, trending, pools } = DATA;

  // Banner + status
  const banner = $("banner");
  if (meta.mode === "live") { banner.classList.add("hidden"); banner.innerHTML = ""; }
  else {
    banner.classList.remove("hidden");
    banner.innerHTML = `<div class="banner-inner">${esc(meta.mode === "sample" ? t("banner_sample") : t("banner_mixed"))}</div>`;
  }
  $("status").textContent =
    `${t("updated")}: ${new Date(meta.fetched_at).toLocaleString()} · ` +
    (meta.coingecko_key_configured ? t("key_on") + ` (${meta.coingecko_plan})` : t("key_off"));
  $("fetched-at").textContent = `${t("updated")}: ${meta.fetched_at} (UTC)`;

  for (const key of ["categories", "solana_coins", "trending", "pools"]) {
    const badge = $("badge-" + key);
    const src = meta.sources[key];
    badge.textContent = t(src) || src;
    badge.className = "source-badge " + src;
  }

  // Summary cards
  const cards = [
    [t("card_categories"), summary.categories_tracked, t("card_categories_sub")],
    [t("card_sol_mcap"), fmtUsd(summary.solana_coins_market_cap), t("card_sol_sub")],
    [t("card_pools"), summary.new_pools_tracked, t("card_pools_sub")],
    [t("card_median_liq"), fmtUsd(summary.median_pool_liquidity_usd), t("card_median_sub")],
    [t("card_high_risk"),
     summary.high_risk_pool_share === null ? "—" : Math.round(summary.high_risk_pool_share * 100) + "%",
     t("card_high_sub")],
  ];
  $("summary-cards").innerHTML = cards.map(([label, value, sub]) =>
    `<div class="card"><div class="label">${esc(label)}</div><div class="value">${esc(value)}</div><div class="sub">${esc(sub)}</div></div>`).join("");

  // Category chart (diverging bars around centre) + table
  const maxAbs = Math.max(1, ...categories.map((c) => Math.abs(c.market_cap_change_24h || 0)));
  $("category-chart").innerHTML = categories.slice(0, 8).map((c) => {
    const v = c.market_cap_change_24h || 0;
    const width = Math.abs(v) / maxAbs * 50;
    const left = v >= 0 ? 50 : 50 - width;
    return `<div class="bar-row"><div>${esc(c.name)}</div>
      <div class="bar-track"><div class="bar-fill ${v >= 0 ? "up" : "down"}" style="left:${left}%;width:${width}%"></div></div>
      <div class="bar-val">${fmtPct(v)}</div></div>`;
  }).join("");
  $("category-table").innerHTML =
    `<thead><tr><th>${t("th_category")}</th><th>${t("th_mcap")}</th><th>${t("th_change24")}</th><th>${t("th_vol24")}</th></tr></thead><tbody>` +
    categories.map((c) => `<tr><td>${esc(c.name)}</td><td>${fmtUsd(c.market_cap)}</td><td>${fmtPct(c.market_cap_change_24h)}</td><td>${fmtUsd(c.volume_24h)}</td></tr>`).join("") +
    "</tbody>";

  renderCoins();
  $("trending-list").innerHTML = trending.map((c) =>
    `<span class="chip"><span class="rank">#${esc(c.market_cap_rank ?? "—")}</span><strong>${esc(c.symbol)}</strong> ${esc(c.name)} ${fmtPct(c.price_change_percentage_24h)}</span>`).join("");
  renderPools();
}

function renderCoins() {
  if (!DATA) return;
  const q = $("coin-search").value.trim().toLowerCase();
  const rows = DATA.solana_coins.filter((c) =>
    !q || c.name.toLowerCase().includes(q) || c.symbol.toLowerCase().includes(q));
  $("coin-table").innerHTML =
    `<thead><tr><th>${t("th_coin")}</th><th>${t("th_price")}</th><th>24h</th><th>${t("th_7d")}</th><th>${t("th_mcap")}</th><th>${t("th_vol24")}</th><th>${t("th_trend7")}</th></tr></thead><tbody>` +
    (rows.length ? rows.map((c) => `<tr>
      <td>${esc(c.name)}<span class="sym">${esc(c.symbol)}</span></td>
      <td>${fmtUsd(c.current_price)}</td>
      <td>${fmtPct(c.price_change_percentage_24h)}</td>
      <td>${fmtPct(c.price_change_percentage_7d_in_currency)}</td>
      <td>${fmtUsd(c.market_cap)}</td><td>${fmtUsd(c.total_volume)}</td>
      <td>${sparkline(c.sparkline_7d)}</td></tr>`).join("")
      : `<tr><td colspan="7">${t("no_results")}</td></tr>`) + "</tbody>";
}

function renderPools() {
  if (!DATA) return;
  const poolMeta = (DATA.meta && DATA.meta.pools) || {};
  const note = $("pool-status");
  if (poolMeta.status === "unavailable") {
    note.textContent = t("pools_unavailable");
    note.classList.remove("hidden");
    $("pool-table").innerHTML =
      `<thead><tr><th>${t("th_pool")}</th></tr></thead><tbody><tr><td>${esc(t("pools_unavailable"))}</td></tr></tbody>`;
    $("pool-count").textContent = t("pools_showing")(0, 0);
    return;
  }
  if (poolMeta.status === "stale" && poolMeta.fetched_at) {
    const when = new Date(poolMeta.fetched_at).toLocaleString();
    const mins = Math.max(1, Math.round((poolMeta.age_seconds || 0) / 60));
    note.textContent = t("pools_stale_note")(when, mins);
    note.classList.remove("hidden");
  } else {
    note.textContent = "";
    note.classList.add("hidden");
  }
  const q = $("pool-search").value.trim().toLowerCase();
  const minLiq = Number($("pool-min-liq").value || 0);
  const sort = $("pool-sort").value;
  let rows = DATA.pools.filter((p) =>
    (p.reserve_in_usd || 0) >= minLiq &&
    (!q || (p.name || "").toLowerCase().includes(q) || (p.dex || "").toLowerCase().includes(q)));
  const by = {
    risk: (a, b) => (b.risk_score || 0) - (a.risk_score || 0),
    liquidity: (a, b) => (b.reserve_in_usd || 0) - (a.reserve_in_usd || 0),
    age: (a, b) => (a.age_hours ?? 1e9) - (b.age_hours ?? 1e9),
    volume: (a, b) => (b.volume_usd_h24 || 0) - (a.volume_usd_h24 || 0),
  };
  rows = rows.slice().sort(by[sort] || by.risk);
  $("pool-table").innerHTML =
    `<thead><tr><th>${t("th_pool")}</th><th>${t("th_dex")}</th><th>${t("th_age")}</th><th>${t("th_liq")}</th><th>${t("th_pool_vol")}</th><th>${t("th_pool_change")}</th><th>${t("th_txns")}</th><th>${t("th_risk")}</th></tr></thead><tbody>` +
    (rows.length ? rows.map((p) => {
      const name = p.url
        ? `<a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">${esc(p.name)}</a>`
        : esc(p.name);
      const factors = (p.risk_factors || []).map((f) => t("f_" + f)).join(" · ");
      return `<tr><td>${name}</td><td>${esc(p.dex || "—")}</td><td>${fmtAge(p.age_hours)}</td>
        <td>${fmtUsd(p.reserve_in_usd)}</td><td>${fmtUsd(p.volume_usd_h24)}</td>
        <td>${fmtPct(p.price_change_h24)}</td><td>${esc(p.txns_h24 ?? "—")}</td>
        <td><span class="risk ${esc(p.risk_level)}">${t("risk_" + p.risk_level)} · ${esc(p.risk_score)}</span>
        ${factors ? `<span class="factors">${esc(factors)}</span>` : ""}</td></tr>`;
    }).join("") : `<tr><td colspan="8">${t("no_results")}</td></tr>`) + "</tbody>";
  $("pool-count").textContent = t("pools_showing")(rows.length, DATA.pools.length);
}

async function load() {
  $("loading").classList.remove("hidden");
  $("error").classList.add("hidden");
  try {
    const resp = await fetch("/api/overview");
    if (!resp.ok) throw new Error("HTTP " + resp.status);
    DATA = await resp.json();
    $("app").classList.remove("hidden");
    render();
  } catch (err) {
    console.error(err);
    $("error").classList.remove("hidden");
  } finally {
    $("loading").classList.add("hidden");
  }
}

function setLang(next) {
  lang = next;
  localStorage.setItem("radar-lang", lang);
  applyStaticI18n();
  render();
}
$("lang-en").addEventListener("click", () => setLang("en"));
$("lang-zh").addEventListener("click", () => setLang("zh"));
$("refresh").addEventListener("click", load);
$("retry").addEventListener("click", load);
$("coin-search").addEventListener("input", renderCoins);
$("pool-search").addEventListener("input", renderPools);
$("pool-min-liq").addEventListener("change", renderPools);
$("pool-sort").addEventListener("change", renderPools);

applyStaticI18n();
load();
