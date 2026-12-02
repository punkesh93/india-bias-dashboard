#!/usr/bin/env python3
"""Day-type study (research only). Can we tell before the open, or at 10:15, whether Sensex will have
a TREND day, a SEEK & DESTROY day (both sides swept, close in the middle) or a QUIET RANGE day?
Rules: only information available at that time; 'Holds' = |z|>=3 and same direction (|z|>=1.5) in both halves."""
import json
import math
import os
import time
from datetime import datetime

import numpy as np
import pandas as pd
import yfinance as yf

START = "2008-01-01"
SPLIT = pd.Timestamp("2017-01-01")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "daytype_study.json")
ROWS = []


def get_daily(t):
    for _ in range(3):
        try:
            df = yf.download(t, start=START, auto_adjust=False, progress=False, threads=False)
            if df is not None and not df.empty:
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                df = df[["Open", "High", "Low", "Close"]].dropna()
                idx = pd.to_datetime(df.index)
                if idx.tz is not None:
                    idx = idx.tz_localize(None)
                df.index = idx.normalize()
                return df[~df.index.duplicated(keep="last")].sort_index()
        except Exception as e:
            print("download failed", t, e)
        time.sleep(2)
    return None


def get_hourly(t):
    for _ in range(3):
        try:
            df = yf.download(t, period="730d", interval="60m", auto_adjust=False, progress=False, threads=False)
            if df is not None and not df.empty:
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                df = df[["Open", "High", "Low", "Close"]].dropna()
                idx = pd.to_datetime(df.index)
                idx = idx.tz_localize("Asia/Kolkata") if idx.tz is None else idx.tz_convert("Asia/Kolkata")
                df.index = idx
                return df.sort_index()
        except Exception as e:
            print("hourly download failed", t, e)
        time.sleep(2)
    return None


def zprop(k, n, p0):
    if n == 0 or p0 <= 0 or p0 >= 1:
        return 0.0
    return (k / n - p0) / math.sqrt(p0 * (1 - p0) / n)


def verdict(z, h1, h2, n):
    if n < 30:
        return "Too few"
    if abs(z) >= 3 and np.sign(h1) == np.sign(z) and np.sign(h2) == np.sign(z) and min(abs(h1), abs(h2)) >= 1.5:
        return "Holds"
    if abs(z) >= 2:
        return "Weak"
    return "Not proven"


def prop_row(group, id_, name, ev, succ, valid, split):
    ev = ev.astype("boolean").fillna(False).astype(bool)
    succ = succ.astype("boolean").fillna(False).astype(bool)
    valid = valid.astype("boolean").fillna(False).astype(bool)
    early = pd.Series(ev.index < split, index=ev.index)

    def part(sel):
        v = valid & sel
        e = ev & v
        n = int(e.sum())
        k = int((succ & e).sum())
        p0 = float((succ & v).sum()) / max(1, int(v.sum()))
        return n, k, p0, zprop(k, n, p0)

    n, k, p0, z = part(pd.Series(True, index=ev.index))
    h1 = part(early)[3]
    h2 = part(~early)[3]
    ROWS.append({"group": group, "id": id_, "name": name, "n": n,
                 "event": f"{k / n:.0%}" if n else "-", "normal": f"{p0:.0%}",
                 "z": round(z, 2), "z_h1": round(h1, 2), "z_h2": round(h2, 2), "verdict": verdict(z, h1, h2, n)})


