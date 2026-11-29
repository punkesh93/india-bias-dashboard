"""v13 research: ICT ablation stack on the proven first-hour trap (Sensex+Nifty and 49 large caps, 2y hourly)
and NWOG/NDOG vs an equal-distance control. Pre-registered rules; no tuning."""
import math

import numpy as np
import pandas as pd

from backtest import daily
from common import now_ist, save
from scanner import STOCKS, batch

COSTS = (0.0003, 0.0010)
OUT = {"generated": now_ist(), "ablation": [], "gaps": []}


def twoprop(k1, n1, k2, n2):
    if min(n1, n2) < 10:
        return 0.0
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return 0.0 if se == 0 else (k1 / n1 - k2 / n2) / se


def trades_for(sym, h, vixmap):
    D = [(k, g) for k, g in h.groupby(h.index.date) if len(g) >= 5]
    if len(D) < 40:
        return []
    dd = pd.DataFrame({"h": [g["h"].max() for _, g in D], "l": [g["l"].min() for _, g in D],
                       "c": [g["c"].iloc[-1] for _, g in D]}, index=pd.to_datetime([str(k) for k, _ in D]))
    adr = (dd["h"] - dd["l"]).rolling(14).mean().shift(1)
    hi20, lo20 = dd["h"].rolling(20).max().shift(1), dd["l"].rolling(20).min().shift(1)
    wk = dd["c"].groupby(dd.index.to_period("W-FRI")).last()
    out = []
    for i in range(21, len(D)):
        k, g = D[i]
        pg, pp = D[i - 1][1], D[i - 2][1]
        a = adr.iloc[i]
        if not a > 0 or pd.isna(hi20.iloc[i]):
            continue
        pdh, pdl = pg["h"].max(), pg["l"].min()
        eq = (pdh + pdl) / 2
        f, rest, close = g.iloc[0], g.iloc[1:], g["c"].iloc[-1]
        sw_h, sw_l = f["h"] > pdh, f["l"] < pdl
        if sw_h == sw_l:
            continue
        if sw_h:
            if not f["c"] < pdh:
                continue
            side, entry, stop, opp = "short", f["c"], f["h"], pdl
        else:
            if not f["c"] > pdl:
                continue
            side, entry, stop, opp = "long", f["c"], f["l"], pdh
        risk = abs(entry - stop)
        if risk <= 0:
            continue
        tgt = eq if ((side == "short" and eq < entry) or (side == "long" and eq > entry)) else None
        r, mae = None, 0.0
        for _, b in rest.iterrows():
            mae = max(mae, (b["h"] - entry) if side == "short" else (entry - b["l"]))
            if side == "short":
                if b["h"] >= stop:
                    r = -1.0; break
                if tgt is not None and b["l"] <= tgt:
                    r = (entry - tgt) / risk; break
            else:
                if b["l"] <= stop:
                    r = -1.0; break
                if tgt is not None and b["h"] >= tgt:
                    r = (tgt - entry) / risk; break
        if r is None:
            r = ((close - entry) if side == "long" else (entry - close)) / risk
        mid20 = (hi20.iloc[i] + lo20.iloc[i]) / 2
        per = pd.Period(pd.Timestamp(str(k)), "W-FRI")
        pw = wk[wk.index < per]
        htf = None
        if len(pw) >= 2:
            down = pw.iloc[-1] < pw.iloc[-2]
            htf = bool(down) if side == "short" else bool(not down)
        out.append({"sym": sym, "date": str(k), "side": side, "r": float(r), "cost_r": float(entry / risk), "mae": float(mae / a),
                    "back": bool(close < pdh if side == "short" else close > pdl),
                    "loc": bool(entry > mid20 if side == "short" else entry < mid20),
                    "room": bool(abs(entry - opp) >= 0.6 * a), "htf": htf,
                    "ind": bool(pg["l"].min() < pp["l"].min() if side == "short" else pg["h"].max() > pp["h"].max()),
                    "gap": bool(abs(f["o"] - pg["c"].iloc[-1]) > 0.5 * a), "vix": vixmap.get(str(k))})
    return out


