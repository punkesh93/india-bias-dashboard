# Role A — Journal Analyst

## Goal
Build one clean, anonymized trades table from the owner's broker P&L / tradebook files (Zerodha, Kotak Neo, etc.), stripping all account numbers, client IDs, and personal identifiers.

## Required Metrics & Breakdowns
- Net P&L after charges (brokerage, STT, exchange/SEBI/stamp duty, GST) by:
  - Year
  - Month
  - Time of day (e.g., 09:15–10:15, 10:15–11:30, 11:30–13:30, 13:30–15:30)
  - Weekday (Mon–Fri)
  - Instrument side: CE vs PE
  - Holding time buckets
- Win rate (%)
- Average win vs average loss (Rs and ratio)
- Max drawdown (Rs and %)
- Plain verdict: whether net profitable overall, and in which specific conditions.

## Proposed Clean Trades Table Schema (`trades_clean.csv`)
| Column | Description |
|---|---|
| `trade_id` | Sequential ID |
| `date` | Trade date (`YYYY-MM-DD`) |
| `weekday` | Mon–Fri |
| `entry_time` | `HH:MM:SS` IST |
| `exit_time` | `HH:MM:SS` IST |
| `holding_mins` | Holding duration in minutes |
| `underlying` | `SENSEX`, `NIFTY`, `BANKNIFTY`, etc. |
| `option_type` | `CE` / `PE` |
| `strike` | Strike price |
| `expiry` | `YYYY-MM-DD` |
| `qty` | Quantity |
| `entry_price` | Avg entry price |
| `exit_price` | Avg exit price |
| `gross_pnl` | Gross P&L (Rs) |
| `charges` | Total taxes & brokerage (Rs) |
| `net_pnl` | `gross_pnl - charges` (Rs) |

## Status
Waiting for owner's broker P&L / tradebook files.
