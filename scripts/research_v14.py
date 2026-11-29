"""v14: gap-fill (NDOG) as a trade. Pre-registered: |gap| >= 0.2 ADR; enter at the 09:15 open against the gap;
target = previous close; stop A = gap size beyond the open (1:1), stop B = 0.5 ADR beyond the open; else exit at the close.
2y hourly bars for Sensex, Nifty and 49 large caps; stop-first inside a bar; costs 0.03% / 0.10%; z clustered by date.
New standalone rule: 'Edge' needs z >= 3 after 0.03% costs and both halves positive."""
import math

import pandas as pd

from common import now_ist, save
from scanner import STOCKS, batch

COSTS = (0.0003, 0.0010)
OUT = {"generated": now_ist(), "rows": []}


def trades(sym, h):
    D = [(k, g) for k, g in h.groupby(h.index.date) if len(g) >= 5]
    if len(D) < 30:
        return []
    adr = pd.Series([g["h"].max() - g["l"].min() for _, g in D]).rolling(14).mean().shift(1)
    out = []
    for i in range(15, len(D)):
        k, g = D[i]
        pg = D[i - 1][1]
        a = adr.iloc[i]
        if not a > 0:
            continue
        pc, o = float(pg["c"].iloc[-1]), float(g["o"].iloc[0])
        gap = o - pc
        if abs(gap) < 0.2 * a:
            continue
        side = "short" if gap > 0 else "long"
        for var, dist in (("A", abs(gap)), ("B", 0.5 * a)):
            stop = o + dist if side == "short" else o - dist
            r = None
            for _, b in g.iterrows():
                if side == "short":
                    if b["h"] >= stop:
                        r = -1.0; break
                    if b["l"] <= pc:
                        r = (o - pc) / dist; break
                else:
                    if b["l"] <= stop:
                        r = -1.0; break
                    if b["h"] >= pc:
                        r = (pc - o) / dist; break
            if r is None:
                c = float(g["c"].iloc[-1])
                r = ((o - c) if side == "short" else (c - o)) / dist
            out.append({"sym": sym, "var": var, "date": str(k), "r": float(r), "cost_r": o / dist, "big": bool(abs(gap) >= 0.5 * a)})
    return out


def summarize(T, label):
    if len(T) < 30:
        print(f"   {label:40} n={len(T):>5}  too few")
        return
    df = pd.DataFrame(T)
    df["c03"] = df["r"] - COSTS[0] * df["cost_r"]
    df["c10"] = df["r"] - COSTS[1] * df["cost_r"]
    g = df.groupby("date")["c03"].mean()
    z = float(g.mean() / (g.std(ddof=1) / math.sqrt(len(g)))) if g.std(ddof=1) > 0 else 0.0
    dates = sorted(df["date"].unique())
    half = dates[len(dates) // 2]
    h1, h2 = float(df[df["date"] < half]["c03"].mean()), float(df[df["date"] >= half]["c03"].mean())
    wins, losses = df["c03"][df["c03"] > 0].sum(), -df["c03"][df["c03"] < 0].sum()
    v = "Edge" if z >= 3 and h1 > 0 and h2 > 0 else "Weak" if z >= 1.5 and h1 > 0 and h2 > 0 else "No edge"
    r = {"label": label, "n": len(df), "win": int(round(100 * (df["c03"] > 0).mean())), "r_gross": round(float(df["r"].mean()), 3),
         "r_c03": round(float(df["c03"].mean()), 3), "r_c10": round(float(df["c10"].mean()), 3),
         "pf": round(float(wins / losses), 2) if losses > 0 else None, "z": round(z, 1), "halves": [round(h1, 3), round(h2, 3)], "verdict": v}
    OUT["rows"].append(r)
    print(f"   {label:40} n={r['n']:>5}  win {r['win']:>3}%  R gross {r['r_gross']:+.3f}  @0.03% {r['r_c03']:+.3f}  @0.10% {r['r_c10']:+.3f}"
          f"  PF {r['pf']}  z {r['z']:+.1f}  halves {r['halves']}  -> {v}")


def main():
    idx = batch(["^BSESN", "^NSEI"], "730d", "1h")
    TI = sum((trades(k, v) for k, v in idx.items()), [])
    stk = batch([s + ".NS" for s in STOCKS], "730d", "1h")
    TS = sum((trades(k, v) for k, v in stk.items()), [])
    for U, T in (("INDEX", TI), ("STOCKS", TS)):
        print(f"\n----- {U} -----")
        for var, nm in (("A", "stop = gap size (1:1)"), ("B", "stop = 0.5 ADR")):
            sub = [t for t in T if t["var"] == var]
            summarize(sub, f"{U} {nm}")
            summarize([t for t in sub if t["big"]], f"{U} {nm} · big gaps")
            summarize([t for t in sub if not t["big"]], f"{U} {nm} · small gaps")
    save("research_v14.json", OUT)
    print(f"\nSUMMARY: {sum(r['verdict'] == 'Edge' for r in OUT['rows'])} rows with an Edge after costs")


if __name__ == "__main__":
    main()
