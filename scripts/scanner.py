"""India scanner: Nifty large caps with today's first-hour trap/held breakout and this week's first-day sweep.
Stock-level statistics are validated weekly (2y hourly for daily traps, 10y daily for weekly traps)."""
import math
from datetime import datetime, timedelta, timezone

import yfinance as yf

from common import load, now_ist, save
from traps import weekly_trap

IST = timezone(timedelta(hours=5, minutes=30))
STOCKS = ["RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS", "BHARTIARTL", "ITC", "LT", "SBIN", "KOTAKBANK",
          "AXISBANK", "HINDUNILVR", "BAJFINANCE", "MARUTI", "SUNPHARMA", "M&M", "TITAN", "ASIANPAINT", "ULTRACEMCO",
          "NTPC", "POWERGRID", "TATASTEEL", "JSWSTEEL", "HCLTECH", "WIPRO", "TECHM", "NESTLEIND", "ONGC", "COALINDIA",
          "ADANIENT", "ADANIPORTS", "BAJAJFINSV", "GRASIM", "HINDALCO", "DRREDDY", "CIPLA", "EICHERMOT", "HEROMOTOCO",
          "BRITANNIA", "INDUSINDBK", "APOLLOHOSP", "DIVISLAB", "BPCL", "SBILIFE", "HDFCLIFE", "TATACONSUM",
          "BAJAJ-AUTO", "SHRIRAMFIN", "TRENT"]


def pc(k, n):
    return f"{100 * k / n:.0f}%" if n else "-"


def twoprop(k1, n1, k2, n2):
    if min(n1, n2) < 10:
        return 0.0
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return 0.0 if se == 0 else (k1 / n1 - k2 / n2) / se


def batch(tickers, period, interval):
    df = yf.download(tickers, period=period, interval=interval, group_by="ticker", auto_adjust=False, threads=True, progress=False)
    out = {}
    for t in tickers:
        try:
            g = df[t][["Open", "High", "Low", "Close"]].dropna()
        except Exception:
            continue
        if g.empty:
            continue
        idx = g.index
        if interval.endswith("m") or interval.endswith("h"):
            g.index = idx.tz_convert("Asia/Kolkata") if idx.tz is not None else idx.tz_localize("UTC").tz_convert("Asia/Kolkata")
            g = g.between_time("09:15", "15:29")
        elif idx.tz is not None:
            g.index = idx.tz_localize(None)
        g.columns = ["o", "h", "l", "c"]
        out[t] = g
    return out


def daily_status(i15, d1):
    days = sorted(set(i15.index.date))
    if not days:
        return None
    today = days[-1]
    tb = i15[i15.index.date == today]
    prev = d1[d1.index.date < today]
    if prev.empty:
        return None
    pdh, pdl, pc_ = float(prev.h.iloc[-1]), float(prev.l.iloc[-1]), float(prev.c.iloc[-1])
    base = {"date": str(today), "pdh": round(pdh, 2), "pdl": round(pdl, 2)}
    if len(tb) < 4:
        return {**base, "kind": "pending"}
    fh = tb.iloc[:4]
    hi, lo, cl = float(fh.h.max()), float(fh.l.min()), float(fh.c.iloc[-1])
    side, kind = None, "inside"
    if hi > pdh and lo < pdl:
        kind = "both"
    elif hi > pdh:
        side, kind = "PDH", ("rejection" if cl < pdh else "held")
    elif lo < pdl:
        side, kind = "PDL", ("rejection" if cl > pdl else "held")
    close = float(tb.c.iloc[-1])
    level = pdh if side == "PDH" else pdl if side == "PDL" else None
    return {**base, "kind": kind, "side": side, "level": None if level is None else round(level, 2),
            "fh_high": round(hi, 2), "fh_low": round(lo, 2), "fh_open": round(float(fh.o.iloc[0]), 2), "fh_close": round(cl, 2), "close": round(close, 2),
            "move": round((close / pc_ - 1) * 100, 2), "complete": tb.index[-1].strftime("%H:%M") >= "15:15",
            "back_inside": None if level is None else bool(close < pdh if side == "PDH" else close > pdl)}


def verdict(z):
    return "Holds" if z >= 3 else "Weak" if z >= 2 else "Doesn't hold"


