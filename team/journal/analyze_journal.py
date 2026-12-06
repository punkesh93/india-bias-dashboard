#!/usr/bin/env python3
"""
Reproducible F&O Trade Journal Analyzer (Role A: Journal Analyst).

Reads anonymized broker P&L statement and tradebook XLSX files from
`team/journal/input/`, reconciles executions to round-trip trades,
allocates charges, writes `team/journal/trades_clean.csv`, and prints
all required statistical breakdowns and counterfactual rule analyses.

No client IDs or account numbers are stored or emitted anywhere.
"""

from __future__ import annotations

import csv
import datetime as dt
import glob
import math
import os
import re
import statistics
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable


REPO_ROOT = Path(__file__).resolve().parents[2]
JOURNAL_DIR = Path(__file__).resolve().parent
INPUT_DIR = JOURNAL_DIR / "input"
CLEAN_CSV_PATH = JOURNAL_DIR / "trades_clean.csv"


def read_xlsx_sheets(path: Path) -> dict[str, list[list[str | None]]]:
    """Parse an XLSX file into {sheet_name: rows} using only Python stdlib."""
    ns_main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    ns_rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    ns = {"m": ns_main, "r": ns_rel}

    with zipfile.ZipFile(path, "r") as z:
        wb_xml = ET.fromstring(z.read("xl/workbook.xml"))
        rels_xml = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rid_to_target = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels_xml}

        shared: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            ss_xml = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in ss_xml.findall(f"{{{ns_main}}}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{ns_main}}}t")))

        def col_idx(ref: str) -> int:
            m = re.match(r"([A-Z]+)", ref)
            if not m:
                return 0
            idx = 0
            for ch in m.group(1):
                idx = idx * 26 + (ord(ch) - ord("A") + 1)
            return idx - 1

        sheets: dict[str, list[list[str | None]]] = {}
        for sh in wb_xml.findall(".//m:sheet", ns):
            name = sh.attrib["name"]
            rid = sh.attrib[f"{{{ns_rel}}}id"]
            target = rid_to_target[rid]
            if not target.startswith("xl/"):
                target = "xl/" + target.lstrip("/")
            sh_xml = ET.fromstring(z.read(target))
            rows: list[list[str | None]] = []
            for row in sh_xml.findall(".//m:sheetData/m:row", ns):
                r_dict: dict[int, str | None] = {}
                for c in row.findall("m:c", ns):
                    ref = c.attrib.get("r", "")
                    t = c.attrib.get("t", "")
                    v_el = c.find("m:v", ns)
                    is_el = c.find("m:is", ns)
                    val: str | None = None
                    if t == "s" and v_el is not None and v_el.text is not None:
                        val = shared[int(v_el.text)]
                    elif t == "inlineStr" and is_el is not None:
                        val = "".join(x.text or "" for x in is_el.iter(f"{{{ns_main}}}t"))
                    elif v_el is not None and v_el.text is not None:
                        val = v_el.text
                    r_dict[col_idx(ref)] = val
                if r_dict:
                    max_c = max(r_dict.keys())
                    rows.append([r_dict.get(i) for i in range(max_c + 1)])
            sheets[name] = rows
        return sheets


