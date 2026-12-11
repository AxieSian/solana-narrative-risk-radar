# Demo Video Script — Solana Narrative & New-Pool Risk Radar (≤ 3:00)

**Format:** screen recording, English narration, 1080p. Optional 繁中
subtitles (the toggle moment at 2:15 is the localization proof — keep it).
**Before recording:** start the app with a real CoinGecko Demo key in `.env`,
confirm no SAMPLE banner and "● LIVE" badges, close anything showing keys,
wallet addresses, or personal info. Numbers below are placeholders — say the
numbers actually on screen; never read invented figures.

---

### 0:00–0:20 — Problem

> "Every day, hundreds of new pools launch on Solana. Most are seconds old
> with a few hundred dollars of liquidity — but hype makes them look like
> opportunities. This dashboard flips the question: where is narrative
> attention rotating, and how risky do the newest Solana pools actually
> look? It's research triage, not trading signals."

*Screen: dashboard top, summary cards visible.*

### 0:20–0:55 — Narrative rotation (CoinGecko)

> "First, narrative rotation from the CoinGecko categories API. Each bar is
> a category's 24-hour market-cap change — so I can see whether attention is
> moving toward AI, DePIN, RWA or payments. Rotation describes where
> attention went; it doesn't predict what happens next, and the UI says so."

*Screen: scroll to the diverging bar chart + category table; hover/point at
the largest mover.*

### 0:55–1:25 — Solana ecosystem + trending (CoinGecko)

> "Next, the largest Solana-ecosystem coins from CoinGecko's markets API,
> with 7-day sparklines — searchable, here. One honest caveat we surface in
> the UI: CoinGecko's category includes bridged and stable assets, so the
> total isn't 'native Solana value'. Below that, trending searches — what
> people are looking at right now. Attention is not endorsement."

*Screen: type a search term in the coin table; scroll to trending chips.*

### 1:25–2:15 — New-pool risk radar (Solana on-chain via GeckoTerminal)

> "The core: live Solana on-chain data from GeckoTerminal, CoinGecko's
> on-chain product. These are pools created on Solana minutes ago, across
> pump.fun, Raydium, Meteora and others. Each pool gets a transparent
> red-flag score — thin liquidity, very young age, volume far exceeding
> liquidity, extreme price swings, almost no transactions. The factors are
> listed right on the row, and the full formula is in the methodology
> section. Look at the summary: median new-pool liquidity is only about
> [say the on-screen number], and [on-screen %] of these pools carry high or
> extreme flags. A lower score never means 'safe' — it means fewer visible
> flags. I can filter by minimum liquidity, sort by age or risk, and click
> through to GeckoTerminal to verify any pool independently."

*Screen: pool table; set min-liquidity filter to $10k; change sort to
"Age (newest first)"; briefly show methodology section.*

### 2:15–2:40 — Bilingual UI + honest fallback

> "The whole interface toggles to Traditional Chinese — including risk
> labels and methodology — because a lot of Solana research happens in
> Chinese-speaking communities. And if the API key is missing or rate-limited,
> sections fall back to clearly labelled sample data with a warning banner,
> so sample numbers can never pass as market data."

*Screen: click 繁中， scroll briefly; click back to EN. (Optional 3-second
cutaway: restart with FORCE_SAMPLE_DATA=1 showing the SAMPLE banner.)*

### 2:40–3:00 — Architecture + close

> "Under the hood it's zero-dependency Python: the server proxies CoinGecko
> so the API key never reaches the browser, caches for 60 seconds, and
> degrades per-section. Setup is one command. Data provided by CoinGecko and
> GeckoTerminal. Not financial advice — just a clearer view of Solana's
> riskiest corner. Thanks for watching."

*Screen: terminal `./start.sh` + README top; end on dashboard.*

---

## Recording checklist

- [ ] Live mode confirmed (no SAMPLE banner, badges read ● LIVE)
- [ ] No API key, `.env`, wallet address, or notifications on screen
- [ ] Say only numbers visible on screen; no return claims, no buy/sell language
- [ ] Total runtime ≤ 3:00; export 1080p MP4
- [ ] Captions/subtitles added (EN; 繁中 optional but on-brand)
