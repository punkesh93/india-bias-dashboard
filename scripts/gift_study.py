"""Opening-gap study (what GIFT Nifty would tell us before 9:15). Daily since 2008 + 2y hourly."""
import math

import numpy as np
import pandas as pd

from backtest import daily
from common import now_ist, save
from scanner import batch

OUT = {"generated": now_ist(), "indices": {}}


def z2(k1, n1, k2, n2):
    if min(n1, n2) < 20:
        return 0.0
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return 0.0 if se == 0 else (k1 / n1 - k2 / n2) / se


def pct(x):
    return int(round(100 * x))


def study(t, name, hourly):
    d = daily(t)
    d = d[(d.index >= "2008-01-01") & (d["h"] > d["l"])].copy()
    d["pc"], d["ph"], d["pl"] = d["c"].shift(1), d["h"].shift(1), d["l"].shift(1)
    d["adr"] = (d["h"] - d["l"]).rolling(14).mean().shift(1)
    d = d.dropna()
    d["g"] = (d["o"] - d["pc"]) / d["adr"]
    base_up = float((d["c"] > d["o"]).mean())
    R = {"base_close_above_open": pct(base_up), "buckets": [], "outside": {}, "first_hour": {}}
    print(f"\n================ {name} ({len(d)} days since 2008) ================")
    print(f"All days: closed above the open {pct(base_up)}% of the time (the coin-flip baseline).")
    rows = []
    for lab, lo, hi in (("small", 0.2, 0.5), ("big", 0.5, 99)):
        for side, sg in (("up", 1), ("down", -1)):
            m = (d["g"] * sg >= lo) & (d["g"] * sg < hi)
            x = d[m]
            n = len(x)
            if n < 30:
                continue
            fill = ((x["l"] <= x["pc"]) if sg > 0 else (x["h"] >= x["pc"])).mean()
            cont = ((x["c"] > x["o"]) if sg > 0 else (x["c"] < x["o"])).mean()
            k_up = int((x["c"] > x["o"]).sum())
            z = z2(k_up, n, int((d["c"] > d["o"]).sum()), len(d))
            green = ((x["c"] > x["pc"]) if sg > 0 else (x["c"] < x["pc"])).mean()
            r = {"size": lab, "side": side, "n": n, "fill": pct(fill), "continue": pct(cont), "z_dir": round(z * sg, 1), "kept_gap_side": pct(green)}
            R["buckets"].append(r)
            word = "upar" if sg > 0 else "neeche"
            print(f"\nGap {side} ({lab}: {lo}–{'∞' if hi > 50 else hi}× normal day range) — {n} days")
            print(f"   Q2 gap fill (yesterday's close touched same day): {r['fill']}%")
            print(f"   Q1 day kept going {word} after the open: {r['continue']}%  (z {r['z_dir']:+.1f} vs baseline)")
            print(f"   Day closed on the gap side of yesterday's close: {r['kept_gap_side']}%")
            lean = abs(z) >= 3
            print(f"   Matlab: {'gap direction ka asar dikhta hai — lean consider kar sakte hain' if lean else 'gap se din ka direction (open ke baad) predict nahi hota'}; "
                  f"{'gap fill aksar hota hai' if r['fill'] >= 50 else 'gap fill aadhe se kam din hota hai'} ({r['fill']}%).")
    for side, sg in (("above high", 1), ("below low", -1)):
        m = (d["o"] > d["ph"]) if sg > 0 else (d["o"] < d["pl"])
        x = d[m]
        if len(x) < 30:
            continue
        back = ((x["c"] < x["ph"]) if sg > 0 else (x["c"] > x["pl"])).mean()
        R["outside"][side] = {"n": len(x), "back_inside": pct(back)}
        print(f"\nQ3 Opened {side} of yesterday's range — {len(x)} days: closed back inside yesterday's range {pct(back)}%")
        print(f"   Matlab: {'aise opens aksar fail hote hain (wapas range mein)' if back >= 0.55 else 'aise opens zyada tar bahar hi tikte hain' if back <= 0.45 else 'lagbhag 50-50 — open ke bahar hone se kuch pata nahi chalta'}.")
    if hourly is not None and len(hourly):
        D = [(k, g) for k, g in hourly.groupby(hourly.index.date) if len(g) >= 5]
        recs = []
        for i in range(15, len(D)):
            k, g = D[i]
            pg = D[i - 1][1]
            adr = np.mean([D[j][1]["h"].max() - D[j][1]["l"].min() for j in range(i - 14, i)])
            gp = (g["o"].iloc[0] - pg["c"].iloc[-1]) / adr if adr else 0
            f = g.iloc[0]
            recs.append({"g": gp, "low_fh": f["l"] <= g["l"].min(), "high_fh": f["h"] >= g["h"].max()})
        H = pd.DataFrame(recs)
        bl, bh = H["low_fh"].mean(), H["high_fh"].mean()
        print(f"\nQ4 First hour (2y hourly, {len(H)} days). All days: day's LOW in first hour {pct(bl)}%, day's HIGH in first hour {pct(bh)}%")
        for side, sg in (("up", 1), ("down", -1)):
            x = H[H["g"] * sg >= 0.2]
            if len(x) < 25:
                continue
            lo_, hi_ = x["low_fh"].mean(), x["high_fh"].mean()
            zl = z2(int(x["low_fh"].sum()), len(x), int(H["low_fh"].sum()), len(H))
            zh = z2(int(x["high_fh"].sum()), len(x), int(H["high_fh"].sum()), len(H))
            R["first_hour"][side] = {"n": len(x), "low_fh": pct(lo_), "high_fh": pct(hi_), "z_low": round(zl, 1), "z_high": round(zh, 1)}
            key_side = "LOW" if lo_ > hi_ else "HIGH"
            print(f"   Gap {side} days ({len(x)}): day's LOW in first hour {pct(lo_)}% (z {zl:+.1f}) · day's HIGH in first hour {pct(hi_)}% (z {zh:+.1f})")
            print(f"   Matlab: gap {side} ke din first hour ka {key_side} zyada baar din ka extreme banta hai ({max(pct(lo_), pct(hi_))}%).")
    OUT["indices"][name] = R


def main():
    hb = batch(["^NSEI", "^BSESN"], "730d", "1h")
    study("^NSEI", "Nifty", hb.get("^NSEI"))
    study("^BSESN", "Sensex", hb.get("^BSESN"))
    save("gift_study.json", OUT)


if __name__ == "__main__":
    main()
