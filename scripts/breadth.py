"""Heavyweight breadth: when Sensex makes a new high/low, do its top-10 stocks confirm?
Tests (since 2008, weekly cache): does a divergent high/low hold as the top/bottom more often than a confirmed one?
Daily: new 20-day extreme, outcome = not exceeded in next 10 sessions. Weekly: new 4-week extreme, outcome = not exceeded in next 4 weeks."""
import math
from datetime import datetime, timedelta, timezone

import numpy as np

from backtest import daily
from common import load, now_ist, save

IST = timezone(timedelta(hours=5, minutes=30))
HEAVY = ["RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "BHARTIARTL", "TCS", "LT", "ITC", "SBIN", "AXISBANK"]


def data():
    S = daily("^BSESN")
    S = S[(S.index >= "2008-01-01") & (S["h"] > S["l"])]
    st = {}
    for s in HEAVY:
        try:
            d = daily(s + ".NS")
            st[s] = d[d["h"] > d["l"]].reindex(S.index)
        except Exception as e:
            print(f"   {s}: {e}")
    return S, st


def weekly(df):
    return df.resample("W-FRI").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna(how="all")


def breadth_at(stk, t, look, side, recent=3):
    col = "h" if side == "hi" else "l"
    cnt = avail = 0
    for d in stk.values():
        a = d[col].values
        if t - look - recent < 0 or np.isnan(a[t - look - recent:t + 1]).any():
            continue
        avail += 1
        rec, pri = a[t - recent + 1:t + 1], a[t - look - recent + 1:t - recent + 1]
        if (rec.max() > pri.max()) if side == "hi" else (rec.min() < pri.min()):
            cnt += 1
    return int(cnt), int(avail)


def run_test(S, stk, look, fwd, side, gap):
    col = "h" if side == "hi" else "l"
    X, C = S[col].values, S["c"].values
    ev, last = [], -999
    for t in range(look + 3, len(S) - fwd):
        new = X[t] > X[t - look:t].max() if side == "hi" else X[t] < X[t - look:t].min()
        if not new or t - last < gap:
            continue
        cnt, avail = breadth_at(stk, t, look, side)
        if avail < 7:
            continue
        last = t
        held = X[t + 1:t + 1 + fwd].max() <= X[t] if side == "hi" else X[t + 1:t + 1 + fwd].min() >= X[t]
        ev.append((cnt <= 0.4 * avail, bool(held), float((C[t + fwd] / C[t] - 1) * 100)))
    d = [e for e in ev if e[0]]
    c = [e for e in ev if not e[0]]
    if len(d) < 10 or len(c) < 10:
        return {"verdict": "Not proven", "summary": f"not enough cases ({len(d)} divergent, {len(c)} confirmed)"}
    k1, n1, k2, n2 = sum(e[1] for e in d), len(d), sum(e[1] for e in c), len(c)
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = float((k1 / n1 - k2 / n2) / se) if se else 0.0
    word = "top" if side == "hi" else "bottom"
    dr, cr = float(np.mean([e[2] for e in d])), float(np.mean([e[2] for e in c]))
    return {"verdict": "Holds" if z >= 2 else "Weak" if z >= 1 else "Not proven", "z": round(z, 1),
            "div_held": int(round(100 * k1 / n1)), "conf_held": int(round(100 * k2 / n2)), "n_div": n1, "n_conf": n2,
            "div_ret": round(dr, 2), "conf_ret": round(cr, 2),
            "summary": f"Divergent {'highs' if side == 'hi' else 'lows'} stayed the {word} {round(100 * k1 / n1)}% of the time vs {round(100 * k2 / n2)}% when heavyweights confirmed ({n1} vs {n2} cases, z {z:+.1f}); next move {dr:+.2f}% vs {cr:+.2f}%."}


def live(S, stk, look, side, window):
    col = "h" if side == "hi" else "l"
    X = S[col].values
    for t in range(len(S) - 1, max(len(S) - 1 - window, look + 3), -1):
        new = X[t] > X[t - look:t].max() if side == "hi" else X[t] < X[t - look:t].min()
        if new:
            cnt, avail = breadth_at(stk, t, look, side)
            return {"date": S.index[t].strftime("%Y-%m-%d"), "level": round(float(X[t]), 2), "cnt": cnt, "avail": avail,
                    "divergent": bool(avail >= 7 and cnt <= 0.4 * avail)}
    return None


def main():
    try:
        old = load("breadth.json", {}) or {}
    except Exception:
        old = {}
    tests, tested = old.get("tests") or {}, old.get("tested")
    week_ago = (datetime.now(IST) - timedelta(days=7)).strftime("%Y-%m-%d")
    S, stk = data()
    Sw = weekly(S)
    stw = {k: weekly(v.dropna()).reindex(Sw.index) for k, v in stk.items()}
    if not tests or (tested or "")[:10] < week_ago:
        tests = {"d_hi": run_test(S, stk, 20, 10, "hi", 10), "d_lo": run_test(S, stk, 20, 10, "lo", 10),
                 "w_hi": run_test(Sw, stw, 4, 4, "hi", 2), "w_lo": run_test(Sw, stw, 4, 4, "lo", 2)}
        tested = now_ist()
        for k, t in tests.items():
            print(f"   {k}: {t['verdict']} — {t['summary']}")
    lv = {"daily_hi": live(S, stk, 20, "hi", 5), "daily_lo": live(S, stk, 20, "lo", 5),
          "weekly_hi": live(Sw, stw, 4, "hi", 1), "weekly_lo": live(Sw, stw, 4, "lo", 1)}
    save("breadth.json", {"generated": now_ist(), "tested": tested, "tests": tests, "live": lv, "list": HEAVY})
    for k, v in lv.items():
        print(f"   live {k}: {v}")


if __name__ == "__main__":
    main()
