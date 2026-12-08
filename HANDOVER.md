# Market Pulse — Project Handover (as of 28 Nov 2026)

Read this first in any new chat. It is the single source of truth for what exists, why, and how to change it.

## 1. Goal and owner
- Owner: punkesh93. Day trader (~6 years), ICT concepts, trades **Sensex options** (Nifty, Bank Nifty secondary).
- Goal: a simple daily tool that says **what the market is doing** (ICT Accumulation → Manipulation → Distribution), with
  **honest odds** for Sensex direction and range. Long term: possibly a product for less-experienced traders.
- Principle agreed after 120+ tests: **show only what is proven on Indian data; label everything else as context or "watch".**

## 2. Owner preferences (keep these)
- Step-by-step instructions with exact click paths; one Colab cell per change.
- **Simple mode = easy Hinglish with English market terms** (Bullish/Bearish, Trap, Range, Stop-loss…). No heavy Hindi.
- **Pro mode = English.** Mobile-first, no clutter, no horizontal scroll.
- No buy/sell calls, **no trade levels** (entry/target/stop are switched off: `config.js showTradeLevels: false`).
- Direction is the owner's main interest: show a lean **only** when the data passes the gate (section 7).
- Keep **both apps** running for comparison: the GitHub Pages site (full detail) and a **Lovable** app (clean daily screen).

