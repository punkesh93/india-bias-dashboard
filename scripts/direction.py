"""Sensex bias: after the first hour (10:15), what did Sensex do on past days with the same situation?
Says Lean UP / Lean DOWN only when the edge is real (>=40 cases, |z|>=2, same side in both halves)."""
import math
from datetime import datetime, timedelta, timezone

import pandas as pd

from backtest import daily, hourly
from common import load, now_ist, save

IST = timezone(timedelta(hours=5, minutes=30))
LABEL = {"trap_pdh": "Trap at yesterday's high (swept above, closed back inside)",
         "trap_pdl": "Trap at yesterday's low (swept below, closed back inside)",
         "held_up": "Breakout above yesterday's high held",
         "held_down": "Breakdown below yesterday's low held",
         "inside_up": "Inside yesterday's range, first hour up",
         "inside_down": "Inside yesterday's range, first hour down"}
LABEL_HI = {"trap_pdh": "Kal ke high pe trap 🪤 (upar sweep, wapas andar close)",
            "trap_pdl": "Kal ke low pe trap 🪤 (neeche sweep, wapas andar close)",
            "held_up": "Kal ke high ke upar breakout hold ⬆️",
            "held_down": "Kal ke low ke neeche breakdown hold ⬇️",
            "inside_up": "Kal ki range ke andar, pehla ghanta green",
            "inside_down": "Kal ki range ke andar, pehla ghanta red"}
BIAS_HI = {"Lean UP": "Lean UP ⬆️", "Lean DOWN": "Lean DOWN ⬇️", "No clear edge": "No clear edge ↔️"}


def classify(o, h, l, c, pdh, pdl):
    up, dn = h > pdh, l < pdl
    if up and not dn:
        return "trap_pdh" if c < pdh else "held_up"
    if dn and not up:
        return "trap_pdl" if c > pdl else "held_down"
    return "inside_up" if c >= o else "inside_down"


def history():
    h = hourly("^BSESN")
    rows, prev = [], None
    for k, g in h.groupby(h.index.date):
        if len(g) < 5:
            continue
        if prev is not None:
            f, rest = g.iloc[0], g.iloc[1:]
            st = classify(f["o"], f["h"], f["l"], f["c"], prev["h"].max(), prev["l"].min())
            close = g["c"].iloc[-1]
            rows.append({"date": k, "state": st, "up": bool(close > f["c"]), "mv": (close / f["c"] - 1) * 100,
                         "hi": (rest["h"].max() / f["c"] - 1) * 100, "lo": (rest["l"].min() / f["c"] - 1) * 100})
        prev = g
    return pd.DataFrame(rows)


def table(df):
    out = {}
    for st, g in df.groupby("state"):
        g = g.sort_values("date")
        n, p = len(g), g["up"].mean()
        z = (p - 0.5) / math.sqrt(0.25 / n)
        half = n // 2
        p1, p2 = g["up"].iloc[:half].mean(), g["up"].iloc[half:].mean()
        edge = n >= 40 and abs(z) >= 2 and (p1 - 0.5) * (p2 - 0.5) > 0
        out[st] = {"label": LABEL[st], "label_hi": LABEL_HI[st], "n": int(n), "p_up": int(round(100 * p)), "z": round(z, 1),
                   "halves": [int(round(100 * p1)), int(round(100 * p2))],
                   "bias": ("Lean UP" if p > 0.5 else "Lean DOWN") if edge else "No clear edge",
                   "avg_move": round(float(g["mv"].mean()), 2),
                   "up70": round(float(g["hi"].quantile(0.7)), 2), "dn70": round(float(g["lo"].quantile(0.3)), 2)}
    return out


def preopen():
    d = daily("^BSESN")
    d = d[(d.index >= "2008-01-01") & (d["h"] > d["l"])]
    adr = (d["h"] - d["l"]).rolling(14).mean().shift()
    up = ((d["h"] - d["c"].shift()) / adr).dropna()
    dn = ((d["c"].shift() - d["l"]) / adr).dropna()
    a, c = float((d["h"] - d["l"]).iloc[-14:].mean()), float(d["c"].iloc[-1])
    return {"from_close": round(c, 2), "asof": d.index[-1].strftime("%Y-%m-%d"),
            "high70": round(c + float(up.quantile(0.7)) * a), "low70": round(c - float(dn.quantile(0.7)) * a)}


def today(tbl):
    T = ((load("traps.json", {}) or {}).get("instruments") or {}).get("SENSEX") or {}
    d = T.get("daily") or {}
    td = (((load("intraday.json", {}) or {}).get("instruments") or {}).get("SENSEX") or {}).get("today") or {}
    if not d or d.get("kind") in (None, "pending"):
        return {"phase": "pre-open", "date": d.get("date")}
    k, side = d["kind"], d.get("side")
    if k == "rejection":
        st = "trap_pdh" if side == "PDH" else "trap_pdl"
    elif k == "held":
        st = "held_up" if side == "PDH" else "held_down"
    else:
        st = "inside_up" if (d.get("fh_close") or 0) >= (td.get("open") or 0) else "inside_down"
    row, fc = tbl.get(st, {}), d.get("fh_close")
    return {"phase": "closed" if d.get("complete") else "after-first-hour", "date": d.get("date"), "state": st,
            "label": LABEL[st], "label_hi": LABEL_HI[st], "bias": row.get("bias", "No clear edge"),
            "bias_hi": BIAS_HI.get(row.get("bias", "No clear edge")), "p_up": row.get("p_up"), "n": row.get("n"),
            "fh_close": fc, "hi70": round(fc * (1 + row.get("up70", 0) / 100)) if fc else None,
            "lo70": round(fc * (1 + row.get("dn70", 0) / 100)) if fc else None, "close": d.get("close"),
            "outcome": None if not d.get("complete") or not fc else ("UP" if d.get("close", 0) > fc else "DOWN")}


def main():
    df = history()
    tbl = table(df)
    out = {"generated": now_ist(), "index": "SENSEX", "sample": f"{len(df)} sessions (2 years, hourly)",
           "base_up": int(round(100 * df["up"].mean())), "today": today(tbl), "next": preopen(), "table": tbl}
    save("direction.json", out)
    print(f"Sensex bias table ({out['sample']}; all days: {out['base_up']}% closed above the 10:15 price)")
    for st, r in sorted(tbl.items(), key=lambda kv: -kv[1]["n"]):
        print(f"   {r['label']:58} n={r['n']:>3}  up {r['p_up']:>3}%  z {r['z']:+.1f}  halves {r['halves']}  -> {r['bias']}")
    t = out["today"]
    print(f"Today ({t.get('date')}, {t['phase']}): {t.get('label', '-')} -> {t.get('bias', '-')}")
    print(f"Next session 70% range: low > {out['next']['low70']:,}  high < {out['next']['high70']:,}")


if __name__ == "__main__":
    main()
