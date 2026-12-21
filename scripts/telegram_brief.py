import os as _os, sys as _sys
if _os.environ.get('LEGACY_SEND') != '1': print('retired: Third Lens bot sends this now'); _sys.exit(0)
"""Evening brief (after 15:45 IST): Sensex official close, range, measured stats, Nifty/Bank Nifty."""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

import yfinance as yf

from common import load, save

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
SITE = os.environ.get("SITE_URL", "https://punkesh93.github.io/india-bias-dashboard/")
IST = timezone(timedelta(hours=5, minutes=30))
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
    "Content-Type": "application/json",
}
TV_SYMBOLS = {
    "SENSEX": "BSE:SENSEX",
    "NIFTY": "NSE:NIFTY",
    "BANKNIFTY": "NSE:BANKNIFTY",
}
YF_TICKERS = {
    "SENSEX": "^BSESN",
    "NIFTY": "^NSEI",
    "BANKNIFTY": "^NSEBANK",
}


def inr(x, d=0):
    if x is None:
        return "-"
    s = f"{abs(x):.{d}f}"
    i, _, f = s.partition(".")
    if len(i) > 3:
        i = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", i[:-3]) + "," + i[-3:]
    return ("-" if x < 0 else "") + i + ("." + f if f else "")


def _send_raw(text):
    if os.environ.get("DRY_RUN"):
        print(text)
        return False
    if not TOKEN or not CHAT:
        print("Telegram secrets not set - skipping.")
        return False
    data = urllib.parse.urlencode({
        "chat_id": CHAT,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": "true",
    }).encode()
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{TOKEN}/sendMessage", data=data, timeout=30) as r:
            res = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="ignore")
        res = json.loads(body) if body.startswith("{") else {"ok": False, "description": body}
    print("Telegram:", "sent" if res.get("ok") else res)
    return bool(res.get("ok"))


def _d(s):
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").strftime("%d %b")
    except Exception:
        return str(s or "")


def _fetch_tv():
    body = json.dumps({
        "symbols": {"tickers": list(TV_SYMBOLS.values()), "query": {"types": []}},
        "columns": ["close", "high", "low", "open", "change", "change_abs"],
    }).encode()
    req = urllib.request.Request("https://scanner.tradingview.com/global/scan", data=body, headers=UA)
    with urllib.request.urlopen(req, timeout=15) as r:
        d = json.loads(r.read().decode())
    return {x["s"]: x["d"] for x in d.get("data", []) if x.get("d")}


def _fetch_yf(ticker):
    h = yf.Ticker(ticker).history(period="7d", interval="1d", auto_adjust=False)
    h = h.dropna(subset=["Open", "High", "Low", "Close"])
    h = h[h["High"] > h["Low"]]
    if len(h) < 2:
        return None
    cur, prev = h.iloc[-1], h.iloc[-2]
    return {
        "date": h.index[-1].strftime("%Y-%m-%d"),
        "c": float(cur["Close"]),
        "h": float(cur["High"]),
        "l": float(cur["Low"]),
        "prev_c": float(prev["Close"]),
        "prev_h": float(prev["High"]),
        "prev_l": float(prev["Low"]),
    }


def _from_prices(prices, key):
    rows = ((prices.get("series") or {}).get(key) or {}).get("rows", [])
    if len(rows) < 2:
        return None
    cur, prev = rows[-1], rows[-2]
    return {
        "date": cur.get("t"),
        "c": float(cur["c"]),
        "h": float(cur["h"]),
        "l": float(cur["l"]),
        "prev_c": float(prev["c"]),
        "prev_h": float(prev["h"]),
        "prev_l": float(prev["l"]),
    }


def _confirmed_quote(key, prices, tv_data):
    """Fetch fresh close and confirm against a second source (TradingView exchange feed)."""
    yf_q = None
    try:
        yf_q = _fetch_yf(YF_TICKERS[key])
    except Exception as e:
        print(f"YF fetch failed for {key}: {e}")
    if yf_q is None:
        yf_q = _from_prices(prices, key)

    tv_sym = TV_SYMBOLS[key]
    tv_row = tv_data.get(tv_sym)
    if tv_row and tv_row[0] is not None:
        tv_c = float(tv_row[0])
        tv_h = float(tv_row[1]) if tv_row[1] is not None else None
        tv_l = float(tv_row[2]) if tv_row[2] is not None else None
        tv_pct = float(tv_row[4]) if tv_row[4] is not None else None
        tv_abs = float(tv_row[5]) if tv_row[5] is not None else None

        if yf_q and yf_q["c"] > 0:
            diff_pct = abs(tv_c - yf_q["c"]) / tv_c
            if diff_pct > 0.0015:
                print(f"{key} close mismatch: YF {yf_q['c']:.2f} vs TV {tv_c:.2f} -> using TV official close")
            else:
                print(f"{key} close confirmed: YF {yf_q['c']:.2f} / TV {tv_c:.2f}")
            return {
                "date": yf_q["date"],
                "c": tv_c,
                "h": tv_h if tv_h is not None else yf_q["h"],
                "l": tv_l if tv_l is not None else yf_q["l"],
                "chg_abs": tv_abs if tv_abs is not None else (tv_c - yf_q["prev_c"]),
                "chg_pct": tv_pct if tv_pct is not None else ((tv_c / yf_q["prev_c"] - 1) * 100),
                "prev_h": yf_q["prev_h"],
                "prev_l": yf_q["prev_l"],
            }
        return {
            "date": datetime.now(IST).strftime("%Y-%m-%d"),
            "c": tv_c,
            "h": tv_h,
            "l": tv_l,
            "chg_abs": tv_abs,
            "chg_pct": tv_pct,
            "prev_h": None,
            "prev_l": None,
        }

    if yf_q:
        print(f"{key} using single source (YF/prices.json): {yf_q['c']:.2f}")
        return {
            "date": yf_q["date"],
            "c": yf_q["c"],
            "h": yf_q["h"],
            "l": yf_q["l"],
            "chg_abs": yf_q["c"] - yf_q["prev_c"],
            "chg_pct": (yf_q["c"] / yf_q["prev_c"] - 1) * 100,
            "prev_h": yf_q["prev_h"],
            "prev_l": yf_q["prev_l"],
        }
    return None