def parse_pnl_statement(pnl_path: Path) -> dict[str, Any]:
    """Parse broker F&O P&L statement without retaining any client identifiers."""
    rows = read_xlsx_sheets(pnl_path)["F&O"]
    date_from, date_to = None, None
    charges_summary: dict[str, float] = {}
    summary: dict[str, float] = {}
    symbols: dict[str, dict[str, float]] = {}

    in_charges = False
    in_symbols = False
    for r in rows:
        c1 = (r[1] or "").strip() if len(r) > 1 and r[1] is not None else ""
        c2 = (r[2] or "").strip() if len(r) > 2 and r[2] is not None else ""

        m_period = re.search(r"from (\d{4}-\d{2}-\d{2}) to (\d{4}-\d{2}-\d{2})", c1)
        if m_period:
            date_from, date_to = m_period.group(1), m_period.group(2)
            continue

        if c1 in ("Charges", "Other Credit & Debit", "Realized P&L", "Unrealized P&L") and c2 and not in_charges:
            try:
                summary[c1] = float(c2)
            except ValueError:
                pass
            continue

        if c1 == "Account Head" and c2 == "Amount":
            in_charges = True
            continue

        if in_charges:
            if not c1:
                in_charges = False
            else:
                charges_summary[c1] = float(c2)
                continue

        if c1 == "Symbol" and c2 == "ISIN":
            in_symbols = True
            continue

        if in_symbols and c1:
            symbols[c1] = {
                "qty": float(r[3] or 0.0),
                "buy_val": float(r[4] or 0.0),
                "sell_val": float(r[5] or 0.0),
                "realized_pnl": float(r[6] or 0.0),
                "open_qty": float(r[9] or 0.0),
                "unrealized_pnl": float(r[12] or 0.0),
            }

    return {
        "date_from": date_from,
        "date_to": date_to,
        "summary": summary,
        "charges_breakdown": charges_summary,
        "symbols": symbols,
    }


def parse_symbol(sym: str) -> tuple[str, int, str]:
    """Extract (underlying, strike, option_type) from NSE/BSE option symbol."""
    m = re.match(r"^(NIFTY|SENSEX|BANKNIFTY|FINNIFTY|MIDCPNIFTY)(\d{2})([A-Z0-9]{3})(\d+)(CE|PE)$", sym)
    if not m:
        raise ValueError(f"Unrecognized option symbol format: {sym}")
    return m.group(1), int(m.group(4)), m.group(5)


def parse_tradebook(tb_path: Path) -> list[dict[str, Any]]:
    """Parse F&O tradebook executions, stripping client IDs."""
    rows = read_xlsx_sheets(tb_path)["F&O"]
    header_idx = None
    for i, r in enumerate(rows):
        if len(r) > 1 and r[1] == "Symbol":
            header_idx = i
            break
    if header_idx is None:
        raise ValueError("Could not find Symbol header row in tradebook")

    execs: list[dict[str, Any]] = []
    for r in rows[header_idx + 1 :]:
        if len(r) < 14 or not r[1]:
            continue
        execs.append(
            {
                "symbol": r[1].strip(),
                "trade_date": r[3].strip(),
                "exchange": r[4].strip(),
                "side": r[7].strip().lower(),
                "qty": float(r[9]),
                "price": float(r[10]),
                "trade_id": str(r[11]).strip(),
                "order_id": str(r[12]).strip(),
                "exec_time": r[13].strip(),
                "expiry": r[14].strip() if len(r) > 14 and r[14] else "",
            }
        )
    return execs


