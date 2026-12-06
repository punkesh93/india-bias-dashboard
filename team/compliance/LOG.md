# Compliance & Market — Session Log

## 2026-12-06 — Role F Initial Compliance, Data Licensing & Market Research

- **What was done:**
  - Reviewed `HANDOVER.md` to map Market Pulse's current features (Proven stats, frozen Watch signals, `/itm` calculator, `trap_log.json`/`bias_log.json`/`oc:` option-chain logs, `@ICTMarketPulseBot` `/adduser` multi-user flow) and data sources (`yfinance`, NSE OI, Kotak Neo personal API).
  - Researched 2024–2026 SEBI regulations (RA 2024/2025 amendments, BSE RAASB deposit slabs, ₹1,51,000 fee cap, Feb 4, 2025 Retail Algo circular `SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/0000013` & Apr 1, 2026 applicability, SEBI PaRRVA circular `SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/51`, SEBI Finfluencer & Ad Code rules, ASCI BFSI guidelines).
  - Researched NSE Data & Analytics Ltd. commercial licensing, TrueData/Global Datafeeds pricing, Kotak Neo API & `yfinance`/NSE scraping terms.
  - Researched Indian retail F&O market size (SEBI FY22–FY24, FY25, FY26 studies) and competitor pricing (Sensibull, Opstra, Streak, AlgoTest, Tradetron, SEBI RA channels), and designed a ₹5,000 price test plan.
- **Files changed:**
  - Created `team/compliance/compliance_and_market.md`
  - Created/updated `team/compliance/LOG.md`
- **Results:**
  - Complete source-backed report covering all 6 required areas and a 6-point lawyer confirmation checklist tailored to Market Pulse.
- **Open questions:**
  - Legal counsel confirmation needed on the 6 grey areas in Section 6 (especially Watch signals, `/itm` auto-reference target + "Calculator top", PaRRVA impact on `trap_log`/`bias_log`, and free `/adduser` / public GitHub Pages data redistribution).
- **Next step:**
  - Lead agent & owner to review `team/compliance/compliance_and_market.md`, decide between RA partnership vs. own Individual RA vs. pure non-directional SaaS, and book a 1-hour SEBI-lawyer review before any public/paid launch.
