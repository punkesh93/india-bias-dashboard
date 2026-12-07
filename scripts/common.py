import json
import os
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
IST = timezone(timedelta(hours=5, minutes=30))


def now_ist():
    return datetime.now(IST).strftime("%Y-%m-%d %H:%M IST")


def load(name, default=None):
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(name, obj):
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"))


def range_index(values, lookback):
    """Williams-style COT index: where each value sits in its trailing range (0-100)."""
    out = []
    for i in range(len(values)):
        if i + 1 < lookback:
            out.append(None)
            continue
        window = values[i + 1 - lookback: i + 1]
        lo, hi = min(window), max(window)
        out.append(50.0 if hi == lo else round((values[i] - lo) / (hi - lo) * 100, 1))
    return out


def check_latest_hl(ticker, d_str, daily_h, daily_l, bars_15m=None):
    """Compare latest completed session's daily High/Low vs 15m max/min; return diff dict if >0.1% else None. Never alters values."""
    h15_list, l15_list = [], []
    if bars_15m:
        for b in bars_15m:
            if datetime.fromtimestamp(b["t"], timezone.utc).strftime("%Y-%m-%d") == d_str:
                h15_list.append(float(b["h"]))
                l15_list.append(float(b["l"]))
    if not h15_list and ticker:
        try:
            import yfinance as yf
            m15 = yf.Ticker(ticker).history(period="5d", interval="15m")
            if not m15.empty:
                day15 = m15[m15.index.strftime("%Y-%m-%d") == d_str]
                if not day15.empty:
                    h15_list = [float(x) for x in day15["High"].dropna()]
                    l15_list = [float(x) for x in day15["Low"].dropna()]
        except Exception as e:
            print(f"data check: 15m fetch failed ({ticker} {d_str}): {e}")
            return None
    if not h15_list or not l15_list:
        return None
    h15, l15 = max(h15_list), min(l15_list)
    dh, dl = float(daily_h), float(daily_l)
    diff_h = h15 > 0 and abs(dh - h15) / h15 > 0.001
    diff_l = l15 > 0 and abs(dl - l15) / l15 > 0.001
    if diff_h or diff_l:
        print(f"data check: high/low mismatch ({ticker or d_str} {d_str}: daily {dl:.2f}-{dh:.2f} vs 15m {l15:.2f}-{h15:.2f})")
        return {"daily_h": round(dh, 2), "m15_h": round(h15, 2), "daily_l": round(dl, 2), "m15_l": round(l15, 2)}
    return None


def hl_check_line(hc, inr_fn):
    """Format the 1-line data-check warning when hl_check is present."""
    if not hc:
        return None
    dh, mh, dl, ml = hc["daily_h"], hc["m15_h"], hc["daily_l"], hc["m15_l"]
    diff_h = mh > 0 and abs(dh - mh) / mh > 0.001
    diff_l = ml > 0 and abs(dl - ml) / ml > 0.001
    if diff_h and diff_l:
        x_s, y_s = f"{inr_fn(dl)}–{inr_fn(dh)}", f"{inr_fn(ml)}–{inr_fn(mh)}"
    elif diff_h:
        x_s, y_s = inr_fn(dh), inr_fn(mh)
    else:
        x_s, y_s = inr_fn(dl), inr_fn(ml)
    return f"⚠️ Data check: pichhle session ka high/low official daily aur 15-min data mein alag hai (daily {x_s} vs 15-min {y_s}). Wajah aksar 15:15 ke baad ke ya closing auction ke prints hote hain."