## 3. Where things live
- Repo (public): https://github.com/punkesh93/india-bias-dashboard
- Website: https://punkesh93.github.io/india-bias-dashboard/
- Data (read by both apps): https://punkesh93.github.io/india-bias-dashboard/data/<file>.json
- Lovable app: "India Market Pulse" (reads traps.json + direction.json; layout/theme prompts given in chat).
- Telegram bot: @ICTMarketPulseBot (owner's private chat). Secrets live only in GitHub/Colab secrets.
- Secrets (names only): GitHub Actions → `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
  Colab → `GITHUB_TOKEN` (fine-grained, Contents read/write; **no workflow scope**), `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.

## 4. Automation (GitHub Actions)
- `.github/workflows/update.yml` — weekdays 20:15 IST (cron 45 14 * * 1-5) + Saturday 03:00 IST (30 21 * * 5):
  fetch_cot → fetch_prices → fetch_nse (continue-on-error) → build_bias → build_story → **ict_engine**
  (which calls `extras.run_all`: intraday_engine → backtest → robustness → positioning_study → **traps**
  → traps calls scanner → heavy → news → direction) → commit data → **telegram_brief** (evening message).
- `.github/workflows/trap.yml` — weekdays ~10:45 IST (cron 15 5 * * 1-5) + manual run:
  fetch_prices → intraday_engine → traps (→ scanner, heavy, news, direction) → **trap_alert** (morning message) → commit data.
  Manual runs set FORCE=1 (always sends).
- Workflow files can only be edited in the GitHub web UI (Colab token has no workflow scope).

## 5. Data sources
- Yahoo Finance via yfinance (unofficial; sometimes down): ^BSESN, ^NSEI, ^NSEBANK, NIFTY_FIN_SERVICE.NS, ^INDIAVIX,
  INR=X, DX-Y.NYB, ^TNX, Nifty large caps (*.NS). 15-min data only 60 days → archived daily in `data/intraday_hist/`.
- NSE participant-wise OI (FII/DII/Client/Pro): daily file; history backfilled 2012→2025 in `participant_oi_hist.json`.
- CFTC COT (Socrata 6dca-aqww), legacy futures-only commercials.
- News RSS: ET Markets, Moneycontrol, Livemint, RBI, Federal Reserve, CNBC; + Yahoo news. Headlines + links only.
- Licensing note: Yahoo/NSE data cannot be resold without a licence (matters only for a paid product).

## 6. Code map
Scripts (`scripts/`):
- common.py (load/save/now_ist), fetch_*.py (data), nse_backfill.py (one-time history)
- build_bias.py / build_story.py / ict_engine.py — legacy v1–v4 engines (their Pro sections are hidden; still run)
- extras.py — runs the v5+ chain after ict_engine
- intraday_engine.py (+ archive_intraday.py) — 15-min sessions, kill zones, PDH/PDL status → intraday.json
- backtest.py, robustness.py, positioning_study.py — research tests → backtest.json (only "Holds" shown in app)
- **traps.py** — Trap Watch (daily first-hour + weekly first-day), levels, structure, focus (via focus.py),
  live trap log; then runs scanner, heavy, news, direction
- focus.py — nearest untouched liquidity + volatility-calibrated touch chances (next day / 5 / 20 sessions), 1-year range
- scanner.py — 49 large caps: daily/weekly trap situations; weekly-cached stock validation
- heavy.py — top-10 Sensex heavyweights at 10:15 (confirmation/divergence), tested patterns (weekly cache)
- news.py — market-moving headlines only, tagged + weighted (Fed/US rates 5, Dollar/Rupee 5, RBI/India macro 4,
  FII 4, Crude 3, Global risk 3, India markets 2); excludes tips/IPO/personal finance; Fed = policy items only
- **direction.py** — Sensex 10:15 situation → bias table (2y hourly), AMD phase for all 3 indices,
  next-day 70% range, **Watch signals**, live bias log
- telegram_brief.py (evening), trap_alert.py (morning)
- research_v7.py … research_v10.py — one-off research (results in data/research_v*.json)

Front-end (site): index.html, config.js (showTradeLevels false), simple.js (Simple mode, Learn, AMD hero),
final.js (Pro: Trap Watch, Focus, cleanup/reorder, context fold), scan.js (Heavyweights/Scanner, News, Simple cards),
pro_extra.js (Intraday + Proven), app.js/ict.js (legacy sections, hidden or folded), extra.css (all new styles),
sw.js (network-first cache). Pro order: Trap Watch · Focus · Heavyweights · Intraday · News · Proven · Context (folded).

Data files (`data/`): prices, cot, participant_oi(+_hist), intraday(+intraday_hist/*.csv), backtest, traps, trap_log,
scan, heavy, news, direction, bias_log, research_v7..v10, legacy bias/story/ict.

## 7. Research results (keep honest; this is the core knowledge)
Method: non-overlapping samples or overlap-corrected stats; verdict Holds if z ≥ 2 (strong ≥ 3);
direction lean only if **n ≥ 40, |z| ≥ 2, same side in both halves**; costs and halves for trade rules.

PROVEN (shown as facts):
1. Day's high or low forms in the first hour: Sensex 78%, Nifty 77% (random ≈ 27%). 15-min: 76–86%.
2. Daily trap: first-hour sweep of PDH/PDL that closes back inside → day closes back inside 71% (Nifty 72%)
   vs 26–27% when the break holds. Stocks (49 large caps, 2y): 70% vs 28%.
3. Weekly trap: first-day sweep of last week's high/low + rejection → week closes back inside ~61–62% vs 33%
   (since 2008). Stocks (10y): 64% vs 37%.
4. Focus touch chances are well calibrated (v10: actual ≈ expected).
Facts (descriptive): Sensex higher after 3/6/12 months 60/67/71% (avg +3.2/+6.8/+14.3%, since 1997);
Nifty daily FVGs fill 31/43/49% within 5/20/60 days; FVG hold rate 1st touch 37%, 2nd 53%, 3rd+ 57%.

NOT PROVEN / REJECTED (do not present as signals):
weekday profiles (Tue/Wed lows), Tuesday reversal, Wednesday trend day, expiry-day volatility, monthly seasonality and
Feb–May/Oct–Jan windows, "opening move is fake", opening sweep reversal (unconditional), opening rules as trades after
costs, weekly trap as a trade, MSS+FVG setups, FII/retail/COT positioning (simple and ICT nodules/extremes),
stock SMT relative strength, structure momentum, fib clustering and −1.5 projection, trap → opposite liquidity,
equal highs/lows magnets, 1-year high magnet, premium/discount long-term (consistent but weak z 1.1–1.8),
Sensex 10:15 bias table (all 6 situations ≈ coin flip), heavyweight patterns (all 6 no edge).

## 8. Live tracking (out-of-sample, do not tune)
- trap_log.json — every completed daily/weekly trap or held breakout + outcome (since 26 Nov 2026).
- bias_log.json — each day's 10:15 Sensex situation, watch signals fired, and close vs 10:15 price (since 28 Nov 2026).
- **WATCH signals frozen 2026-11-28** (in-sample near-misses; judged only on live data):
  | id | direction | definition at 10:15 | in-sample |
  |---|---|---|---|
  | w_smt_high | DOWN | Sensex swept yesterday's high, ≤3 of top-10 heavyweights did | 66% lower (n=29) |
  | w_heavy_down | DOWN | 3+ heavyweights held below yesterday's low, none above high | 59% lower (n=116) |
  | w_trap_high | DOWN | Sensex trap at yesterday's high | 58% lower (n=97) |
  | w_break_down | DOWN | Sensex breakdown below yesterday's low held | 57% lower (n=159) |
  | w_heavy_up | UP | 3+ heavyweights held above yesterday's high, none below low | 57% higher (n=135) |
- Review after ~20+ live cases per signal (roughly Feb–Mar 2027): ~60%+ live → graduate to Lean; ~50% → drop.

## 9. What the user sees
- Telegram evening (~20:15): Sensex close, tomorrow's 70% range + AMD accumulation zone, live bias/watch record,
  Focus, weekly trap, first-hour reminder, 1-year range meaning, Nifty/Bank Nifty one-liners, 3 key headlines.
- Telegram morning (~10:45, weekdays): Sensex phase (AMD), bias (usually "No clear edge"), rest-of-day 70% range,
  heavyweights line, 👀 watch signals if fired, index + stock traps.
- Simple mode: AMD hero (stepper + phase + bias + week), Trap watch, Opening range, Focus levels, Structure,
  1-year range meaning, Positioning (context), Notes, Heavyweights, News, Proven facts, Learn page.

## 10. How to change things safely (Colab cell pattern)
1. Clone or `git fetch && git reset --hard origin/main` with the GITHUB_TOKEN remote.
2. Edit with `patch(path, old, new, marker)` (skips if marker already present; prints PATTERN NOT FOUND otherwise)
   or rewrite whole files.
3. Bump asset versions: regex over index.html for style/ict/mobile/app/extra css and mobile/config/app/ict/
   pro_extra/final/scan/simple js → `?v=<timestamp>` (prevents stale phone caches).
4. Run the affected script(s), preview Telegram with `DRY_RUN=1` (and `FORCE=1` for morning), then commit + push.

## 11. Open items / next steps
- Monday 1 Dec 2026: first live morning message in the new AMD + bias + watch format. Owner to report what helps/confuses.
- Let live logs grow 4–8 weeks; then review watch signals (section 8).
- Optional research: US event days (Fed/CPI) → next-day Nifty/Sensex range (volatility warning).
- Optional: India "Time Machine" odds for the rest of the day; personal risk/position-size calculator (private use only).
- Launch decisions (later): SEBI route — public daily Lean UP/DOWN is close to a recommendation (needs RA registration);
  data licensing; public Telegram channel; Lovable + Supabase login/paywall.


## Update — 29 Nov 2026 (v11 → v14, Zen)
New pieces:
- scanner.py (49 large caps; weekly-cached stock validation), heavy.py (top-10 Sensex heavyweights at 10:15),
  breadth.py (do heavyweights confirm Sensex's new highs/lows, daily + weekly), news.py (market-moving headlines, weighted),
  direction.py (10:15 Sensex bias table, AMD phase, 70% range, frozen WATCH signals, bias_log.json),
  narrative.py (Market Story — ICT daily framework in plain words), research_v13.py / research_v14.py.
- traps.py chain now: scanner → heavy → breadth → narrative → news → direction.
- Presentation: Simple = Zen view (one verdict, 3 'stones': Aaj · Range · Levels, one view-change line; everything else under
  'Detail dekho'). Pro = Story · Trap Watch · Key levels; everything else under 'More detail'. Telegram = Zen (short).
- Hinglish rule: English market terms (weakness, strength, fake move, real move, range, liquidity) + simple Hindi connectors.

New results:
- Stocks validate the trap: daily 70% vs 28% back inside (10,983 vs 14,015 cases), weekly 64% vs 37%.
- Sensex 10:15 bias table: all 6 situations ≈ coin flip. Heavyweight 10:15 patterns: no edge.
- Quarterly shift (ICT): not proven. Index SMT (Sensex/Nifty/Bank Nifty): not proven.
- Heavyweight breadth at new highs/lows: daily highs weak (11% vs 4% stayed top), weekly no edge.
  Fact: new 20-day Sensex highs were exceeded within 10 days ~9 of 10 times.
- v13 trap ablation (location, room, weekly bias, inducement; index + 49 stocks): NO layer made the trap a profitable
  trade after costs. Use the trap to read the range, not as an entry.
- PROVEN (v13): daily opening gap (NDOG) — prior close touched same day: Sensex 52% vs 45% control (z 5.0),
  Nifty 51% vs 41% (z 7.1). Weekly gap (NWOG): no edge.
- v14 gap-fill as a trade (enter at open, target prior close):
  - INDEX stop = gap size (1:1): -0.037R after 0.03% (z -0.9, halves [0.075, -0.151]) -> No edge
  - INDEX stop = gap size (1:1) · big gaps: +0.013R after 0.03% (z 0.8, halves [0.032, -0.006]) -> No edge
  - INDEX stop = gap size (1:1) · small gaps: -0.066R after 0.03% (z -1.0, halves [0.096, -0.238]) -> No edge
  - INDEX stop = 0.5 ADR: +0.003R after 0.03% (z -0.0, halves [0.084, -0.08]) -> No edge
  - INDEX stop = 0.5 ADR · big gaps: +0.085R after 0.03% (z 1.5, halves [0.118, 0.053]) -> No edge
  - INDEX stop = 0.5 ADR · small gaps: -0.045R after 0.03% (z -1.0, halves [0.091, -0.19]) -> No edge
  - STOCKS stop = gap size (1:1): -0.048R after 0.03% (z -2.7, halves [-0.007, -0.084]) -> No edge
  - STOCKS stop = gap size (1:1) · big gaps: -0.012R after 0.03% (z -1.7, halves [0.007, -0.026]) -> No edge
  - STOCKS stop = gap size (1:1) · small gaps: -0.061R after 0.03% (z -3.2, halves [-0.011, -0.105]) -> No edge
  - STOCKS stop = 0.5 ADR: -0.014R after 0.03% (z -1.2, halves [0.022, -0.044]) -> No edge
  - STOCKS stop = 0.5 ADR · big gaps: +0.007R after 0.03% (z -2.0, halves [0.045, -0.022]) -> No edge
  - STOCKS stop = 0.5 ADR · small gaps: -0.021R after 0.03% (z -1.2, halves [0.014, -0.052]) -> No edge
- Silver Bullet (09:30–10:30, 13:30–14:30 IST, existing 15m rule) frozen; live-only stats from 2026-11-29 in intraday.json.

Proven list now: first-hour extreme (78%), daily trap (71% / stocks 70%), weekly trap (61–64%), daily gap fill (NDOG),
calibrated reach odds. Everything directional remains unproven.


## Note — external ICT PD-array research (1 Dec 2026)
- Report claimed NWOG 50% touch 84.9% (z +15.3) and NDOG 50% touch 68.1% (z +12.45) vs a 50% baseline.
  Our v13 equal-distance control: NWOG 82% vs 85% (no edge); NDOG CE 70% vs 63-67% (Nifty z 5.3, Sensex z 1.9).
  -> NWOG not adopted; NDOG kept (modest). 09:15 opening FVG as blind entry fails (agrees with ours).
- Adopted for display only: nearest unfilled 15-min FVG above/below (amber, ICT idea) and unfilled opening gap line (teal).
- Pro now uses tabs (one section at a time); Story shows top 3 reasons, rest folded.
- Telegram: morning sends 10:20-14:00 only; evening only after 15:35 (late GitHub runs stay silent).


## Note — US -> India study (2 Dec 2026)
scripts/us_study.py -> data/us_study.json. S&P 500, Nasdaq, VIX, crude, gold, DXY, US10Y vs Sensex since 2007. Only US closes before the Indian open are used. Holds = |z|>=3 and same sign (|z|>=1.5) in both halves. Research only; nothing shown on the dashboard until a test holds.

---

## Update — 05 Dec 2026: AI news ranking, US snapshot, Telegram AI assistant on Cloudflare, Kotak live data

### 1. Daily schedule (unchanged, all IST, Mon–Fri)
| Time | Trigger | Workflow / script | Telegram |
|---|---|---|---|
| 08:45 | cron-job.org "Market Pulse pre-open" (GitHub cron 08:45 = backup) | preopen.yml → scripts/preopen.py | 🌅 Pre-open (gap, US line, day-type lines) |
| 10:30 | cron-job.org "Market Pulse morning" | trap.yml → scripts/traps.py + trap_alert.py | ☀️ 10:15 state (first-hour day-type line if small first hour) |
| 20:15 | cron-job.org "Market Pulse evening" (GitHub cron = late backup, stays silent via guards) | update.yml → build scripts + news_rank.py + telegram_brief.py | 🌙 Evening brief |
Guards: alert_state.json keys morning / evening / preopen (once per day). Evening brief refuses 09:00–15:35 — do NOT press "Run workflow" on update.yml during the day/morning, it would send tonight's brief early.

### 2. News ranking with AI (new)
- scripts/news_rank.py: scores each headline with OpenRouter Decisions model `antdigital/lingdt-decision-fast-1.0:free` (endpoint POST https://openrouter.ai/api/alpha/decisions; questions: noul "moves_india", choice "topic").
- Score: w = 0.6 × keyword weight + 6 × p(moves India) + 1.5 if topic fed_us − 5 if promo pitch ("ETFs to", "stocks to buy"...). Original weight kept as w_kw. Items re-sorted; topic tag added only when headline has no tags.
- Runs as its own step "Rank news (AI order, keyword fallback)" in update.yml after "Build bias, story and ICT map" (news.json is built inside ict_engine → extras → traps → news.main). continue-on-error; if key missing / model fails → "keyword order kept".
- Secret: OPENROUTER_API_KEY (GitHub Actions + Colab). telegram_brief.py picks 📰 by -w, so it uses the AI order automatically.
- Morning trap.yml rebuilds news in keyword order (not ranked; deliberate — avoids delaying the 10:30 alert).
- Tested 03 Dec: model top picks = RBI MPC, rupee/outflows, crude+US yields, sell-off triggers; junk pushed down. Weakness: underrates Fed/US items (hence +1.5), near-binary scores (use for ordering only).
- Rejected: openai/gpt-6-luna-decisions as a direction/odds source (model guesses ≠ tested stats).

### 3. US overnight snapshot in preopen.json (new)
- preopen.py appends a block `_us_snapshot()` under `if __name__ == "__main__"`: S&P (^GSPC), Nasdaq (^IXIC), VIX (^VIX) last COMPLETED US session (bars dated before today IST) → preopen.json key "us": {spx|ndx|vix: {date, last, chg}} (chg = fraction).
- Reason: data/us_overnight.json was never committed by preopen.yml; preopen.json is.

### 4. Dashboard
- Redesign (new.html / eink.css / newapp.js) built, reviewed, REMOVED on user request (commit dd336df "Remove redesign preview"). Old index.html remains the dashboard.
- Long-term focus (user OK'd): CSS block "Long-term focus: hidden sections" to append to extra.css (via GitHub web editor) hides Pro sections #ict #bias #global #scanner #intraday #backtest #guide #news and their #psub links; keeps Market Story, Key levels, Trap Watch, Positioning, chart. Delete the block to restore. Simple view untouched. (Confirm whether applied.)

### 5. Telegram AI assistant — Cloudflare Worker "market-pulse" (new, 24×7)
URL: https://market-pulse.punkesh93.workers.dev  · bot @ICTMarketPulseBot · only TELEGRAM_CHAT_ID 897779425 is answered.
Code backup: worker/market-pulse-worker.js in this repo (paste latest from Cloudflare editor whenever it changes).

Design rule: CODE computes every number; Groq (openai/gpt-oss-120b, fallback llama-3.3-70b-versatile) only picks tools and writes Hinglish. A number guard checks every number in the AI reply against tool outputs + conversation; on mismatch the bot sends the exact tool data instead. ITM tables are sent exactly as computed (AI text replaced).

Routes: POST /tg (Telegram webhook, header X-Telegram-Bot-Api-Secret-Token = WEBHOOK_SECRET) · GET /setup?key=WEBHOOK_SECRET (sets webhook; re-run after any bot-token change) · GET /test?key=WEBHOOK_SECRET (7 checks: KV, Kotak token, Groq, Telegram, Kotak chain from Cloudflare, last cron snapshot, webhook URL) · GET / ("running").
Commands: /help /live [nifty] /itm <target> <stop|points> [ce|pe] [nifty] /state /levels /pd /stat <topic> /ict <term> /reset. Free Hinglish works; default index Sensex.
Tools (AI): live_now, market_state, levels, pd_arrays, itm_table, stat (HISTORY), ict_term (HISTORY + meaning).
Data sources: GitHub Pages data/*.json (intraday, traps, narrative, direction, daytype_today, heavy, research files…) cached 120 s; Kotak option chain for live.
Labels enforced: TODAY vs HISTORY numbers never mixed; "NEXT SESSION" vs "baaki din" range (during market hours direction.next with asof=today is labelled rest-of-day); ICT AMD/heavyweights = context, proven nahi; NDOG 50% CE = chhota real edge (52% vs 45%); trap = Proven (71% vs 26%, weekly 61% vs 34%).
NDOG/open uses traps.json daily.open / prev_close (first 15-min candle open, e.g. 03 Dec 84,167; Yahoo daily open differs ~33 pts).
Chat memory: KV key hist:<chatId>, last 8 messages, 30 min window (TTL 1 h). /reset clears.
Live engine: Cron Trigger `* 3-10 * * MON-FRI` (UTC; NOTE Cloudflare weekday numbering 1 = Sunday, so never use 1-5). Code acts only 09:14–15:31 IST. Each run: Kotak option chain for SENSEX (bse_fo) and NIFTY (nse_fo), count 20 → KV key "live": {t, date, idx:{SYM:{spot, prevClose, fut, expiry, lot, open, hi, lo, fhHi, fhLo}}, err}. High/low/first-hour = 1-minute samples (approx). Live trap check vs PDH/PDL (from traps.json; uses "Today high/low" levels when traps.daily.date < today).
ITM calculator: nearest 4 ITM strikes + ATM; IV from LTP (Black-Scholes, r 6.5%), value at target/stop with T − 30 min, delta, time value (₹ and % of premium), decay per 15 min, capital per lot, net ₹ gain/loss per lot after CHARGES = ₹73 (user's average round trip), R = net reward ÷ net risk. Sort: R (1 decimal) then lower time-value %. No target → next liquidity level from traps levels as "reference target" (labelled, not a recommendation). Stop < 1000 = points. ESTIMATE only; bid-ask not included.
Cloudflare settings: KV namespace MP_KV, binding variable name MP_KV (case-sensitive; code also accepts mp_kv). Secrets (type Secret, values never in repo/chat): TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, GROQ_API_KEY, KOTAK_TOKEN, WEBHOOK_SECRET. Optional KOTAK_BASE_URL (default https://e43.kotaksecurities.com/).
Free-plan limits fine: ~380 KV writes/day from cron + chat; 10 ms CPU per request.
Colab assistant (bot loop via getUpdates) is RETIRED — do not run it (conflicts with the webhook).

### 6. Kotak Neo Trade API findings (account UCC in Colab secret KOTAK_UCC)
- Login (TOTP + MPIN) works: POST mis.kotaksecurities.com/login/1.0/tradeApiLogin → tradeApiValidate; baseUrl e43.kotaksecurities.com. Mobile must include +91.
- WORKS with only `Authorization: <consumer key>` (no login): GET {base}market-data/1.0/watchlist/option-chain?exchange=bse_fo&underlying=SENSEX[&expiry=YYYY-MM-DD][&count=N] → common_data, call[], put[] (inst.strkPrc, quote.ltp/o/h/l/c/vol, oi.cur/prev, moneyness), spot {ltp, prevClose}, future {ltp}. Also watchlist/expiries.
- FAILS 424 "Consumer key invalid": script-details/1.0/quotes and masterscrip/file-paths (both old and regenerated keys). Email to neo.api@kotak.com pending/recommended.
- historical/details: interval values unknown ("1","minute","15minute" invalid; others hit 429 rate limit). Rate limit 10 req/s.
- WebSocket: SDK create_websocket() connects (wss://sfeed.kotaksecurities.com/apifeed); methods subscribe_index / subscribe_scrips(WsToken). Not used (Worker polls the chain each minute instead).
- SDK: pip kotakneoapi 3.0.13 (neo_api_client). Endpoint map in settings.py.
- Static IP is required only for ORDER placement — we never place orders.

### 7. Security (05 Dec)
All keys were rotated after being exposed in screenshots: Telegram bot token (BotFather revoke → update Cloudflare, GitHub Actions secret TELEGRAM_BOT_TOKEN, Colab), Groq key, Kotak consumer key, WEBHOOK_SECRET. Store in Cloudflare as type Secret only. Never screenshot Variables pages.
A second app ("My Assistant" general agent; KV pk-agent-memory) answered one /help → it was sharing the same bot token. It must use its own bot token.

### 8. Open items
1. Kotak quotes/scripmaster 424 → email Kotak; not blocking (option chain covers spot + strikes).
2. Verify Monday 07 Dec: 08:45 pre-open arrives (new GitHub token), /test check 6 shows fresh snapshot after 09:15, /live works, "abhi trap bana?" live.
3. Confirm extra.css long-term-focus block applied; Simple view not changed.
4. Ideas next: live first-hour-size flag (needs ATR in Worker), live rest-of-day 70% range, Bank Nifty chain, live alerts pushed from cron (trap formed / range used / FVG touch), daily option-chain logging to KV/R2 for future ITM-depth tests, Groq weekly narrative, trade journal from Zerodha/Kotak P&L files, ATR-based stop suggestions (labelled).
5. Earlier items still open: watch-signal review Feb–Mar 2027; purple 85,330 line on user's chart; NSE PE/PB test; holiday calendar for pre-open; launch questions (SEBI RA, data licence) before any sharing.

---

## Update — 06 Dec 2026: Assistant v2 (formatting, ITM without AI, live alerts, chain log, multi-user)

### Worker "market-pulse" v2 (Cloudflare) — what changed vs 05 Dec
- Formatting: all tool outputs (/state /levels /pd /live /stat) are short emoji lines; ITM table = HTML <pre> block (aligned header via padStart), one "Calculator top" line, two footers; buttons for /itm.
- ITM WITHOUT AI: plain messages with itm/atm/otm/strike/option (and not a concept question: kaise/how/what/methodology/difference…) go straight to the calculator. Parser: side words (upside/upar/up/bullish/call, downside/neeche/down/bearish/put; "ce/pe" only next to a number or itm/atm/otm — Hinglish "pe" means "on"), "SL 100"/"100 points" = stop points, "target 84177" or any number ≥1000 = target. Missing pieces filled from KV "itm:<chat>" (30 min); follow-up "SL 100 points" works when the previous ITM call was waiting. /itm with no args = repeat last table, else buttons (Sensex/BankNifty SL 100/150, Nifty 30/50).
- Concept questions → AI with new tool options_guide (ITM vs ATM vs OTM method; states that best depth is NOT yet tested).
- Number guard: on failure, one repair round ("rewrite using only tool numbers"); if still failing, sends tidy tool data.
- Trap wording everywhere: "aise din 71% range ke andar close vs 26% (close location, trade success nahi) — Proven". AI told never to call it success/accuracy.
- Models: openai/gpt-oss-120b → openai/gpt-oss-20b → llama-3.3-70b-versatile → llama-3.1-8b-instant (fallback chain for rate limits); errors are shown in the reply.

### Live alerts (cron, 09:20–15:25 IST, once per day per index, stored in KV live.alerts)
🪤 trap forming (first-hour sweep of PDH/PDL then back inside, from 10:16) · ⬆️/⬇️ break holding · ⏱ first hour small (≤0.39×ATR from ict.json; Proven 31% vs 22% both-sides break) · 📏 range ≥85% of ATR (context) · 🎯 NDOG 50% CE touch (gap ≥0.15%; History 52% vs 45%) · ✅ gap fill · 🧱 price inside an unfilled 15-min FVG (max 3/day/index).
Recipients = admin + approved users without "alertsoff:<id>". /alerts on|off per chat.

### Option-chain log (for future ITM-depth tests)
Every 15 min 09:15–15:30: KV "oc:<date>:<SYM>:<HHMM>" = {t, spot, fut, expiry, lot, s:[[strike, ceLtp, ceOi, ceVol, peLtp, peOi, peVol]…]}, TTL 180 days, SENSEX + NIFTY. Export: GET /export?key=WEBHOOK_SECRET&date=YYYY-MM-DD. Plan: after 4–6 weeks, Colab pulls exports into data/oc_log/ and tests ITM depth (1/2/3 strikes ITM vs ATM) on trap days and first-hour setups; only then label a depth "Proven".

### Multi-user
Admin = TELEGRAM_CHAT_ID. KV "users" = [{id, name, added}]. Strangers get "private bot, send ID" and admin gets "👤 Access request … /adduser <id> <name>" (once/day per stranger, KV req:<id>). Admin commands: /adduser <id> <name>, /removeuser <id>, /users. /myid shows chat ID (groups have negative IDs). Per-user memory hist:<id>, ITM context itm:<id>.
Limits: Groq free tier ≈ 3–5 active users; Kotak data is a personal API (keep circle small/private); public or paid sharing needs SEBI RA registration first (not legal advice).

### Setup routes
/setup?key=… now sets webhook with allowed_updates [message, callback_query] AND setMyCommands. Re-run after deploy or bot-token change. /test adds 6b_alerts_today, 7_users, 8b_updates.

### KV budget (free 1,000 writes/day): ~380 live + ~52 chain logs + alerts + chat/ITM context. Watch if many users.

---

## Note — 07 Dec 2026: "70% range" test & Yahoo daily-high discrepancy

- **70% range out-of-sample check**: `direction.py` uses independent one-sided 70th percentiles (`q0.70(up)` and `q0.70(dn)`). On expanding walk-forward OOS (`n = 1,213` days, `2022-01-03` to `2026-12-04`), each edge holds ~70% alone (`high <= high70` `70.90%`, `low >= low70` `68.18%`), **close inside `[low70, high70]` is `65.21%` (`z = -3.64`)**, and **two-sided full High & Low inside is only `39.98%` (`z = -22.81`)**. Rest-of-day (`n = 65` days, `2026-08-31` to `2026-12-04`): full H/L inside `18.46%` (`z = -9.07`), close inside `64.62%`. Labelled **"estimate"** (not "Proven") in Telegram; measured stats saved in `data/range_stats.json`.
- **Dashboard labels still saying "70% range" (need the same correction)**:
  - `simple.js` line 102 (`"baaki din (70%)"`)
  - `simple.js` line 103 (`"next session (70%)"`)
  - `simple.js` line 143 (`"Range (70%): ..."`)
  - `simple.js` line 144 (`"Aaj ka 70% range: ..."`)
  - `scripts/direction.py` line 222 (CLI print `"Next session 70% range"`)
- **Yahoo daily-high discrepancy (`07 Dec 2026`)**: Yahoo Finance `^BSESN` daily bar on `2026-12-07` reported `High = 84,505.04` vs TradingView `84,278.77`. Across the last `66` trading days in `data/intraday_hist/SENSEX_15m.csv` vs `data/prices.json`, `25` of `66` days differ by `> 0.1%` between Yahoo daily and 15-min max/min.
- **Data-quality status**: Proven results were computed on Yahoo data; data-quality re-check in progress (25/66 recent days show daily vs 15m differences > 0.1%).

---

## Update — 08 Dec 2026: Telegram wording, flag-only H/L check, and "andaza" range labels

- **Telegram messages (`scripts/preopen.py`, `scripts/trap_alert.py`, `scripts/telegram_brief.py`, `scripts/daytype.py`)**: Rewritten in plain Hinglish (one idea per bullet, signed/unit numbers, `"official"` labels on prior session high/low/close, `"Proven"` only on two-number stats, `78%` first-hour fact in `preopen` only, conditional `"Agar open ... hua"` + `context` for `62%` outside-open, `daytype` date-prefixed and skipped if not today's date).
- **Range labels (`simple.js`, `scripts/direction.py`, `data/range_stats.json`)**: Replaced `"70%"` range labels with `"andaza"` + measured OOS coverage (`close ~65% inside; whole day ~40%`); bumped CSS/JS asset versions in `index.html` to `?v=202612072325`.
- **Flag-only data check (`scripts/common.py` `check_latest_hl`, `preopen.py`, `traps.py`)**: Compares latest completed session's official daily High/Low vs 15-min max/min; never alters `PDH`/`PDL`, writes `hl_check` JSON and a 1-line Telegram warning if `> 0.1%`.
- **Repo privacy**: `team/` added to `.gitignore`; all proprietary playbook/journal/backtest/compliance work lives in the private repo.