def validate(tick):
    out = {"generated": now_ist()}
    h = batch(tick, "730d", "1h")
    rn = ri = bn = bi = 0
    for g0 in h.values():
        prev = None
        for _, g in g0.groupby(g0.index.date):
            if len(g) < 5:
                continue
            if prev is not None:
                pdh, pdl, f, c = prev.h.max(), prev.l.min(), g.iloc[0], g.c.iloc[-1]
                for took, rej, back in ((f.h > pdh, f.c < pdh, c < pdh), (f.l < pdl, f.c > pdl, c > pdl)):
                    if took:
                        if rej:
                            rn += 1; ri += bool(back)
                        else:
                            bn += 1; bi += bool(back)
            prev = g
    z = twoprop(ri, rn, bi, bn)
    out["daily"] = {"rej": pc(ri, rn), "brk": pc(bi, bn), "rej_n": rn, "brk_n": bn, "z": round(z, 1), "verdict": verdict(z)}
    d = batch(tick, "10y", "1d")
    rn = ri = bn = bi = 0
    for g0 in d.values():
        g0 = g0[g0.h > g0.l]
        weeks = [g for _, g in g0.groupby(g0.index.to_period("W-FRI")) if len(g) >= 3]
        for prev, g in zip(weeks[:-1], weeks[1:]):
            pwh, pwl, f0, wc = prev.h.max(), prev.l.min(), g.iloc[0], g.c.iloc[-1]
            for took, rej, back in ((f0.h > pwh, f0.c < pwh, wc < pwh), (f0.l < pwl, f0.c > pwl, wc > pwl)):
                if took:
                    if rej:
                        rn += 1; ri += bool(back)
                    else:
                        bn += 1; bi += bool(back)
    z = twoprop(ri, rn, bi, bn)
    out["weekly"] = {"rej": pc(ri, rn), "brk": pc(bi, bn), "rej_n": rn, "brk_n": bn, "z": round(z, 1), "verdict": verdict(z)}
    out["stocks"] = len(h)
    return out


def main():
    tick = [s + ".NS" for s in STOCKS]
    old = load("scan.json", {}) or {}
    val = old.get("validation")
    week_ago = (datetime.now(IST) - timedelta(days=7)).strftime("%Y-%m-%d")
    if not val or val.get("generated", "")[:10] < week_ago:
        try:
            val = validate(tick)
            print(f"scanner validation: daily {val['daily']}  weekly {val['weekly']}")
        except Exception as e:
            print(f"scanner validation failed: {e}")
    if val and val.get("daily"):
        try:
            bt = load("backtest.json", {}) or {}
            inst = bt.get("instruments", {}) or {}
            tests = []
            for k, lab, unit in (("daily", "Stocks: first-hour trap (49 large caps)", "day"),
                                 ("weekly", "Stocks: weekly first-day trap (49 large caps)", "week")):
                x = val[k]
                tests.append({"id": f"stock_trap_{k}", "title": lab, "title_hi": "",
                              "claim": f"After a sweep of the previous {'day' if k == 'daily' else 'week'}'s high/low that closes back inside, the {unit} closes back inside more often than when the break holds.",
                              "verdict": "Holds" if x["verdict"] == "Holds" else "Doesn't hold",
                              "summary": f"After a trap the {unit} closed back inside {x['rej']} ({x['rej_n']} cases) vs {x['brk']} when the break held ({x['brk_n']} cases); z {x['z']}, pooled across stocks.",
                              "hi": "", "cols": ["Situation", "Cases", f"{unit.title()} closed back inside"],
                              "rows": [["Rejection close", x["rej_n"], x["rej"]], ["Held beyond", x["brk_n"], x["brk"]]],
                              "sample": "Current Nifty large caps; 2 years hourly (daily rule), 10 years daily (weekly rule). Stocks move together, so z is inflated; the effect size is the point."})
            for key in ("SENSEX", "NIFTY", "BANKNIFTY"):
                inst[key] = [t for t in inst.get(key, []) if not str(t.get("id", "")).startswith("stock_trap_")] + tests
            bt["instruments"] = inst
            save("backtest.json", bt)
        except Exception as e:
            print(f"stock tests not added: {e}")
    i15, d1 = batch(tick, "5d", "15m"), batch(tick, "3mo", "1d")
    rows = []
    for t in tick:
        if t in i15 and t in d1:
            try:
                rows.append({"sym": t[:-3], "daily": daily_status(i15[t], d1[t]), "weekly": weekly_trap(d1[t])})
            except Exception as e:
                print(f"   {t}: {e}")
    save("scan.json", {"generated": now_ist(), "universe": len(tick), "scanned": len(rows), "validation": val, "rows": rows})
    cnt = lambda f, k: sum(1 for r in rows if (r.get(f) or {}).get("kind") == k)
    print(f"scanner: {len(rows)} stocks | today traps {cnt('daily', 'rejection')}, held {cnt('daily', 'held')} | "
          f"week traps {cnt('weekly', 'rejection')}, held {cnt('weekly', 'held')}")


if __name__ == "__main__":
    main()