def summarize(T, label):
    if len(T) < 30:
        r = {"label": label, "n": len(T), "verdict": "too few"}
        OUT["ablation"].append(r)
        print(f"   {label:46} n={len(T):>5}  too few")
        return r
    df = pd.DataFrame(T)
    df["c03"] = df["r"] - COSTS[0] * df["cost_r"]
    df["c10"] = df["r"] - COSTS[1] * df["cost_r"]
    g = df.groupby("date")["c03"].mean()
    m, sd, nd = g.mean(), g.std(ddof=1), len(g)
    z = float(m / (sd / math.sqrt(nd))) if sd > 0 else 0.0
    dates = sorted(df["date"].unique())
    half = dates[len(dates) // 2]
    h1, h2 = float(df[df["date"] < half]["c03"].mean()), float(df[df["date"] >= half]["c03"].mean())
    wins, losses = df["c03"][df["c03"] > 0].sum(), -df["c03"][df["c03"] < 0].sum()
    v = "Edge" if z >= 2 and h1 > 0 and h2 > 0 else "Weak" if z >= 1 and h1 > 0 and h2 > 0 else "No edge"
    r = {"label": label, "n": len(df), "dates": nd, "back": int(round(100 * df["back"].mean())),
         "r_gross": round(float(df["r"].mean()), 3), "r_c03": round(float(df["c03"].mean()), 3), "r_c10": round(float(df["c10"].mean()), 3),
         "pf_c03": round(float(wins / losses), 2) if losses > 0 else None, "mae95": round(float(df["mae"].quantile(0.95)), 2),
         "z_c03": round(z, 1), "halves_c03": [round(h1, 3), round(h2, 3)], "verdict": v}
    OUT["ablation"].append(r)
    print(f"   {label:46} n={r['n']:>5}  back {r['back']:>3}%  R gross {r['r_gross']:+.3f}  @0.03% {r['r_c03']:+.3f}  @0.10% {r['r_c10']:+.3f}"
          f"  PF {r['pf_c03']}  MAE95 {r['mae95']}  z {r['z_c03']:+.1f}  halves {r['halves_c03']}  -> {v}")
    return r


def ablation(T, U):
    print(f"\n----- {U} -----")
    L1 = T
    summarize(L1, f"{U} L1 base trap")
    L2 = [t for t in L1 if t["loc"]]
    summarize(L2, f"{U} L2 +location")
    L3 = [t for t in L2 if t["room"]]
    summarize(L3, f"{U} L3 +room")
    L4 = [t for t in L3 if t["htf"] is True]
    summarize(L4, f"{U} L4 +weekly bias")
    summarize([t for t in L4 if t["ind"]], f"{U} L5 +inducement")
    for key, nm in (("loc", "location"), ("room", "room"), ("htf", "weekly bias"), ("ind", "inducement")):
        summarize([t for t in L1 if t[key] is True], f"{U} L1 + {nm} only")
    vv = [t["vix"] for t in L1 if t["vix"] is not None]
    if len(vv) > 60:
        q1, q2 = np.quantile(vv, [1 / 3, 2 / 3])
        summarize([t for t in L1 if t["vix"] is not None and t["vix"] <= q1], f"{U} diag low VIX")
        summarize([t for t in L1 if t["vix"] is not None and t["vix"] >= q2], f"{U} diag high VIX")
    summarize([t for t in L1 if t["gap"]], f"{U} diag big gap open")
    summarize([t for t in L1 if not t["gap"]], f"{U} diag normal open")


def gap_test(t, label):
    d = daily(t)
    d = d[(d.index >= "2008-01-01") & (d["h"] > d["l"])]
    adr = (d["h"] - d["l"]).rolling(14).mean().shift(1)

    def score(rows, name):
        n = len(rows)
        if n < 30:
            return
        rc, mc, rf, mf = (sum(x[i] for x in rows) for i in range(4))
        z1, z2 = twoprop(rc, n, mc, n), twoprop(rf, n, mf, n)
        for nm, k1, k2, z in (("CE (50% of gap)", rc, mc, z1), ("full gap", rf, mf, z2)):
            v = "Holds" if z >= 3 else "Weak" if z >= 1.5 else "No edge"
            OUT["gaps"].append({"label": f"{label} {name} {nm}", "n": n, "real": round(100 * k1 / n), "control": round(100 * k2 / n), "z": round(z, 1), "verdict": v})
            print(f"   {label} {name} — touch {nm}: {round(100 * k1 / n)}% vs control {round(100 * k2 / n)}% ({n} gaps, z {z:+.1f}) -> {v}")

    nd = []
    for i in range(15, len(d)):
        pc, o, h, l, a = d["c"].iloc[i - 1], d["o"].iloc[i], d["h"].iloc[i], d["l"].iloc[i], adr.iloc[i]
        g = o - pc
        if not a > 0 or abs(g) < 0.2 * a:
            continue
        hit = lambda x: l <= x <= h
        nd.append((hit(o - g / 2), hit(o + g / 2), hit(pc), hit(o + g)))
    score(nd, "NDOG (same day)")
    weeks = [g for _, g in d.groupby(d.index.to_period("W-FRI")) if len(g) >= 3]
    nw = []
    for pw, w in zip(weeks[:-1], weeks[1:]):
        pc, o, h, l = pw["c"].iloc[-1], w["o"].iloc[0], w["h"].max(), w["l"].min()
        a = adr.loc[w.index[0]]
        g = o - pc
        if not a > 0 or abs(g) < 0.2 * a:
            continue
        hit = lambda x: l <= x <= h
        nw.append((hit(o - g / 2), hit(o + g / 2), hit(pc), hit(o + g)))
    score(nw, "NWOG (same week)")


def main():
    vx = daily("^INDIAVIX")["c"].shift(1)
    vixmap = {d.strftime("%Y-%m-%d"): float(v) for d, v in vx.dropna().items()}
    idx = batch(["^BSESN", "^NSEI"], "730d", "1h")
    T_idx = trades_for("SENSEX", idx["^BSESN"], vixmap) + trades_for("NIFTY", idx["^NSEI"], vixmap) if len(idx) == 2 else []
    stk = batch([s + ".NS" for s in STOCKS], "730d", "1h")
    T_st = []
    for s, h in stk.items():
        T_st += trades_for(s, h, vixmap)
    print(f"trap trades: index {len(T_idx)}, stocks {len(T_st)} ({len(stk)} stocks)")
    ablation(T_idx, "INDEX")
    ablation(T_st, "STOCKS")
    print("\n----- Opening gaps vs equal-distance control (since 2008) -----")
    for t, lab in (("^BSESN", "Sensex"), ("^NSEI", "Nifty")):
        gap_test(t, lab)
    save("research_v13.json", OUT)
    edges = [r for r in OUT["ablation"] if r.get("verdict") == "Edge"]
    print(f"\n===== SUMMARY: {len(edges)} ablation rows with an Edge after costs =====")
    for r in edges:
        print(f"   {r['label']}: {r['r_c03']:+.3f}R after 0.03% (z {r['z_c03']}), halves {r['halves_c03']}")


if __name__ == "__main__":
    main()
