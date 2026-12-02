#!/usr/bin/env python3
"""US -> India study (research only; nothing here changes the dashboard).
Question: do overnight US moves, VIX, crude, gold, dollar/yield stress or US-India weekly
divergence tell us anything about Sensex AFTER the Indian open?
Rules: only US closes that happened before the Indian open are used; event spacing removes overlap;
'Holds' needs |z| >= 3 overall and the same direction with |z| >= 1.5 in both 2007-16 and 2017-26."""
import json
import math
import os
import time
from datetime import datetime

import numpy as np
import pandas as pd
import yfinance as yf

START = "2007-06-01"
SPLIT = pd.Timestamp("2017-01-01")
TICKERS = {"SENSEX": "^BSESN", "SPX": "^GSPC", "NDX": "^IXIC", "VIX": "^VIX",
           "CRUDE": "CL=F", "GOLD": "GC=F", "DXY": "DX-Y.NYB", "US10Y": "^TNX"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "us_study.json")


def get(t):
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


def zprop(k, n, p0):
    if n == 0 or p0 <= 0 or p0 >= 1:
        return 0.0
    return (k / n - p0) / math.sqrt(p0 * (1 - p0) / n)


def zmean(sample, pop):
    sample = np.asarray(sample, float)
    sample = sample[~np.isnan(sample)]
    pop = np.asarray(pop, float)
    pop = pop[~np.isnan(pop)]
    if len(sample) < 5 or len(pop) < 20 or pop.std(ddof=1) == 0:
        return 0.0
    return (sample.mean() - pop.mean()) / (pop.std(ddof=1) / math.sqrt(len(sample)))


def space(flags, gap):
    out, last = [], -10 ** 9
    for i, f in enumerate(flags):
        if f and i - last >= gap:
            out.append(i)
            last = i
    return np.array(out, dtype=int)


def verdict(z, h1, h2):
    if abs(z) >= 3 and np.sign(h1) == np.sign(z) and np.sign(h2) == np.sign(z) and min(abs(h1), abs(h2)) >= 1.5:
        return "Holds"
    if abs(z) >= 2:
        return "Weak"
    return "Not proven"


ROWS = []


def add(id_, name, n, value, base, z, h1, h2, note="", override=None):
    ROWS.append({"id": id_, "name": name, "n": int(n), "event": value, "normal": base,
                 "z": round(float(z), 2), "z_2007_16": round(float(h1), 2), "z_2017_26": round(float(h2), 2),
                 "verdict": override or verdict(z, h1, h2), "note": note})


def halves(index):
    full = pd.Series(True, index=index)
    early = pd.Series(index < SPLIT, index=index)
    return full, early, ~early


def prop_row(id_, name, ev, succ, valid, note="", override=None):
    ev = ev.fillna(False).astype(bool)
    succ = succ.fillna(False).astype(bool)
    valid = valid.fillna(False).astype(bool)

    def part(sel):
        v = valid & sel
        e = ev & v
        n = int(e.sum())
        k = int((succ & e).sum())
        p0 = float((succ & v).sum()) / max(1, int(v.sum()))
        return n, k, p0, zprop(k, n, p0)

    full, early, late = halves(ev.index)
    n, k, p0, z = part(full)
    h1 = part(early)[3]
    h2 = part(late)[3]
    add(id_, name, n, f"{k / n:.0%}" if n else "-", f"{p0:.0%}", z, h1, h2, note, override)


def mean_row(id_, name, ev, val, valid, fmt, spacing=1, note=""):
    ev = ev.fillna(False).astype(bool)
    valid = valid.fillna(False).astype(bool) & val.notna()

    def part(sel):
        e = (ev & valid & sel).values
        idx = space(e, spacing)
        sample = val.values[idx]
        pop = val[valid & sel].values
        m = float(np.mean(sample)) if len(idx) else float("nan")
        return len(idx), m, float(np.mean(pop)) if len(pop) else float("nan"), zmean(sample, pop)

    full, early, late = halves(ev.index)
    n, m, b, z = part(full)
    h1 = part(early)[3]
    h2 = part(late)[3]
    add(id_, name, n, fmt(m) if n else "-", fmt(b), z, h1, h2, note)


