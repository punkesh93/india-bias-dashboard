# Market Pulse — Compliance, Data Licensing & Market Strategy Report

**Prepared by:** Role F (Compliance & Market)  
**Date:** 6 December 2026  
**Repo / Branch:** `india-bias-dashboard` (`team`)  
**Status:** Draft for Lead Agent & Owner Review (Legal Counsel Sign-Off Required Before Monetization)

---

## Executive Summary (Simple Hinglish + Key Takeaways)

Agar Market Pulse ko free personal tool se **paid product** banana hai, toh India mein SEBI aur exchanges ke rules bahut strict hain (especially 2024–2026 ke naye circulars ke baad):

1. **Signals / Market Bias bechne ke liye:**
   - **Sabse fast legal route (2–6 weeks):** Kisi existing **SEBI-registered Research Analyst (RA)** ke saath partner karna (aap tech/infrastructure platform bante ho, aur RA research + KYC + billing own karta hai) — *ya* NISM-XV pass karke kisi RA firm ke under kaam karna.
   - **Sabse clean & independent route (4–5 months):** Apna khud ka **Individual SEBI RA** (`INH` number) lena. Total upfront statutory fee sirf ~₹16,500 hai (NISM XV ₹1,500 + SEBI ₹5,000 + BSE RAASB up to ₹10,000), **plus ₹1,00,000 refundable lien-marked FD/liquid fund deposit** (150 clients tak).
2. **Automated / Semi-Automated Algo bechne ke liye:**
   - SEBI ke **Feb 4, 2025 Retail Algo Circular** (fully mandatory since **April 1, 2026**) ke hisaab se:
     - **White-box algo** (logic user ko visible/replicable): Broker empanelment + Exchange Algo-ID + Static IP + OAuth/daily 2FA zaroori hai.
     - **Black-box algo** (proprietary logic hidden): Provider ko **SEBI RA registration bhi lena mandatory** hai + har algo ke liye research report maintain karni hogi.
3. **Social Media & Performance Posting:**
   - **SEBI PaRRVA** (operational May 4, 2026) aur SEBI RA Ad Code ke under, self-calculated win rates, paper-trading/simulated logs, ya profit screenshots post karke paid product promote karna **banned** hai.
4. **Data Licensing:**
   - `yfinance`, NSE website scraping, aur **Kotak Neo personal API** ko paid/multi-user product mein redistribute karna Terms of Service violation hai. Commercial launch ke liye **authorized data vendor** (jaise TrueData ~₹2,599–₹3,999/mo + commercial redistribution clearance) ya **user-authenticated broker OAuth** chahiye.
5. **Market & Pricing Opportunity:**
   - India mein ~**79–87.5 lakh active retail F&O traders** hain (FY26), jismein **87.7% loss karte hain** (92% losses options mein). Market Pulse ka "honest odds / anti-hype" angle strong hai.
   - Competitor pricing ₹300–₹1,800/mo (tools) aur ₹2,000–₹10,000/mo (RA channels) ke beech hai. Hum **₹5,000 budget** se ek structured **Price Test Plan** run kar sakte hain (compliance gate clear hone ke baad).

---

## 1. Fastest Legal Route in India: Alerts/Bias vs. Automated Algo

### 1A. Route Comparison for Research Alerts / Market Bias / Signal-Style Alerts

| Route | Time to Market | Legal Ownership & Control | Key Regulatory Requirements | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **Option 1: Partner with / Work under a SEBI-Registered RA** | **2–6 weeks** (Fastest) | RA owns research, client KYC, MITC consent, and billing; you act as **Tech/SaaS infrastructure** (or NISM-XV certified employee/associated person). | SEBI Finfluencer / Association circular bans RAs from associating with unregistered persons who give advice/claims. Platform **must** remain strictly tech/infra; RA must review & sign off all signals/research. | Testing monetization fast before committing 4–5 months to own RA. |
| **Option 2: Own SEBI Research Analyst (RA) Registration (Individual)** | **4–5 months** (3–4 mo post-filing + NISM prep) | **100% yours** (`INH` registration number). Full control over brand, Telegram channel, and subscriptions. | Graduation/CFA + NISM-Series-XV + ₹1L+ lien-marked deposit (RAASB/BSE) + annual CA/CS compliance audit + KYC/MITC onboarding. | Long-term independent signal/research business. |
| **Option 3: Pure "Educational / Statistical Analytics" SaaS (No RA)** | **Immediate** (High Grey-Area Risk) | You own the SaaS tool. | **Strict boundary:** No buy/sell calls, no directional UP/DOWN bias, no target/SL, no "top strike" ranking. Even then, Watch signals + ITM calculator risk SEBI scrutiny as unregistered RA/IA. | Pure charting/historical stats tools (like basic Opstra/Sensibull analytics), **not** live directional alerts. |