def main():
    sx = get_daily("^BSESN")
    iv = get_daily("^INDIAVIX")
    vx = get_daily("^VIX")
    if sx is None:
        raise SystemExit("Sensex data missing - Yahoo may be down")

    s = sx[(sx.Open > 0) & (sx.High > sx.Low)].copy()
    s["pc"] = s.Close.shift(1)
    tr = pd.concat([s.High - s.Low, (s.High - s.pc).abs(), (s.Low - s.pc).abs()], axis=1).max(axis=1)
    s["atr"] = tr.rolling(20).mean().shift(1)
    s["r"] = (s.High - s.Low) / s.atr
    s["clv"] = (s.Close - s.Low) / (s.High - s.Low)
    pdh, pdl = s.High.shift(1), s.Low.shift(1)
    both = (s.High > pdh) & (s.Low < pdl)
    sd = (both & s.clv.between(0.25, 0.75)) | ((s.r >= 1.0) & s.clv.between(0.3, 0.7))
    trend = (s.r >= 1.0) & ((s.clv >= 0.75) | (s.clv <= 0.25)) & ~sd
    quiet = (s.r < 0.7) & ~sd & ~trend
    s["sd"], s["trend"], s["quiet"] = sd, trend, quiet
    fake = (s.Open - s.pc).abs() < 0.01
    s["gapA"] = ((s.Open - s.pc).abs() / s.atr).where(~fake)
    rng = s.High - s.Low
    valid = s.r.notna() & s.clv.notna()

    d = s.index.values
    prev = np.concatenate([[d[0] - np.timedelta64(3, "D")], d[:-1]])

    def pos(series, dates):
        return np.searchsorted(series.index.values, dates, side="left") - 1

    def level(series):
        series = series.dropna()
        p = pos(series, d)
        out = np.full(len(d), np.nan)
        ok = p >= 0
        out[ok] = series.values[p[ok]]
        return pd.Series(out, index=s.index)

    def overnight(series):
        series = series.dropna()
        series = series[series > 0]
        pn, pp = pos(series, d), pos(series, prev)
        out = np.full(len(d), np.nan)
        ok = (pn >= 0) & (pp >= 0) & (pn != pp)
        out[ok] = series.values[pn[ok]] / series.values[pp[ok]] - 1
        return pd.Series(out, index=s.index)

    preds = {
        "nr7": ("Yesterday was the narrowest day of last 7 (NR7)", rng.shift(1) <= rng.rolling(7).min().shift(1), valid),
        "inside_y": ("Yesterday was an inside day",
                     (s.High.shift(1) < s.High.shift(2)) & (s.Low.shift(1) > s.Low.shift(2)), valid),
        "big_y": ("Yesterday was a big day (range >= 1.5x ATR)", s.r.shift(1) >= 1.5, valid),
        "sd_y": ("Yesterday was a seek & destroy day", s.sd.shift(1) == True, valid),
        "big_gap": ("Big gap today (>= 0.5x ATR)", s.gapA >= 0.5, valid & s.gapA.notna()),
        "no_gap": ("Almost no gap today (< 0.1x ATR)", s.gapA < 0.1, valid & s.gapA.notna()),
    }
    if iv is not None:
        ivc = iv.Close
        ivpct = ivc.rolling(250).rank(pct=True)
        lvl = level(ivpct)
        preds["iv_hi"] = ("India VIX in top 20% of last year", lvl >= 0.8, valid & lvl.notna())
        preds["iv_lo"] = ("India VIX in bottom 20% of last year", lvl <= 0.2, valid & lvl.notna())
        ivj = overnight(ivc)
        preds["iv_jump"] = ("India VIX up >10% yesterday", ivj > 0.10, valid & ivj.notna())
    usv = None
    if vx is not None:
        usv = overnight(vx.Close)
        preds["us_vix"] = ("US VIX up >15% overnight", usv > 0.15, valid & usv.notna())

    classes = {"trend": ("Trend day", s.trend), "sd": ("Seek & destroy day", s.sd), "quiet": ("Quiet range day", s.quiet)}
    base_daily = {k: f"{float(v[1][valid].mean()):.0%}" for k, v in classes.items()}
    for pid, (pname, ev, vmask) in preds.items():
        for cid, (cname, succ) in classes.items():
            prop_row("pre-open", f"{pid}_{cid}", f"{pname} -> {cname}", ev, succ, vmask, SPLIT)

    widen = None
    if usv is not None:
        spike = (usv > 0.15) & valid
        calm = (usv <= 0.15) & valid & usv.notna()
        if spike.sum() >= 30:
            q_spike = float(s.r[spike].quantile(0.7))
            q_calm = float(s.r[calm].quantile(0.7))
            widen = {"q70_range_spike_x_atr": round(q_spike, 2), "q70_range_normal_x_atr": round(q_calm, 2),
                     "factor": round(q_spike / q_calm, 2)}

    # ---- At 10:15: what does the rest of the day do vs the first hour? (hourly, last ~2 years)
    hh = get_hourly("^BSESN")
    base_intra, first_times = {}, {}
    if hh is not None:
        recs = []
        for day, g in hh.groupby(hh.index.date):
            g = g.sort_index()
            if len(g) < 3:
                continue
            first, rest = g.iloc[:1], g.iloc[1:]
            first_times[first.index[0].strftime("%H:%M")] = first_times.get(first.index[0].strftime("%H:%M"), 0) + 1
            D = pd.Timestamp(day)
            if D not in s.index or pd.isna(s.at[D, "atr"]):
                continue
            r_hi = min(float(rest.High.max()), float(s.at[D, "High"]))
            r_lo = max(float(rest.Low.min()), float(s.at[D, "Low"]))
            recs.append({"date": D, "fh_hi": float(first.High.iloc[0]), "fh_lo": float(first.Low.iloc[0]),
                         "r_hi": r_hi, "r_lo": r_lo, "atr": float(s.at[D, "atr"]),
                         "pdh": float(pdh.at[D]), "pdl": float(pdl.at[D])})
        f = pd.DataFrame(recs).set_index("date").sort_index()
        up, dn = f.r_hi > f.fh_hi, f.r_lo < f.fh_lo
        f["both"], f["one"], f["inside"] = up & dn, up ^ dn, ~up & ~dn
        f["fhr"] = (f.fh_hi - f.fh_lo) / f.atr
        t1, t2 = f.fhr.quantile(1 / 3), f.fhr.quantile(2 / 3)
        isplit = f.index[len(f) // 2]
        vI = pd.Series(True, index=f.index)
        ipreds = {
            "fh_big": (f"First hour big (top third, >= {t2:.2f}x ATR)", f.fhr >= t2),
            "fh_small": (f"First hour small (bottom third, <= {t1:.2f}x ATR)", f.fhr <= t1),
            "fh_inside": ("First hour stayed inside previous day's range", (f.fh_hi < f.pdh) & (f.fh_lo > f.pdl)),
            "fh_one": ("First hour took PDH or PDL (one side)", (f.fh_hi > f.pdh) ^ (f.fh_lo < f.pdl)),
            "nr7": ("NR7 yesterday", preds["nr7"][1].reindex(f.index)),
            "big_gap": ("Big gap today", preds["big_gap"][1].reindex(f.index)),
        }
        if "iv_hi" in preds:
            ipreds["iv_hi"] = ("India VIX in top 20%", preds["iv_hi"][1].reindex(f.index))
        if "us_vix" in preds:
            ipreds["us_vix"] = ("US VIX up >15% overnight", preds["us_vix"][1].reindex(f.index))
        iclasses = {"both": "Rest of day breaks BOTH sides of first hour (seek & destroy)",
                    "one": "Rest of day breaks ONE side (trend)",
                    "inside": "Rest of day stays inside first hour (range)"}
        base_intra = {k: f"{float(f[k].mean()):.0%}" for k in iclasses}
        for pid, (pname, ev) in ipreds.items():
            for cid, cname in iclasses.items():
                prop_row("10:15", f"fh_{pid}_{cid}", f"{pname} -> {cname}", ev, f[cid], vI, isplit)

    out = {"generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
           "definitions": {
               "trend": "range >= 1.0x ATR and close in top or bottom 25% of the day's range",
               "seek_destroy": "both previous-day high and low taken with close in middle 50%, "
                               "OR range >= 1.0x ATR with close in middle 40%",
               "quiet": "range < 0.7x ATR"},
           "base_daily": base_daily, "base_after_1015": base_intra, "vix_spike_range": widen,
           "first_bar_times": first_times, "rows": ROWS}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)

    print("Normal day mix (2008-2026):", base_daily)
    print("After 10:15 mix (last ~2 years):", base_intra, "| first hourly bar times:", first_times)
    print("VIX-spike range check:", widen)
    for grp in ("pre-open", "10:15"):
        rows = [r for r in ROWS if r["group"] == grp]
        if not rows:
            continue
        print(f"\n===== {grp.upper()} =====")
        print(f"{'Test':<92} {'N':>5} {'Event':>6} {'Normal':>6} {'z':>6} {'h1':>6} {'h2':>6}  Verdict")
        print("-" * 145)
        for r in sorted(rows, key=lambda x: -abs(x["z"])):
            print(f"{r['name'][:92]:<92} {r['n']:>5} {r['event']:>6} {r['normal']:>6} {r['z']:>6} "
                  f"{r['z_h1']:>6} {r['z_h2']:>6}  {r['verdict']}")


if __name__ == "__main__":
    main()