def main():
    prices = load("prices.json", {}) or {}
    T = load("traps.json", {}) or {}
    K = (T.get("instruments") or {}).get("SENSEX") or {}
    Dj = load("direction.json", {}) or {}
    state = load("alert_state.json", {}) or {}

    hm_now = datetime.now(IST).strftime("%H:%M")
    if not os.environ.get("FORCE") and "09:00" <= hm_now < "15:45":
        print(f"Market hours ({hm_now} IST) - evening brief waits until after 15:45.")
        return

    tv_data = {}
    try:
        tv_data = _fetch_tv()
    except Exception as e:
        print("TradingView fetch failed:", e)

    sx = _confirmed_quote("SENSEX", prices, tv_data)
    if not sx:
        print("No Sensex data available - skipping.")
        return

    dkey = sx.get("date") or (K.get("daily") or {}).get("date") or datetime.now(IST).strftime("%Y-%m-%d")
    if not os.environ.get("FORCE") and state.get("evening") == dkey:
        print(f"Evening brief for {dkey} already sent - nothing sent.")
        return

    chg_pts = round(sx["chg_abs"]) if sx.get("chg_abs") is not None else 0
    chg_sign = "+" if chg_pts >= 0 else "-"
    chg_pct_s = f"{sx['chg_pct']:+.2f}%" if sx.get("chg_pct") is not None else ""
    title = f"🌙 <b>Sensex · {_d(dkey)} · {inr(sx['c'])} ({chg_sign}{inr(abs(chg_pts))} pts, {chg_pct_s})</b>"

    ph = sx.get("prev_h") or (K.get("daily") or {}).get("pdh")
    pl = sx.get("prev_l") or (K.get("daily") or {}).get("pdl")
    range_line = f"Range: {inr(sx['l'])} - {inr(sx['h'])}."
    if ph is not None and pl is not None:
        if sx["c"] > ph:
            pos = "above"
        elif sx["c"] < pl:
            pos = "below"
        else:
            pos = "inside"
        range_line += f" Closed {pos} the previous day's range."

    measured = []
    try:
        from daytype import flags
        for ln in flags("evening"):
            if len(measured) < 2:
                measured.append(ln)
    except Exception as e:
        print("day-type skipped:", e)

    nx = Dj.get("next") or {}
    next_range_line = None
    if nx.get("high70") and nx.get("low70"):
        next_range_line = f"Next session expected range: {inr(nx['low70'])} - {inr(nx['high70'])}."
        if len(measured) < 2:
            rs = load("range_stats.json", {}) or {}
            ns = rs.get("next_session") or {}
            nc = ns.get("close_in_range_pct", 65)
            nf = ns.get("full_hl_in_range_pct", 40)
            measured.append(
                f"Measured: price closes inside this range in {nc} of 100 days; usual {nf} stay inside all day. "
                f"Most sessions close inside, though intraday swings often step outside."
            )

    nf_q = _confirmed_quote("NIFTY", prices, tv_data)
    bn_q = _confirmed_quote("BANKNIFTY", prices, tv_data)
    idx_parts = []
    if nf_q and nf_q.get("chg_pct") is not None:
        idx_parts.append(f"Nifty 50: {inr(nf_q['c'])} ({nf_q['chg_pct']:+.2f}%)")
    if bn_q and bn_q.get("chg_pct") is not None:
        idx_parts.append(f"Bank Nifty: {inr(bn_q['c'])} ({bn_q['chg_pct']:+.2f}%)")

    lines = [title, "", range_line]
    if next_range_line:
        lines.append(next_range_line)
    if measured:
        lines.append("")
        lines.extend(measured[:2])
    if idx_parts:
        lines.append("")
        lines.append(" | ".join(idx_parts) + ".")
    lines.append("Next message: pre-open, about 08:55 IST.")
    lines.extend(["", f'<a href="{SITE}">Full map</a> · <i>education only, not advice</i>'])

    message = "\n".join(lines)
    if send(message):
        state["evening"] = dkey
        save("alert_state.json", state)


def send(text, *args, **kwargs):
    return _send_raw(text, *args, **kwargs)


if __name__ == "__main__":
    main()