**Sources (Section 1A):**
- SEBI (Research Analysts) Regulations, 2014 & 2024/2025 Amendments (SEBI / RAASB BSE): [sebi.gov.in](https://www.sebi.gov.in/), [bseindia.com](https://www.bseindia.com/) (accessed 2026-12-06 via grounding search).
- SEBI Circular on Association of Regulated Entities with Unregistered Persons (2024/2025) & Tech Platform-RA Partnerships: [legal500.com](https://www.legal500.com/), [alphaquark.in](https://www.alphaquark.in/), [buildwright.co.in](https://www.buildwright.co.in/) (accessed 2026-12-06).

---

### 1B. Route Comparison for Automated / Semi-Automated Algo

Governed by **SEBI Circular No. `SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/0000013`** (*"Safer participation of retail investors in Algorithmic trading"*, dated **February 4, 2025**), extended via **`SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/132`**, with **full mandatory applicability from April 1, 2026**.

| Algo Type | Definition under SEBI Feb 2025 Circular | Regulatory Requirements | Practical Verdict for Market Pulse |
| :--- | :--- | :--- | :--- |
| **Personal / Self-Coded White-Box** | Your own code running on your own account (< 10 orders/sec). | Static IP whitelisted with broker + OAuth + daily 2FA + Exchange Algo-ID tagging. No separate strategy approval needed if < 10 orders/sec. | **Only for personal trading.** Cannot be sold or run for other users. |
| **Commercial White-Box Algo** | Strategy logic, parameters, and rules are **fully transparent and replicable** by the retail user. | **Broker empanelment** (Algo Provider acts as agent; Broker is Principal) + Exchange Algo-ID + Static IP / broker-server hosting + kill switch & risk checks. | Viable if Market Pulse publishes exact open rules and integrates as an empanelled broker partner (e.g., via Kotak/Zerodha/Dhan partner program). |
| **Commercial Black-Box Algo** | Proprietary logic is **hidden / not replicable** by the user. | Everything above **PLUS** provider **MUST register as a SEBI Research Analyst (RA)**, maintain a detailed research report per algo, and register every logic change as a fresh algo with the exchange. | Highest compliance burden (RA + Broker Empanelment + Exchange Approval). |
| **Semi-Automated (1-Click Order from Signal)** | User clicks a button to fire an API order based on a signal. | If orders route via API, still triggers Static IP + OAuth/2FA + Algo-ID + Broker Empanelment. If user manually enters trade in their own broker terminal, it is **not** an algo order (but the signal itself still falls under RA rules). | Keep execution **manual on user's broker** initially; focus on RA/alerts first before adding API execution. |

**Sources (Section 1B):**
- SEBI Circular `SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/0000013` (Feb 4, 2025) & `SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/132` (2025): [sebi.gov.in](https://www.sebi.gov.in/), [nseindia.com](https://www.nseindia.com/), [bseindia.com](https://www.bseindia.com/), [cirrus.trade](https://cirrus.trade/) (accessed 2026-12-06).

---

## 2. Costs and Timelines (2025/2026 SEBI Circulars)

### 2A. SEBI Research Analyst (RA) — Fees, Deposits & Timelines

| Cost / Requirement | Individual / Partnership | Body Corporate / LLP | Notes & Source Basis |
| :--- | :--- | :--- | :--- |
| **Qualification** | Graduation in any discipline (or CFA) + **NISM-Series-XV** | Principal Officer + all analysts need Graduation + **NISM-Series-XV** | Regulation 7, SEBI RA Regulations |
| **NISM-Series-XV Exam Fee** | **₹1,500** (incl. GST) | **₹1,500** per certified person | NISM official fee; CPE renewal every 3 yrs (~₹2,500) |
| **SEBI Application Fee** | **₹2,000** (one-time) | **₹20,000** (one-time) | SEBI RA FAQ / Operational Circulars |
| **SEBI Registration Fee (5 yrs)** | **₹3,000** (Renewal: ₹1,000 / 5 yrs) | **₹30,000** (Renewal: ₹5,000 / 5 yrs) | SEBI RA FAQ / Operational Circulars |
| **RAASB (BSE) Admin Fee (5 yrs)** | **Up to ₹10,000** | Higher slab (varies by entity) | BSE acts as RAASB |
| **Mandatory Security Deposit** *(Regulation 8 — replaced old net worth)* | **≤ 150 clients:** ₹1,00,000<br>**151–300 clients:** ₹2,00,000<br>**301–1,000 clients:** ₹5,00,000<br>**1,001+ clients:** ₹10,00,000 | Same client-count slabs | Lien-marked FD or **liquid/overnight mutual fund units** in favour of BSE (RAASB). **Includes free-trial / non-paying clients.** |
| **Annual Compliance Audit** *(Regulation 25(3))* | Market-driven (CA/CS/CMA); *no fixed statutory fee* | Market-driven (CA/CS/CMA) | Must complete by **Sep 30**, submit to RAASB/BSE by **Oct 31** each year. |
| **Client Fee Cap** | **₹1,51,000 / year / family** (Individual/HUF) | **₹1,51,000 / year / family** (Individual/HUF) | Max 1 year advance fee allowed. Corporates/Accredited Investors exempt. |
| **Approval Timeline** | **3–4 months** post-Form A filing (**4–5 months** incl. NISM XV) | **3–5 months** post-Form A filing | Filed online via BSE RAASB portal -> BSE scrutiny -> SEBI `INH` grant. |

### 2B. Partnering with RA vs. Empanelled Algo Provider

| Route | Upfront Statutory Cost | Ongoing Cost | Typical Timeline |
| :--- | :--- | :--- | :--- |
| **Partnering with SEBI RA** | ₹0 SEBI fee (₹1,500 if taking NISM XV) | Commercial revenue share / SaaS fee + KYC/MITC tech cost | **2–6 weeks** |
| **Empanelled Algo Provider** | Broker onboarding + exchange approval fees (varies by broker) | Static IP hosting + API/server infra + annual audit (+ RA costs if Black-Box) | **2–6+ months** |

**Sources (Section 2):**
- SEBI RA Third Amendment Regulations & 2025 Operational Circulars (Jan/Aug 2025), BSE RAASB Portal, NISM Series XV: [sebi.gov.in](https://www.sebi.gov.in/), [bseindia.com](https://www.bseindia.com/), [nism.ac.in](https://www.nism.ac.in/), [alphaquark.in](https://alphaquark.in/), [intellix.in](https://intellix.in/), [buildwright.co.in](https://www.buildwright.co.in/) (accessed 2026-12-06).

---

## 3. Rules on Posting Performance on Social Media

1. **Broad Definition of "Advertisement" (SEBI RA Ad Code):**
   - Any post on Telegram, X (Twitter), YouTube, Instagram, or website that expressly or impliedly promotes a paid subscription or service is an **Advertisement** (2024/2025 SEBI guidelines).
   - Every promotional post must display: RA's **registered name, SEBI `INH` number, logo**, and the verbatim standard warning (*"Investments in securities market are subject to market risks. Read all the related documents carefully before investing"*) in ≥10pt font (and **spoken aloud** in videos/reels).
2. **No Assured Returns, Profit Screenshots, or Testimonials:**
   - Guaranteed/assured return claims, cherry-picked winning calls, client testimonials, and P&L profit screenshots are **strictly prohibited**.
3. **SEBI PaRRVA (`SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/51`, April 4, 2025):**
   - **PaRRVA** (Past Risk and Return Verification Agency) = **CARE Ratings Limited**, with **NSE** as PaRRVA Data Centre (PDC).
   - **Timeline:** Regular operations started **May 4, 2026**; onboarding deadline **September 3, 2026**; pre-PaRRVA interim CA-certified mechanisms expire **May 3, 2028**.
   - **Impact on Paper-Trade / Simulated Logs:** Self-calculated win rates, unverified backtests, and **simulated/paper-trading logs** cannot be advertised as performance metrics in public marketing. Claims must be backed by PaRRVA-verified, time-stamped, exchange/PDC-linked records.
4. **Finfluencer Rules & ASCI BFSI Guidelines:**
   - SEBI-registered entities cannot pay or partner with unregistered finfluencers.
   - **ASCI BFSI Influencer Guidelines** require upfront qualification disclosure (SEBI registration for securities), and clear `#ad` / `#collab` tags (both text and audio/visual) without hiding behind `...more`.
   - **Platform Verification:** Google and Meta mandate SEBI advertiser verification before running financial-services ads.

**Sources (Section 3):**
- SEBI Circular `SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/51` (Apr 4, 2025) & PaRRVA rollout: [sebi.gov.in](https://www.sebi.gov.in/), [advisordeck.in](https://www.advisordeck.in/), [scalesafe.co.in](https://www.scalesafe.co.in/) (accessed 2026-12-06).
- SEBI Ad Code & Finfluencer Rules, ASCI BFSI Guidelines: [ascionline.in](https://www.ascionline.in/), [legal500.com](https://www.legal500.com/), [mehta-mehta.com](https://www.mehta-mehta.com/) (accessed 2026-12-06).

---

## 4. Data Licensing: Current Stack vs. Commercial Requirements

### 4A. Legal Status of Market Pulse's Current Data Sources

| Data Source | Current Use in Repo | Free / Personal Tool Status | Paid / Multi-User Product Status |
| :--- | :--- | :--- | :--- |
| **`yfinance` (Yahoo Finance)** | OHLCV & VIX/macro series (`fetch_prices.py`) | Tolerated for personal R&D, though unofficial. | **Non-compliant.** Yahoo Finance ToS explicitly prohibits automated scraping, mass extraction, and **commercial use**. High risk of IP blocks/outages. |
| **NSE Public Website Data** | Participant-wise OI daily CSV (`fetch_nse.py`) | Personal viewing/analysis. | **Non-compliant for automated scraping/redistribution.** NSE website ToS prohibits automated scraping, data mining, and commercial redistribution without written consent. |
| **Kotak Neo Personal API** | Live Sensex (`bse_fo`) & Nifty (`nse_fo`) option chain in Cloudflare Worker (`market-pulse-worker.js`) | Allowed for **personal** use under owner's UCC (no static IP needed since no orders are placed). | **Non-compliant.** Broker retail APIs prohibit **redistributing, publishing, or streaming** market feeds to third parties; risks UCC blacklisting and API termination. |

### 4B. Commercial Market Data Licence Options & Approximate Costs

1. **Direct NSE Data & Analytics Ltd. (DotEx) Licence:**
   - **Real-Time L1 / Vendor Feeds:** Fixed annual fees typically **₹20 Lakhs – ₹45 Lakhs+/year**, plus variable per-user fees (~**₹800 – ₹2,500+/user/month**).
   - **Non-Display Usage (Algo/Backtesting):** ~**₹23 Lakhs – ₹35 Lakhs+/year** per site.
   - **15-Minute Delayed Data:** ~**₹1.4 Lakhs/year** per site.
   - *Verdict:* Cost-prohibitive at early stage.
2. **Authorized NSE Data Vendors (e.g., TrueData, Global Datafeeds):**
   - **TrueData baseline API pricing (excl. 18% GST):** Real-Time Only ~**₹2,599/mo**, Historical Only ~**₹2,599/mo**, Combined RT + Historical ~**₹3,999/mo**; specialized Option Chain/Snapshot APIs ~**₹2,000 – ₹7,500+/mo**.
   - **Important:** Standard developer plans cover internal/single-user consumption. Displaying or redistributing data to paying SaaS/Telegram users requires an **authorized vendor redistribution agreement** + exchange per-user reporting.
3. **User-Own-Broker OAuth Architecture (Cost-Effective Alternative):**
   - Each paying user connects their **own** broker account (Zerodha/Upstox/Dhan/Kotak) via OAuth in the app, so live data is fetched under the **user's own retail broker entitlement** rather than redistributed from your server.

**Sources (Section 4):**
- NSE Data & Analytics Ltd. Tariff / Policies & Website ToS: [nseindia.com](https://www.nseindia.com/) (accessed 2026-12-06).
- Kotak Neo Trade API Terms: [kotakneo.com](https://www.kotakneo.com/) (accessed 2026-12-06).
- TrueData / Global Datafeeds Commercial Pricing: [truedata.in](https://www.truedata.in/), [globaldatafeeds.in](https://www.globaldatafeeds.in/), [fyers.in](https://www.fyers.in/) (accessed 2026-12-06).

---

## 5. Market Size, Competitor Pricing & ₹5,000 Price Test Plan

### 5A. Indian Retail F&O / Options Trader Market Size (SEBI Studies)

| Period | Source | Active Individual F&O Traders | % Loss-Makers | Aggregate Net Losses | Key Structural Insight |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FY22–FY24** | SEBI Study (Sep 2024) | **1.13 crore** (11.3M) unique | **93%** | **> ₹1.81 lakh crore** (avg ~₹2L/trader) | Only **~1%** earned net profit > ₹1L after costs; >75% of losers kept trading. |
| **FY25** | SEBI F&O Update | ~1.06 crore+ | **91%** | **₹1,05,603 crore** (+41% YoY) | Transaction costs & frequent churn drove deeper net losses. |
| **FY26** | SEBI F&O Update | **~79 – 87.5 lakh** (~18–20% drop) | **87.7%** | **₹91,685 crore** | **~92%** of all retail losses came from **options trading**. |

**Sources (Section 5A):**
- SEBI F&O Studies (Sep 2024 & FY25/FY26 updates): [sebi.gov.in](https://www.sebi.gov.in/), [corplawupdates.in](https://www.corplawupdates.in/), [cernoquant.com](https://www.cernoquant.com/), [saral.money](https://www.saral.money/) (accessed 2026-12-06).

### 5B. Competitor Pricing Benchmark (India, 2025–2026)

| Competitor | Category | Free Tier | Paid Pricing (excl. GST unless noted) |
| :--- | :--- | :--- | :--- |
| **Sensibull** | Options Analytics & Strategy Builder | Basic option chain, verified P&L, FII/DII (**100% Free for Zerodha users**) | **~₹800 – ₹1,800/mo** for other brokers (frequent multi-year promos) |
| **Opstra (Definedge)** | Options Analytics, Simulator & Backtester | 15-min delayed data, max 2 active trades | **~₹1,300/mo**, **₹6,000 / 6 mo**, **₹11,000 / yr** (+18% GST) |
| **Streak (Zerodha)** | No-Code Strategy Builder & Execution | Limited trial | **~₹600 – ₹4,000+/mo** across tiers |
| **AlgoTest** | Options Backtesting & Algo Execution | 25 standard backtests/week | Starter credits **₹499**; Unlimited backtest/signal **~₹1,299 – ₹1,599/mo** (~₹6,999 / 6 mo + GST) |
| **Tradetron** | Cloud Algo Marketplace & Execution | Free "Live Offline" (paper trading) | **~₹300/mo** (1 live deployment) to **₹1,200+/mo** (5 deployments, +18% GST) |
| **SEBI-Registered RA Channels** | Telegram / Research Calls | Rare / limited free market views | **₹2,000 – ₹10,000+/mo**; **₹5,000 – ₹25,000/qtr–6mo**; **₹30,000 – ₹1,00,000+/yr** (SEBI cap: ₹1,51,000/yr/family) |

**Sources (Section 5B):**
- [sensibull.com](https://www.sensibull.com/), [algotest.in](https://www.algotest.in/), [tradetron.tech](https://www.tradetron.tech/), [streak.tech](https://www.streak.tech/), [knowyourbrokerage.in](https://www.knowyourbrokerage.in/), [stockgainers.co.in](https://www.stockgainers.co.in/) (accessed 2026-12-06).

### 5C. Concrete Price Test Plan Starting from ₹5,000

> [!IMPORTANT]
> **Compliance Gate First:** Do **not** collect money or launch public signal tiers until a securities lawyer confirms your chosen route (either pure educational tool with directional signals removed, OR RA partnership / own RA registration + commercial data feed).

**Budget Allocation (₹5,000 Seed Test):**
1. **Legal Pre-Check / Consultation:** ₹2,500–₹3,500 (1-hour targeted review with a SEBI-practice lawyer on the checklist in Section 6).
2. **Landing Page + Waitlist / Payment-Intent Smoke Test:** ₹0–₹500 (Lovable/GitHub Pages + Google Form/Typeform + Razorpay payment-intent link *only after compliance clearance*).
3. **Targeted Audience Reach (Optional):** ₹1,000–₹2,000 (small targeted test or organic communities like Twitter/X & Sensex trader groups; zero return claims).

**Tiers to Test (Anchored vs. Competitors):**
- **Free Tier (Top-of-Funnel):** Daily post-market Sensex/Nifty summary + **Proven statistical facts** (EOD/delayed, purely educational).
- **Pro Analytics / Bot Tier (Target: ₹499/mo or ₹1,299/quarter):** Live Trap Watch, Focus levels, ITM Risk Calculator (purely user-inputted target/SL, no auto-target), News ranking. Priced below Opstra/AlgoTest (₹1,300–₹1,600/mo).
- **Founding Member Cohort (Target: ₹1,999 for 3 months or ₹4,999/year):** Capped at **25–50 founding members** (keeps total client count safely under the **150-client ₹1L RA deposit slab** if operating under RA).

**Validation Metrics & Guardrails:**
- **Step 1 (Smoke Test — 2 weeks):** Measure click-to-waitlist conversion on pricing tiers without collecting money. Target: **≥ 5% of active free readers** selecting a paid tier.
- **Step 2 (Founding Cohort — 4 weeks):** Collect payment from 10–25 users with a **14-day 100% no-questions-asked refund guarantee** (reduces buyer friction and dispute risk).
- **Pass/Kill Thresholds:**
  - **Pass:** ≥ 10 paying users, **< 10% refund rate**, and **≥ 60% Month-2 retention** (or renewal intent).
  - **Pivot/Kill:** < 5% waitlist conversion or > 20% refunds -> revisit product value (e.g., Sensex options traders may want broker-connected execution/journal more than alerts).

---

## 6. Lawyer Confirmation Checklist (Specific to Market Pulse Features)

Before sharing Market Pulse publicly or charging ₹1, ask a **SEBI/securities lawyer** to confirm these 6 exact grey areas from the current codebase (`HANDOVER.md`):

1. **Proven Stats (`first-hour extreme 78%`, `daily trap 71% vs 26%`, `NDOG 52% vs 45%`):**
   - *Question:* Does publishing historical statistical probabilities on Sensex/Nifty/49 stocks qualify as **exempt investor education / general statistical commentary**, or does applying them live during market hours (e.g., 10:15 AM trap forming) turn them into a **Research Report** under SEBI (RA) Regulations, 2014?
2. **Watch Signals & Live Alerts (`w_smt_high`, `w_heavy_down`, `w_trap_high`, `w_break_down`, `w_heavy_up`, `UP`/`DOWN` bias):**
   - *Question:* Even though `config.js` sets `showTradeLevels: false` and Watch signals are labelled *"unproven / near-misses"*, do real-time directional triggers (`UP` / `DOWN`) pushed via Telegram/app legally constitute **research recommendations** requiring SEBI RA registration?
3. **ITM Calculator (`/itm` with `"Calculator top"` ranking & auto `"reference target"`):**
   - *Question:* When a user omits a target and the bot auto-fills a liquidity level from `traps.json` as a *"reference target"*, computes net ₹ reward/risk after ₹73 charges, and ranks strikes (`"Calculator top"`), does that cross into **Research Analyst (RA)** or **Investment Adviser (IA)** territory? Would requiring the user to manually input *both* target and stop-loss eliminate this risk?
4. **Paper-Signal & Live Tracking Logs (`trap_log.json`, `bias_log.json`, `oc:<date>:<SYM>:<HHMM>`):**
   - *Question:* Can Market Pulse publicly display out-of-sample hit rates of Watch signals or future ITM-depth backtest results on GitHub Pages/social media, or does **SEBI PaRRVA** (`SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/51`) prohibit displaying unverified/simulated performance metrics even with disclaimers?
5. **Free Multi-User Sharing (`@ICTMarketPulseBot` `/adduser` + Public GitHub Pages):**
   - *Question:* Does sharing live Watch alerts and Kotak-derived option-chain outputs for **free** with friends/small circles via `/adduser` or public GitHub Pages still trigger SEBI RA rules (since SEBI counts non-fee-paying/free-trial users as "clients" and restricts unregistered public dissemination of market calls)?
6. **Data Redistribution Exposure (`yfinance`, NSE OI, Kotak Neo API):**
   - *Question:* Does serving `yfinance` and NSE participant-wise OI JSONs on a **public** GitHub Pages repo (`india-bias-dashboard/data/*.json`) and caching Kotak Neo option chains in Cloudflare KV for `/adduser` recipients create immediate ToS/IP liability even while the product is free?

---
*End of Report.*