def reconstruct_round_trips(execs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Reconstruct flat-to-flat round-trip trades chronologically per symbol."""
    by_sym: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in execs:
        by_sym[e["symbol"]].append(e)

    trades: list[dict[str, Any]] = []
    for sym, sym_execs in by_sym.items():
        sym_execs.sort(key=lambda x: (x["exec_time"], x["order_id"], x["trade_id"]))
        pos = 0.0
        cur_legs: list[dict[str, Any]] = []
        for e in sym_execs:
            cur_legs.append(e)
            pos += e["qty"] if e["side"] == "buy" else -e["qty"]
            if abs(pos) < 1e-6:
                pos = 0.0
                buys = [x for x in cur_legs if x["side"] == "buy"]
                sells = [x for x in cur_legs if x["side"] == "sell"]
                buy_qty = sum(x["qty"] for x in buys)
                sell_qty = sum(x["qty"] for x in sells)
                buy_val = sum(x["qty"] * x["price"] for x in buys)
                sell_val = sum(x["qty"] * x["price"] for x in sells)
                entry_dt = dt.datetime.fromisoformat(cur_legs[0]["exec_time"])
                exit_dt = dt.datetime.fromisoformat(cur_legs[-1]["exec_time"])
                underlying, strike, opt_type = parse_symbol(sym)
                expiry_str = cur_legs[0]["expiry"]
                exp_date = dt.date.fromisoformat(expiry_str)
                dte = (exp_date - entry_dt.date()).days
                num_orders = len(set(x["order_id"] for x in cur_legs))
                trades.append(
                    {
                        "symbol": sym,
                        "exchange": cur_legs[0]["exchange"],
                        "date": entry_dt.strftime("%Y-%m-%d"),
                        "weekday": entry_dt.strftime("%a"),
                        "entry_time": entry_dt.strftime("%H:%M:%S"),
                        "exit_time": exit_dt.strftime("%H:%M:%S"),
                        "entry_dt": entry_dt,
                        "exit_dt": exit_dt,
                        "holding_mins": round((exit_dt - entry_dt).total_seconds() / 60.0, 2),
                        "underlying": underlying,
                        "option_type": opt_type,
                        "strike": strike,
                        "expiry": expiry_str,
                        "dte": dte,
                        "qty": int(round(buy_qty)),
                        "entry_price": round(buy_val / buy_qty, 4),
                        "exit_price": round(sell_val / sell_qty, 4),
                        "buy_val": buy_val,
                        "sell_val": sell_val,
                        "turnover": buy_val + sell_val,
                        "num_orders": num_orders,
                        "gross_pnl": round(sell_val - buy_val, 4),
                    }
                )
                cur_legs = []
        if cur_legs:
            raise ValueError(f"Unclosed position remaining for symbol {sym}")

    trades.sort(key=lambda t: (t["entry_dt"], t["exit_dt"], t["symbol"]))
    for i, t in enumerate(trades, start=1):
        t["trade_id"] = i
    return trades


def allocate_charges(trades: list[dict[str, Any]], pnl_data: dict[str, Any]) -> dict[str, Any]:
    """
    Allocate exact P&L-statement charges to trades inside [date_from, date_to],
    and apply the verified statutory schedule to trades outside that window.
    """
    d_from = pnl_data["date_from"]
    d_to = pnl_data["date_to"]
    cb = pnl_data["charges_breakdown"]

    in_window = [t for t in trades if d_from <= t["date"] <= d_to]
    out_window = [t for t in trades if not (d_from <= t["date"] <= d_to)]

    # Exact P&L statement totals for the in-window subset
    tot_brok = cb.get("Brokerage - Z", 0.0)
    tot_exch = cb.get("Exchange Transaction Charges - Z", 0.0)
    tot_gst = cb.get("Integrated GST - Z", 0.0) + cb.get("Central GST - Z", 0.0) + cb.get("State GST - Z", 0.0)
    tot_stt = cb.get("Securities Transaction Tax - Z", 0.0)
    tot_sebi = cb.get("SEBI Turnover Fees - Z", 0.0)
    tot_stamp = cb.get("Stamp Duty - Z", 0.0)
    tot_ipft = cb.get("IPFT", 0.0)

    sum_orders_in = sum(t["num_orders"] for t in in_window)
    sum_turn_in = sum(t["turnover"] for t in in_window)
    sum_sell_in = sum(t["sell_val"] for t in in_window)
    sum_buy_in = sum(t["buy_val"] for t in in_window)

    # Verify brokerage = 20 per order
    assert abs(tot_brok - 20.0 * sum_orders_in) < 1e-4, f"Brokerage mismatch: {tot_brok} vs {20.0 * sum_orders_in}"

    # Pre-compute GST base per trade in window
    for t in in_window:
        brok = 20.0 * t["num_orders"]
        exch = tot_exch * (t["turnover"] / sum_turn_in)
        sebi = tot_sebi * (t["turnover"] / sum_turn_in)
        gst = tot_gst * ((brok + exch + sebi) / (tot_brok + tot_exch + tot_sebi))
        stt = tot_stt * (t["sell_val"] / sum_sell_in)
        stamp = tot_stamp * (t["buy_val"] / sum_buy_in)
        ipft = tot_ipft * (t["turnover"] / sum_turn_in)
        total_chg = brok + exch + sebi + gst + stt + stamp + ipft
        t["charges"] = round(total_chg, 2)
        t["net_pnl"] = round(t["gross_pnl"] - t["charges"], 2)
        t["charges_source"] = "pnl_reconciled"

    # Effective rates from the verified P&L window for out-of-window trades
    exch_rate = tot_exch / sum_turn_in
    sebi_rate = tot_sebi / sum_turn_in
    stt_rate = tot_stt / sum_sell_in
    stamp_rate = tot_stamp / sum_buy_in
    for t in out_window:
        brok = 20.0 * t["num_orders"]
        exch = exch_rate * t["turnover"]
        sebi = sebi_rate * t["turnover"]
        gst = 0.18 * (brok + exch + sebi)
        stt = stt_rate * t["sell_val"]
        stamp = stamp_rate * t["buy_val"]
        total_chg = brok + exch + sebi + gst + stt + stamp
        t["charges"] = round(total_chg, 2)
        t["net_pnl"] = round(t["gross_pnl"] - t["charges"], 2)
        t["charges_source"] = "estimated_statutory"

    return {
        "in_window_n": len(in_window),
        "out_window_n": len(out_window),
        "in_window_gross": sum(t["gross_pnl"] for t in in_window),
        "in_window_charges_alloc": sum(t["charges"] for t in in_window),
        "in_window_charges_pnl": pnl_data["summary"].get("Charges", 0.0),
        "in_window_pnl_realized": pnl_data["summary"].get("Realized P&L", 0.0),
    }


def enrich_behavioral_features(trades: list[dict[str, Any]]) -> None:
    """Add strike-day, same-day sequential, and index-side features."""
    strike_day_history: dict[tuple[str, str, int, str], list[dict[str, Any]]] = defaultdict(list)
    day_history: dict[str, list[dict[str, Any]]] = defaultdict(list)
    first_side_index_day: dict[tuple[str, str], str] = {}
    day_cum_net: dict[str, float] = defaultdict(float)
    day_stopped_2k: dict[str, bool] = defaultdict(bool)

    for t in trades:
        d = t["date"]
        key = (d, t["underlying"], t["strike"], t["option_type"])
        hist = strike_day_history[key]
        t["strike_day_entry_num"] = len(hist) + 1
        t["after_same_strike_loss"] = any(prev["net_pnl"] < 0 for prev in hist)
        t["after_prev_same_strike_loss"] = bool(hist and hist[-1]["net_pnl"] < 0)
        hist.append(t)

        d_hist = day_history[d]
        t["day_trade_num"] = len(d_hist) + 1
        if not d_hist:
            t["prev_same_day_status"] = "First trade of day"
        elif d_hist[-1]["net_pnl"] < 0:
            t["prev_same_day_status"] = "After same-day loss"
        else:
            t["prev_same_day_status"] = "After same-day win"
        t["after_any_same_day_loss"] = any(prev["net_pnl"] < 0 for prev in d_hist)
        d_hist.append(t)

        idx_key = (d, t["underlying"])
        if idx_key not in first_side_index_day:
            first_side_index_day[idx_key] = t["option_type"]
        t["matches_first_side_index_day"] = t["option_type"] == first_side_index_day[idx_key]

        t["allowed_under_2k_daily_stop"] = not day_stopped_2k[d]
        if not day_stopped_2k[d]:
            day_cum_net[d] += t["net_pnl"]
            if day_cum_net[d] <= -2000.0:
                day_stopped_2k[d] = True


def compute_stats(trades: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute full performance metrics and Proven gate for a list of trades."""
    n = len(trades)
    if n == 0:
        return {
            "n": 0, "gross_pnl": 0.0, "charges": 0.0, "avg_charges": 0.0,
            "net_pnl": 0.0, "win_rate": 0.0, "avg_win": 0.0, "avg_loss": 0.0,
            "win_loss_ratio": 0.0, "profit_factor": 0.0, "expectancy": 0.0,
            "max_dd": 0.0, "z_score": 0.0, "h1_net": 0.0, "h2_net": 0.0,
            "same_sign": False, "gate": "proven nahi",
        }

    nets = [t["net_pnl"] for t in trades]
    gross = sum(t["gross_pnl"] for t in trades)
    chg = sum(t["charges"] for t in trades)
    net = sum(nets)
    wins = [x for x in nets if x > 0]
    losses = [x for x in nets if x < 0]

    win_rate = 100.0 * len(wins) / n
    avg_win = sum(wins) / len(wins) if wins else 0.0
    avg_loss = sum(losses) / len(losses) if losses else 0.0
    wl_ratio = (avg_win / abs(avg_loss)) if avg_loss < 0 else (float("inf") if wins else 0.0)
    pf = (sum(wins) / abs(sum(losses))) if losses else (float("inf") if wins else 0.0)
    mean = net / n
    std = math.sqrt(sum((x - mean) ** 2 for x in nets) / (n - 1)) if n > 1 else 0.0
    z = (mean / (std / math.sqrt(n))) if (std > 0 and n > 1) else 0.0

    # Max drawdown in Rs on cumulative net P&L
    cum = 0.0
    peak = 0.0
    max_dd = 0.0
    for x in nets:
        cum += x
        if cum > peak:
            peak = cum
        dd = peak - cum
        if dd > max_dd:
            max_dd = dd

    # Chronological half split
    mid = n // 2
    h1_net = sum(nets[:mid])
    h2_net = sum(nets[mid:])
    same_sign = (h1_net > 0 and h2_net > 0) or (h1_net < 0 and h2_net < 0)
    is_proven = (n >= 40) and (abs(z) >= 2.0) and same_sign

    return {
        "n": n,
        "gross_pnl": round(gross, 2),
        "charges": round(chg, 2),
        "avg_charges": round(chg / n, 2),
        "net_pnl": round(net, 2),
        "win_rate": round(win_rate, 1),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
        "win_loss_ratio": round(wl_ratio, 2) if wl_ratio != float("inf") else float("inf"),
        "profit_factor": round(pf, 2) if pf != float("inf") else float("inf"),
        "expectancy": round(mean, 2),
        "max_dd": round(max_dd, 2),
        "z_score": round(z, 2),
        "h1_net": round(h1_net, 2),
        "h2_net": round(h2_net, 2),
        "same_sign": same_sign,
        "gate": "PROVEN" if is_proven else "proven nahi",
    }


def write_clean_csv(trades: list[dict[str, Any]], out_path: Path) -> None:
    """Write anonymized round-trip trades to CSV."""
    cols = [
        "trade_id", "date", "weekday", "entry_time", "exit_time", "holding_mins",
        "underlying", "exchange", "option_type", "strike", "expiry", "dte",
        "qty", "entry_price", "exit_price", "gross_pnl", "charges", "net_pnl",
        "charges_source", "strike_day_entry_num", "after_same_strike_loss",
    ]
    with open(out_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for t in trades:
            w.writerow({c: t[c] for c in cols})


def bucket_time(t: dict[str, Any]) -> str:
    hm = t["entry_time"][:5]
    if hm < "10:15":
        return "09:15-10:14"
    if hm < "11:30":
        return "10:15-11:29"
    if hm < "13:30":
        return "11:30-13:29"
    return "13:30-15:30"


def bucket_holding(t: dict[str, Any]) -> str:
    m = t["holding_mins"]
    if m < 5:
        return "<5m"
    if m < 15:
        return "5-15m"
    if m < 30:
        return "15-30m"
    if m < 60:
        return "30-60m"
    return "60m+"


def bucket_dte(t: dict[str, Any]) -> str:
    d = t["dte"]
    if d == 0:
        return "0 DTE (Expiry)"
    if 1 <= d <= 3:
        return "1-3 DTE"
    if 4 <= d <= 7:
        return "4-7 DTE"
    return ">7 DTE"


def print_group_table(title: str, trades: list[dict[str, Any]], key_fn: Callable[[dict[str, Any]], str], order: list[str] | None = None) -> None:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for t in trades:
        groups[key_fn(t)].append(t)
    keys = [k for k in order if k in groups] if order else sorted(groups.keys())
    for k in groups:
        if k not in keys:
            keys.append(k)

    print(f"\n=== {title} ===")
    print(f"{'Bucket':<20} {'n':>4} {'Gross':>10} {'Chg':>9} {'AvgChg':>7} {'Net':>10} {'Win%':>6} {'PF':>5} {'Exp':>8} {'z':>6} {'H1/H2':>11} {'Gate':<11}")
    for k in keys:
        s = compute_stats(groups[k])
        h_str = f"{'+' if s['h1_net']>0 else '-'}/{'+' if s['h2_net']>0 else '-'}"
        print(f"{k:<20} {s['n']:>4} {s['gross_pnl']:>10.2f} {s['charges']:>9.2f} {s['avg_charges']:>7.2f} {s['net_pnl']:>10.2f} {s['win_rate']:>5.1f}% {s['profit_factor']:>5.2f} {s['expectancy']:>8.2f} {s['z_score']:>6.2f} {h_str:>11} {s['gate']:<11}")


def print_exit_analysis(trades: list[dict[str, Any]]) -> None:
    """Compute and print exit analysis: hold times, loss concentration, % of premium, clustering, trade # of day."""
    print("\n=== EXIT ANALYSIS ===")
    winners = [t for t in trades if t["net_pnl"] > 0]
    losers = [t for t in trades if t["net_pnl"] < 0]

    for lbl, grp in [("Winners (net > 0)", winners), ("Losers (net < 0)", losers)]:
        hm = [t["holding_mins"] for t in grp]
        print(
            f"Holding time {lbl}: n={len(hm)}, mean={statistics.mean(hm):.2f}m, "
            f"median={statistics.median(hm):.2f}m, min={min(hm):.2f}m, max={max(hm):.2f}m"
        )

    # Loss concentration (net losses & gross losses)
    sorted_net_losses = sorted([t["net_pnl"] for t in losers])  # most negative first
    total_net_loss = sum(sorted_net_losses)
    top5_net = sum(sorted_net_losses[:5])
    top10_net = sum(sorted_net_losses[:10])
    print(f"Total net loss (across {len(losers)} losing trades): {total_net_loss:.2f}")
    print(f"  Top 5 largest net losses: {top5_net:.2f} ({100.0 * top5_net / total_net_loss:.1f}% of total net loss)")
    print(f"  Top 10 largest net losses: {top10_net:.2f} ({100.0 * top10_net / total_net_loss:.1f}% of total net loss)")

    gross_losers = [t for t in trades if t["gross_pnl"] < 0]
    sorted_gross_losses = sorted([t["gross_pnl"] for t in gross_losers])
    total_gross_loss = sum(sorted_gross_losses)
    top5_gross = sum(sorted_gross_losses[:5])
    top10_gross = sum(sorted_gross_losses[:10])
    print(f"Total gross loss (across {len(gross_losers)} gross-losing trades): {total_gross_loss:.2f}")
    print(f"  Top 5 largest gross losses: {top5_gross:.2f} ({100.0 * top5_gross / total_gross_loss:.1f}% of total gross loss)")
    print(f"  Top 10 largest gross losses: {top10_gross:.2f} ({100.0 * top10_gross / total_gross_loss:.1f}% of total gross loss)")

    # Loss as % of premium paid (buy_val) across net-losing trades
    net_loss_pcts = [100.0 * abs(t["net_pnl"]) / t["buy_val"] for t in losers]
    gross_loss_pcts = [100.0 * abs(t["gross_pnl"]) / t["buy_val"] for t in losers]
    print(
        f"Net loss as % of premium paid (n={len(losers)}): "
        f"mean={statistics.mean(net_loss_pcts):.2f}%, median={statistics.median(net_loss_pcts):.2f}%, max={max(net_loss_pcts):.2f}%"
    )
    print(
        f"Gross loss as % of premium paid (n={len(losers)}): "
        f"mean={statistics.mean(gross_loss_pcts):.2f}%, median={statistics.median(gross_loss_pcts):.2f}%, max={max(gross_loss_pcts):.2f}%"
    )

    print_group_table(
        "SAME-DAY LOSS CLUSTERING (IMMEDIATE PRIOR TRADE SAME DAY)",
        trades,
        lambda t: t["prev_same_day_status"],
        ["First trade of day", "After same-day win", "After same-day loss"],
    )
    print_group_table(
        "SAME-DAY LOSS CLUSTERING (ANY PRIOR LOSS SAME DAY)",
        trades,
        lambda t: "After any prior loss" if t["after_any_same_day_loss"] else "No prior same-day loss",
        ["No prior same-day loss", "After any prior loss"],
    )
    print_group_table(
        "BY TRADE NUMBER OF THE DAY",
        trades,
        lambda t: f"Trade {t['day_trade_num']}" if t["day_trade_num"] <= 3 else "Trade 4+",
        ["Trade 1", "Trade 2", "Trade 3", "Trade 4+"],
    )


def print_sensex_trades(trades: list[dict[str, Any]]) -> None:
    """List all Sensex trades with date, entry time, hold time, net % gain on premium paid, and net P&L."""
    sensex = [t for t in trades if t["underlying"] == "SENSEX"]
    print(f"\n=== SENSEX TRADES (n={len(sensex)}) ===")
    print(f"{'#':>2} {'Date':<10} {'Entry':<8} {'Hold(m)':>7} {'Net%Gain':>9} {'NetPnL':>10}")
    for i, t in enumerate(sensex, start=1):
        pct = 100.0 * t["net_pnl"] / t["buy_val"]
        print(f"{i:>2} {t['date']:<10} {t['entry_time']:<8} {t['holding_mins']:>7.2f} {pct:>8.2f}% {t['net_pnl']:>10.2f}")


def main() -> None:
    pnl_files = sorted(INPUT_DIR.glob("pnl-*.xlsx"))
    tb_files = sorted(INPUT_DIR.glob("tradebook-*.xlsx"))
    if not pnl_files or not tb_files:
        raise FileNotFoundError("Missing pnl-*.xlsx or tradebook-*.xlsx in team/journal/input/")

    pnl_data = parse_pnl_statement(pnl_files[0])
    execs = parse_tradebook(tb_files[0])
    trades = reconstruct_round_trips(execs)
    recon = allocate_charges(trades, pnl_data)
    enrich_behavioral_features(trades)
    write_clean_csv(trades, CLEAN_CSV_PATH)

    print("=== RECONCILIATION ===")
    print(f"P&L Statement Window: {pnl_data['date_from']} to {pnl_data['date_to']}")
    print(f"In-window trades: {recon['in_window_n']}, Gross={recon['in_window_gross']:.2f}, P&L Realized={recon['in_window_pnl_realized']:.2f}")
    print(f"In-window charges: Allocated={recon['in_window_charges_alloc']:.2f}, P&L Statement={recon['in_window_charges_pnl']:.4f}")
    print(f"Out-of-window trades (July 2026): {recon['out_window_n']}")

    for label, subset in [("ALL TRADES (Jul-Dec 2026)", trades), ("PNL-RECONCILED (Aug-Dec 2026)", [t for t in trades if t["charges_source"] == "pnl_reconciled"])]:
        s = compute_stats(subset)
        print(f"\n=== OVERALL: {label} ===")
        for k, v in s.items():
            print(f"  {k}: {v}")

    print_group_table("BY YEAR", trades, lambda t: t["date"][:4])
    print_group_table("BY MONTH", trades, lambda t: t["date"][:7])
    print_group_table("BY WEEKDAY", trades, lambda t: t["weekday"], ["Mon", "Tue", "Wed", "Thu", "Fri"])
    print_group_table("BY ENTRY TIME (IST) [11:30 cut is exploratory, chosen after seeing data, not rule]", trades, bucket_time, ["09:15-10:14", "10:15-11:29", "11:30-13:29", "13:30-15:30"])
    print_group_table("BY OPTION TYPE [likely market-direction effect]", trades, lambda t: t["option_type"], ["CE", "PE"])
    print_group_table("BY HOLDING TIME [30m cut is exploratory, chosen after seeing data, not rule]", trades, bucket_holding, ["<5m", "5-15m", "15-30m", "30-60m", "60m+"])
    print_group_table("BY ENTRIES PER STRIKE/DAY", trades, lambda t: "1st entry" if t["strike_day_entry_num"] == 1 else "2+ entries", ["1st entry", "2+ entries"])
    print_group_table("AFTER LOSS IN SAME STRIKE (SAME DAY)", trades, lambda t: "After loss" if t["after_same_strike_loss"] else "No prior loss", ["No prior loss", "After loss"])
    print_group_table("BY DTE [exploratory, chosen after seeing data, not rule]", trades, bucket_dte, ["0 DTE (Expiry)", "1-3 DTE", "4-7 DTE", ">7 DTE"])
    print_group_table("BY UNDERLYING", trades, lambda t: t["underlying"], ["NIFTY", "SENSEX"])
    print_group_table("BY UNDERLYING x YEAR", trades, lambda t: f"{t['underlying']} {t['date'][:4]}")

    print_exit_analysis(trades)
    print_sensex_trades(trades)

    # Pre-specified rules only (thresholds fixed BEFORE looking), each reported ALONE
    prespec_rules: list[tuple[str, Callable[[dict[str, Any]], bool]]] = [
        ("Max 3 trades/day", lambda t: t["day_trade_num"] <= 3),
        ("Stop for day after net loss <= -2000", lambda t: t["allowed_under_2k_daily_stop"]),
        ("One side (CE/PE) per index per day", lambda t: t["matches_first_side_index_day"]),
        ("Sensex only", lambda t: t["underlying"] == "SENSEX"),
    ]

    print("\n=== PRE-SPECIFIED RULES (EACH ALONE, NO COMBINED) ===")
    print(f"{'Rule':<40} {'n':>4} {'Net':>10} {'Win%':>6} {'MaxDD':>10} {'PF':>5} {'z':>6} {'H1/H2':>7} {'Gate':<11}")
    base_s = compute_stats(trades)
    bh = f"{'+' if base_s['h1_net']>0 else '-'}/{'+' if base_s['h2_net']>0 else '-'}"
    print(f"{'Baseline (All Trades)':<40} {base_s['n']:>4} {base_s['net_pnl']:>10.2f} {base_s['win_rate']:>5.1f}% {base_s['max_dd']:>10.2f} {base_s['profit_factor']:>5.2f} {base_s['z_score']:>6.2f} {bh:>7} {base_s['gate']:<11}")
    for rname, pred in prespec_rules:
        rs = compute_stats([t for t in trades if pred(t)])
        rh = f"{'+' if rs['h1_net']>0 else '-'}/{'+' if rs['h2_net']>0 else '-'}"
        print(f"{rname:<40} {rs['n']:>4} {rs['net_pnl']:>10.2f} {rs['win_rate']:>5.1f}% {rs['max_dd']:>10.2f} {rs['profit_factor']:>5.2f} {rs['z_score']:>6.2f} {rh:>7} {rs['gate']:<11}")


if __name__ == "__main__":
    main()