def main():
    raw = {k: get(t) for k, t in TICKERS.items()}
    print("downloaded rows:", {k: (len(v) if v is not None else 0) for k, v in raw.items()})
    if raw["SENSEX"] is None or raw["SPX"] is None:
        raise SystemExit("Sensex or S&P 500 data missing - Yahoo may be down, try again later")

    s = raw["SENSEX"].copy()
    s = s[(s.Open > 0) & (s.High > s.Low)]
    s["pc"] = s.Close.shift(1)
    s["gap"] = s.Open / s.pc - 1
    s["intra"] = s.Close / s.Open - 1
    fake_open = (s.Open - s.pc).abs() < 0.01
    s.loc[fake_open, ["gap", "intra"]] = np.nan
    tr = pd.concat([s.High - s.Low, (s.High - s.pc).abs(), (s.Low - s.pc).abs()], axis=1).max(axis=1)
    s["atr"] = tr.rolling(20).mean().shift(1)
    s["rng"] = (s.High - s.Low) / s["atr"]
    s["fwd10"] = s.Close.shift(-9) / s.Open - 1
    s["cc"] = s.Close / s.pc - 1
    s = s.iloc[1:]

    d = s.index.values
    prev = np.concatenate([[d[0] - np.timedelta64(3, "D")], d[:-1]])

    def last_before(series, dates):
        return np.searchsorted(series.index.values, dates, side="left") - 1

    def fresh(series, p):
        age = np.full(len(p), 999.0)
        ok = p >= 0
        age[ok] = (d[ok] - series.index.values[p[ok]]) / np.timedelta64(1, "D")
        return age <= 5

    def level(series):
        series = series.dropna()
        p = last_before(series, d)
        out = np.full(len(d), np.nan)
        ok = (p >= 0) & fresh(series, p)
        out[ok] = series.values[p[ok]]
        return pd.Series(out, index=s.index)

    def overnight(series):
        series = series.dropna()
        series = series[series > 0]
        pn = last_before(series, d)
        pp = last_before(series, prev)
        out = np.full(len(d), np.nan)
        ok = (pn >= 0) & (pp >= 0) & (pn != pp) & fresh(series, pn)
        out[ok] = series.values[pn[ok]] / series.values[pp[ok]] - 1
        return pd.Series(out, index=s.index)

    s["spx"] = overnight(raw["SPX"].Close)
    if raw["NDX"] is not None:
        s["ndx"] = overnight(raw["NDX"].Close)
    if raw["VIX"] is not None:
        s["vix"] = level(raw["VIX"].Close)
        s["vixchg"] = overnight(raw["VIX"].Close)
    if raw["CRUDE"] is not None:
        s["crude"] = overnight(raw["CRUDE"].Close)
    if raw["GOLD"] is not None:
        s["gold"] = overnight(raw["GOLD"].Close)
    if raw["DXY"] is not None and raw["US10Y"] is not None:
        dx = raw["DXY"].Close
        ty = raw["US10Y"].Close
        dxh = (dx > dx.shift(1).rolling(20).max()).astype(float)
        tyh = (ty > ty.shift(1).rolling(20).max()).astype(float)
        s["stress"] = (level(dxh) == 1) & (level(tyh) == 1)

    pct = lambda x: f"{x * 100:+.2f}%"
    ratio = lambda x: f"{x:.2f}x"
    v_gap = s.gap.notna() & s.spx.notna() & (s.gap != 0)
    v_intra = s.intra.notna() & s.spx.notna()
    v_rng = s.rng.notna() & s.spx.notna()

    # 1. Opening gap (explains the open; already visible via GIFT Nifty)
    prop_row("us_gap_agree", "S&P moved >0.5% overnight -> Sensex gap opens the same way",
             s.spx.abs() > 0.005, np.sign(s.gap) == np.sign(s.spx), v_gap,
             note="Explains the open; GIFT Nifty already shows this at 08:45", override="Known (priced at open)")

    # 2. Direction AFTER the open
    prop_row("spx_up_follow", "S&P up >0.5% -> Sensex closes above its open", s.spx > 0.005, s.intra > 0, v_intra)
    prop_row("spx_dn_follow", "S&P down >0.5% -> Sensex closes below its open", s.spx < -0.005, s.intra < 0, v_intra)
    prop_row("spx_bigup_follow", "S&P up >1.5% -> Sensex closes above its open", s.spx > 0.015, s.intra > 0, v_intra)
    prop_row("spx_bigdn_follow", "S&P down >1.5% -> Sensex closes below its open", s.spx < -0.015, s.intra < 0, v_intra)
    if "ndx" in s:
        v_n = s.intra.notna() & s.ndx.notna()
        prop_row("ndx_up_follow", "Nasdaq up >1% -> Sensex closes above its open", s.ndx > 0.01, s.intra > 0, v_n)
        prop_row("ndx_dn_follow", "Nasdaq down >1% -> Sensex closes below its open", s.ndx < -0.01, s.intra < 0, v_n)

    # 3. Day range (volatility)
    mean_row("spx_big_range", "|S&P| >1.5% overnight -> Sensex day range (x normal ATR)",
             s.spx.abs() > 0.015, s.rng, v_rng, ratio)
    if "vix" in s:
        v_r2 = s.rng.notna() & s.vix.notna()
        mean_row("vix_high_range", "VIX above 25 -> Sensex day range (x ATR)", s.vix > 25, s.rng, v_r2, ratio)
        mean_row("vix_jump_range", "VIX up >15% overnight -> Sensex day range (x ATR)", s.vixchg > 0.15, s.rng, v_r2, ratio)
        prop_row("vix_jump_dn", "VIX up >15% overnight -> Sensex closes below its open",
                 s.vixchg > 0.15, s.intra < 0, s.intra.notna() & s.vixchg.notna())

    # 4. Crude and gold
    if "crude" in s:
        v_c = s.intra.notna() & s.crude.notna()
        mean_row("crude_up", "Crude up >3% overnight -> Sensex open->close", s.crude > 0.03, s.intra, v_c, pct)
        mean_row("crude_dn", "Crude down >3% overnight -> Sensex open->close", s.crude < -0.03, s.intra, v_c, pct)
    if "gold" in s:
        v_g = s.intra.notna() & s.gold.notna()
        mean_row("gold_up", "Gold up >2% overnight -> Sensex open->close", s.gold > 0.02, s.intra, v_g, pct)

    # 5. Dollar + yield stress
    if "stress" in s:
        mean_row("usd_yield_stress", "Dollar AND US 10Y both at 20-day highs -> Sensex next 10 days",
                 s.stress, s.fwd10, s.fwd10.notna(), pct, spacing=10)

    # 6. US-India weekly divergence (SMT)
    def weekly(df):
        return df.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    j = weekly(raw["SENSEX"]).join(weekly(raw["SPX"]), how="inner", lsuffix="_in", rsuffix="_us")
    nh_in = j.High_in > j.High_in.shift(1).rolling(4).max()
    nh_us = j.High_us > j.High_us.shift(1).rolling(4).max()
    nl_in = j.Low_in < j.Low_in.shift(1).rolling(4).min()
    nl_us = j.Low_us < j.Low_us.shift(1).rolling(4).min()
    fwd = j.Close_in.shift(-4) / j.Open_in.shift(-1) - 1
    vw = fwd.notna()
    mean_row("smt_us_high", "US 4-week high, Sensex not -> Sensex next 4 weeks", nh_us & ~nh_in, fwd, vw, pct, spacing=4)
    mean_row("smt_in_high", "Sensex 4-week high, US not -> Sensex next 4 weeks", nh_in & ~nh_us, fwd, vw, pct, spacing=4)
    mean_row("smt_us_low", "US 4-week low, Sensex not -> Sensex next 4 weeks", nl_us & ~nl_in, fwd, vw, pct, spacing=4)
    mean_row("smt_in_low", "Sensex 4-week low, US not -> Sensex next 4 weeks", nl_in & ~nl_us, fwd, vw, pct, spacing=4)

    # Context (display only, not a signal)
    both = s[["spx", "cc"]].dropna()
    ctx = {
        "last_india_date": str(s.index[-1].date()),
        "corr_spx_overnight_vs_sensex_day_all": round(float(both.corr().iloc[0, 1]), 2),
        "corr_last_60_sessions": round(float(both.tail(60).corr().iloc[0, 1]), 2),
        "spx_overnight_last": round(float(s.spx.iloc[-1]) * 100, 2) if not np.isnan(s.spx.iloc[-1]) else None,
        "vix_last": round(float(s.vix.iloc[-1]), 1) if "vix" in s and not np.isnan(s.vix.iloc[-1]) else None,
    }

    out = {"generated": datetime.now().strftime("%Y-%m-%d %H:%M"), "start": START, "split": str(SPLIT.date()),
           "rule": "Holds = |z|>=3 and same direction with |z|>=1.5 in both halves; Weak = |z|>=2",
           "rows": ROWS, "context": ctx}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)

    print()
    print(f"{'Test':<66} {'N':>5} {'Event':>8} {'Normal':>8} {'z':>6} {'07-16':>6} {'17-26':>6}  Verdict")
    print("-" * 125)
    for r in ROWS:
        print(f"{r['name'][:66]:<66} {r['n']:>5} {r['event']:>8} {r['normal']:>8} {r['z']:>6} "
              f"{r['z_2007_16']:>6} {r['z_2017_26']:>6}  {r['verdict']}")
    print()
    print("Context:", ctx)


if __name__ == "__main__":
    main()
