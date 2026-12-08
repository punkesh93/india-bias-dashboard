"""Market story in plain words (ICT daily framework): quarterly shift, dealing range + equilibrium, order flow,
index SMT (Sensex/Nifty/Bank Nifty), weekly trap and heavyweights -> one verdict + what to watch.
A reading, not a forecast. Quarterly shift and index SMT are also tested (weekly cache) and labelled honestly."""
import math
import re
from datetime import datetime, timedelta, timezone

import numpy as np

from backtest import daily
from common import load, now_ist, save
from traps import frame

IST = timezone(timedelta(hours=5, minutes=30))
KEYS = ["SENSEX", "NIFTY", "BANKNIFTY"]
NAME = {"SENSEX": "Sensex", "NIFTY": "Nifty 50", "BANKNIFTY": "Bank Nifty"}
QM = {1: "Jan–Mar", 2: "Apr–Jun", 3: "Jul–Sep", 4: "Oct–Dec"}


def f(x):
    s = f"{abs(x):.0f}"
    if len(s) > 3:
        s = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3]) + "," + s[-3:]
    return ("-" if x < 0 else "") + s


def mode(seg):
    o, c, h, l = float(seg.o.iloc[0]), float(seg.c.iloc[-1]), float(seg.h.max()), float(seg.l.min())
    rng = (h - l) or 1
    net = c - o
    return {"mode": "Consolidation" if abs(net) < 0.35 * rng else ("Rally" if net > 0 else "Drop"), "ret": round((c / o - 1) * 100, 1)}


def quarters(df):
    per = df.index.to_period("Q")
    cur, prev = per[-1], per[per < per[-1]].max()
    p, c = mode(df[per == prev]), mode(df[per == cur])
    p["label"], c["label"] = f"{QM[prev.quarter]} {prev.year}", f"{QM[cur.quarter]} {cur.year}"
    return p, c


def dealing(df, n=60):
    r = df.iloc[-n:]
    lo, hi, c = float(r.l.min()), float(r.h.max()), float(df.c.iloc[-1])
    return {"low": round(lo), "high": round(hi), "eq": round((lo + hi) / 2), "pos": int(round((c - lo) / (hi - lo) * 100)) if hi > lo else 50}


def flow(df, n=20):
    r = df.iloc[-n:]
    up, dn = float((r.c - r.o).clip(lower=0).sum()), float((r.o - r.c).clip(lower=0).sum())
    return "Buying" if up > 1.25 * dn else "Selling" if dn > 1.25 * up else "Mixed"


def smt(frames):
    H = {k: float(d.h.iloc[-10:].max()) > float(d.h.iloc[-30:-10].max()) for k, d in frames.items()}
    L = {k: float(d.l.iloc[-10:].min()) < float(d.l.iloc[-30:-10].min()) for k, d in frames.items()}
    if any(H.values()) and not all(H.values()):
        return "bearish", [k for k in H if not H[k]]
    if any(L.values()) and not all(L.values()):
        return "bullish", [k for k in L if not L[k]]
    if all(H.values()):
        return "confirmed_up", []
    if all(L.values()):
        return "confirmed_down", []
    return "none", []


def verdict_of(z):
    return "Holds" if z >= 2 else "Weak" if z >= 1 else "Not proven"


def tests():
    out = {}
    d = daily("^BSESN")
    q = d["c"].resample("QE").last().pct_change().dropna().values
    s = np.sign(q)
    flips = s[1:] != s[:-1]
    pu = float((q > 0).mean())
    p0 = 2 * pu * (1 - pu)
    n, p = len(flips), float(flips.mean())
    z = (p - p0) / math.sqrt(p0 * (1 - p0) / n)
    out["quarters"] = {"title": "Quarterly shift (next quarter goes the other way)", "verdict": verdict_of(z),
                       "summary": f"Sensex quarters since {d.index[0].year}: direction flipped {round(100 * p)}% of the time vs {round(100 * p0)}% expected by chance ({n} quarters, z {z:+.1f})."}
    S, N, B = d, daily("^NSEI"), daily("^NSEBANK")
    idx = S.index.intersection(N.index).intersection(B.index)
    idx = idx[idx >= "2008-01-01"]
    S, N, B = S.loc[idx], N.loc[idx], B.loc[idx]
    sc = S["c"].values
    fwd = np.full(len(sc), np.nan)
    fwd[:-10] = (sc[10:] / sc[:-10] - 1) * 100
    res = {"hi": {"div": [], "conf": []}, "lo": {"div": [], "conf": []}}
    last = {"hi": -99, "lo": -99}
    for t in range(20, len(idx) - 10):
        for side in ("hi", "lo"):
            col = "h" if side == "hi" else "l"
            if side == "hi":
                new = lambda df: df[col].iloc[t] > df[col].iloc[t - 20:t].max()
            else:
                new = lambda df: df[col].iloc[t] < df[col].iloc[t - 20:t].min()
            if t - last[side] < 10 or not new(S):
                continue
            last[side] = t
            res[side]["conf" if (new(N) and new(B)) else "div"].append(fwd[t])
    for side, key, word, sign in (("hi", "smt_high", "high", 1), ("lo", "smt_low", "low", -1)):
        a, b = np.array(res[side]["conf"]), np.array(res[side]["div"])
        if len(a) > 10 and len(b) > 10:
            se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
            z = sign * (a.mean() - b.mean()) / se if se else 0.0
            summ = f"When Sensex made a new 20-day {word}: next 10 days {a.mean():+.2f}% if Nifty and Bank Nifty confirmed vs {b.mean():+.2f}% if one failed ({len(a)} vs {len(b)} cases, z {z:+.1f})."
        else:
            z, summ = 0.0, "not enough cases"
        out[key] = {"title": f"Index SMT at a new {word}", "verdict": verdict_of(z), "summary": summ}
    return out


def clarity(T, df=None, key="SENSEX"):
    now = datetime.now(IST)
    today, hm = now.strftime("%Y-%m-%d"), now.strftime("%H:%M")
    nm = NAME.get(key, key)
    d = T.get("daily") or {}
    last = None
    if df is not None and len(df) >= 2:
        c, ph, pl = float(df.c.iloc[-1]), float(df.h.iloc[-2]), float(df.l.iloc[-2])
        ld = df.index[-1].strftime("%Y-%m-%d")
        if c > ph:
            last = ("up", ld, f"closed above yesterday's high ({f(ph)})", f"previous day ka high ({f(ph)}) toot ke upar close")
        elif c < pl:
            last = ("down", ld, f"closed below yesterday's low ({f(pl)})", f"previous day ka low ({f(pl)}) toot ke neeche close")
        else:
            last = ("range", ld, f"closed inside yesterday's range ({f(pl)} – {f(ph)})", f"previous day ki range ({f(pl)} – {f(ph)}) ke andar close")
    word = {"up": "UP day", "down": "DOWN day", "range": "Range day"}
    if last and last[1] == today and hm >= "15:30":
        return {"state": last[0], "head": f"Today: {word[last[0]]}", "why": f"{nm} {last[2]}. Tomorrow's direction after 10:15.",
                "head_hi": f"Aaj: {word[last[0]]}", "why_hi": f"{nm} {last[3]}. Next session ka direction 10:15 ke baad."}
    k, sd = d.get("kind"), d.get("side")
    if d.get("date") != today or k in (None, "pending"):
        te = f" Last session: {word[last[0]]} — {last[2]}." if last else ""
        th = f" Last session: {word[last[0]]} — {last[3]}." if last else ""
        return {"state": "wait", "head": "Direction: after 10:15", "why": "Watch the first hour (09:15–10:15) first." + te,
                "head_hi": "Direction: 10:15 ke baad", "why_hi": "Pehla ghanta (9:15–10:15) dekhne ke baad pata chalega." + th}
    if k == "held" and sd == "PDH":
        return {"state": "up", "head": "Previous day high broken", "why": "Yesterday's high broke and is holding.",
                "head_hi": "Previous day ka high toota", "why_hi": "Price uske upar hold kar raha hai."}
    if k == "held" and sd == "PDL":
        return {"state": "down", "head": "Previous day low broken", "why": "Yesterday's low broke and is holding.",
                "head_hi": "Previous day ka low toota", "why_hi": "Price uske neeche hold kar raha hai."}
    if k == "rejection":
        return {"state": "range", "head": "No clear direction", "why": "Fake move — a range day so far.",
                "head_hi": "Clear direction nahi", "why_hi": "Fake move — abhi tak range day."}
    if k == "both":
        return {"state": "range", "head": "No clear direction", "why": "Both sides broke — volatile.",
                "head_hi": "Clear direction nahi", "why_hi": "Dono side toote — volatile din."}
    return {"state": "range", "head": "No clear direction yet", "why": "The first hour stayed inside yesterday's range.",
            "head_hi": "Clear direction nahi (abhi tak)", "why_hi": "Pehla ghanta previous day ki range ke andar raha."}


def build(key, df, sm, T, H, TS):
    q_prev, q_cur = quarters(df)
    R, fl = dealing(df), flow(df)
    s, failed = sm
    F = T.get("focus") or {}
    wk = T.get("weekly") or {}
    up_w = wk.get("kind") == "rejection" and wk.get("side") == "PWH"
    dn_w = wk.get("kind") == "rejection" and wk.get("side") == "PWL"
    pos = R["pos"]
    bd = {}
    if key == "SENSEX":
        try:
            _bl = (load("breadth.json", {}) or {}).get("live") or {}
        except Exception:
            _bl = {}
        bd = {"hi": any((_bl.get(k) or {}).get("divergent") for k in ("daily_hi", "weekly_hi")),
              "lo": any((_bl.get(k) or {}).get("divergent") for k in ("daily_lo", "weekly_lo"))}
    warn_up = [x for x, on in (("SMT divergence", s == "bearish"), ("selling candles", fl == "Selling"),
                               ("weekly fake move up", up_w), ("breadth divergence", bd.get("hi"))) if on]
    warn_dn = [x for x, on in (("SMT divergence", s == "bullish"), ("buying candles", fl == "Buying"),
                               ("weekly fake move down", dn_w), ("breadth divergence", bd.get("lo"))) if on]
    if pos >= 60:
        side = "up"
        if len(warn_up) >= 2:
            v, vh, tone = "Rally — signs of weakness", "Rally — par weakness ke signs ⚠️", "warn"
            sm_en = f"The bigger move is up, but {len(warn_up)} warning signs are showing ({', '.join(warn_up)}). Chasing new longs here is risky."
            sm_hi = f"Bada move upar hai, par {len(warn_up)} warning signs hain ({', '.join(warn_up)}). Naya buy chase karna risky."
        elif len(warn_up) == 1:
            v, vh, tone = "Rally — pausing near the highs", "Rally — highs ke paas pause", "warn"
            sm_en = f"The bigger move is up and most signs still agree. One caution: {warn_up[0]}. Not a reversal signal on its own — watch the levels."
            sm_hi = f"Bada move upar hai aur zyada signs abhi bhi saath hain. Ek caution: {warn_up[0]}. Akele reversal signal nahi — levels dekho."
        else:
            v, vh, tone = "Rally in progress", "Rally chal rahi hai ⬆️", "up"
            sm_en = "The move is up and the signs agree. ICT-style: interest on dips into discount, not chasing highs."
            sm_hi = "Move upar hai aur signs saath hain. ICT style: dips (discount) pe interest, upar chase nahi."
    elif pos <= 40:
        side = "down"
        if len(warn_dn) >= 2:
            v, vh, tone = "Drop — signs of strength", "Drop — par strength ke signs ⚠️", "warn"
            sm_en = f"The bigger move is down, but {len(warn_dn)} strength signs are showing ({', '.join(warn_dn)}). Chasing new shorts here is risky."
            sm_hi = f"Bada move neeche hai, par {len(warn_dn)} strength signs hain ({', '.join(warn_dn)}). Naya sell chase karna risky."
        elif len(warn_dn) == 1:
            v, vh, tone = "Drop — pausing near the lows", "Drop — lows ke paas pause", "warn"
            sm_en = f"The bigger move is down and most signs still agree. One caution: {warn_dn[0]}. Not a reversal signal on its own — watch the levels."
            sm_hi = f"Bada move neeche hai aur zyada signs abhi bhi saath hain. Ek caution: {warn_dn[0]}. Akele reversal signal nahi — levels dekho."
        else:
            v, vh, tone = "Drop in progress", "Drop chal raha hai ⬇️", "down"
            sm_en = "The move is down and the signs agree. ICT-style: interest on rallies into premium, not chasing lows."
            sm_hi = "Move neeche hai aur signs saath hain. ICT style: rallies (premium) pe interest, neeche chase nahi."
    else:
        side = "flat"
        v, vh, tone = "Consolidation — middle of the range", "Consolidation — range ke beech ↔️", "flat"
        sm_en = "The market is ranging, waiting for a breakout. Stops are building at the range high and low."
        sm_hi = "Market range mein hai — breakout ka wait. Range ke high aur low pe stop-loss jama ho rahe hain."
    q_ok = TS.get("quarters", {}).get("verdict") == "Holds"
    s_ok = TS.get("smt_high" if s in ("bearish", "confirmed_up") else "smt_low", {}).get("verdict") == "Holds"
    why = [f"Last quarter ({q_prev['label']}): {q_prev['mode']} ({q_prev['ret']:+.1f}%). This quarter ({q_cur['label']}): {q_cur['mode']} ({q_cur['ret']:+.1f}%)." + ("" if q_ok else " (Quarterly shift: ICT idea, not proven on Indian data.)"),
           f"~3-month range {f(R['low'])}–{f(R['high'])}, equilibrium {f(R['eq'])}. Price is at {pos}% — {'premium (upper half)' if pos >= 50 else 'discount (lower half)'}.",
           {"Buying": "Last 20 days: the big candles are green (buying).", "Selling": "Last 20 days: the big candles are red (selling).", "Mixed": "Last 20 days: big candles are mixed."}[fl]]
    why_hi = [f"Last quarter ({q_prev['label']}): {q_prev['mode']} ({q_prev['ret']:+.1f}%). Is quarter ({q_cur['label']}): {q_cur['mode']} ({q_cur['ret']:+.1f}%)." + ("" if q_ok else " (Quarterly shift: ICT idea, Indian data pe proven nahi.)"),
              f"~3 mahine ki range {f(R['low'])}–{f(R['high'])}, equilibrium {f(R['eq'])}. Price abhi {pos}% pe — {'premium (upper half)' if pos >= 50 else 'discount (lower half)'}.",
              {"Buying": "Last 20 din: bade candles green (buying).", "Selling": "Last 20 din: bade candles red (selling).", "Mixed": "Last 20 din: bade candles mixed."}[fl]]
    names = ", ".join(NAME[x] for x in failed)
    smt_en = {"bearish": f"SMT: not all indices made the new high ({names} failed) — underlying weakness.",
              "bullish": f"SMT: not all indices made the new low ({names} held) — underlying strength.",
              "confirmed_up": "SMT: Sensex, Nifty and Bank Nifty all made new highs — rally confirmed.",
              "confirmed_down": "SMT: all three indices made new lows — drop confirmed.",
              "none": "SMT: no new high or low recently — nothing to compare."}[s]
    smt_hi = {"bearish": f"SMT: teeno indices ne new high nahi banaya ({names} fail) — underlying weakness.",
              "bullish": f"SMT: teeno indices ne new low nahi banaya ({names} hold) — underlying strength.",
              "confirmed_up": "SMT: Sensex, Nifty, Bank Nifty teeno new high pe — rally confirmed.",
              "confirmed_down": "SMT: teeno new low pe — drop confirmed.",
              "none": "SMT: haal mein new high/low nahi — compare karne ko kuch nahi."}[s]
    if s != "none" and not s_ok:
        smt_en += " (ICT idea, not proven on Indian data.)"
        smt_hi += " (ICT idea, proven nahi.)"
    why.append(smt_en)
    why_hi.append(smt_hi)
    if wk.get("kind") in ("rejection", "held") and wk.get("level"):
        lv, hs = f(wk["level"]), wk.get("side") == "PWH"
        if wk["kind"] == "rejection":
            _wr = ((load("traps.json", {}) or {}).get("stats") or {}).get("weekly_rej", "61%")
            why.append(f"This week: last week's {'high' if hs else 'low'} {lv} was swept and price came back inside (a fake move). Proven: such weeks close back inside last week's range ~{_wr} of the time — a range signal, not a trend reversal.")
            why_hi.append(f"Is week last week ka {'high' if hs else 'low'} {lv} sweep hoke wapas andar aaya (fake move). Proven: aise weeks ~{_wr} baar last week ki range ke andar close hote hain — range signal hai, trend reversal nahi.")
        else:
            why.append(f"This week: last week's {'high' if hs else 'low'} {lv} broke and held — real {'strength up' if hs else 'weakness down'}.")
            why_hi.append(f"Is week last week ka {'high' if hs else 'low'} {lv} toot ke hold hua — real move, {'rally mein strength' if hs else 'drop mein strength'}.")
    if key == "SENSEX":
        try:
            BR = load("breadth.json", {}) or {}
        except Exception:
            BR = {}
        bl, bt = BR.get("live") or {}, BR.get("tests") or {}
        for tf, kh, kl in (("daily", "daily_hi", "daily_lo"), ("weekly", "weekly_hi", "weekly_lo")):
            x, tk = (bl.get(kh), "d_hi" if tf == "daily" else "w_hi") if bl.get(kh) else (bl.get(kl), "d_lo" if tf == "daily" else "w_lo")
            if not x or x.get("avail", 0) < 7:
                continue
            hi_side = tk.endswith("hi")
            t_ = bt.get(tk) or {}
            ok = t_.get("verdict") == "Holds"
            what = "high" if hi_side else "low"
            dlabel = "this week" if tf == "weekly" else x["date"]
            if x["divergent"]:
                en = f"Breadth ({tf}): at Sensex's new {what} ({dlabel}, {f(x['level'])}) only {x['cnt']}/{x['avail']} heavyweights joined — divergence."
                hi = f"Breadth ({tf}): Sensex ke new {what} ({dlabel}, {f(x['level'])}) pe sirf {x['cnt']}/{x['avail']} heavyweights ne bhi new {what} banaya — divergence."
                if ok:
                    en += f" Such {what}s stayed the {'top' if hi_side else 'bottom'} {t_['div_held']}% of the time (vs {t_['conf_held']}% when confirmed)."
                    hi += f" Aise {what}s {t_['div_held']}% baar {'top' if hi_side else 'bottom'} bane (confirm hone par {t_['conf_held']}%)."
            else:
                en = f"Breadth ({tf}): at Sensex's new {what} ({dlabel}) {x['cnt']}/{x['avail']} heavyweights joined — confirmed."
                hi = f"Breadth ({tf}): Sensex ke new {what} ({dlabel}) pe {x['cnt']}/{x['avail']} heavyweights saath — confirmed."
            if not ok:
                en += " (Not proven on Indian data.)"
                hi += " (Proven nahi.)"
            why.append(en)
            why_hi.append(hi)
    _px = float(df.c.iloc[-1])
    a = next((x for x in (F.get("above") or []) if x["price"] > _px * 1.0005), None)
    b = next((x for x in (F.get("below") or []) if x["price"] < _px * 0.9995), None)
    yh, yl = (F.get("range1y") or {}).get("high"), (F.get("range1y") or {}).get("low")
    watch, watch_hi = [], []
    if side == "up":
        if a:
            watch.append(f"Target above (liquidity): {a['name']} {f(a['price'])}"); watch_hi.append(f"Upar target (liquidity): {a['name']} {f(a['price'])}")
        if yh and (not a or abs(yh - a["price"]) > 1):
            watch.append(f"Bigger target: 1-year high {f(yh)}"); watch_hi.append(f"Bada target: 1-year high {f(yh)}")
        if b:
            watch.append(f"First warning: {b['name']} {f(b['price'])} breaks"); watch_hi.append(f"First warning: {b['name']} {f(b['price'])} toota")
        watch.append(f"View changes: daily close below {f(R['eq'])} (equilibrium)"); watch_hi.append(f"View change: daily close {f(R['eq'])} (equilibrium) ke neeche")
    elif side == "down":
        if b:
            watch.append(f"Target below (liquidity): {b['name']} {f(b['price'])}"); watch_hi.append(f"Neeche target (liquidity): {b['name']} {f(b['price'])}")
        if yl and (not b or abs(yl - b["price"]) > 1):
            watch.append(f"Bigger target: 1-year low {f(yl)}"); watch_hi.append(f"Bada target: 1-year low {f(yl)}")
        if a:
            watch.append(f"First warning: {a['name']} {f(a['price'])} breaks"); watch_hi.append(f"First warning: {a['name']} {f(a['price'])} toota")
        watch.append(f"View changes: daily close above {f(R['eq'])} (equilibrium)"); watch_hi.append(f"View change: daily close {f(R['eq'])} (equilibrium) ke upar")
    else:
        watch = [f"Daily close above {f(R['high'])} (range high) = rally starts", f"Daily close below {f(R['low'])} (range low) = drop starts", "Until then: no edge in the middle of the range"]
        watch_hi = [f"Range high {f(R['high'])} ke upar daily close = rally start", f"Range low {f(R['low'])} ke neeche daily close = drop start", "Tab tak: range ke beech koi edge nahi"]
    return {"clarity": clarity(T, df, key), "verdict": v, "verdict_hi": vh, "tone": tone, "summary": sm_en, "summary_hi": sm_hi, "why": why, "why_hi": why_hi,
            "watch": watch, "watch_hi": watch_hi, "range": R, "flow": fl, "smt": s, "quarters": {"prev": q_prev, "cur": q_cur}}


def main():
    old = load("narrative.json", {}) or {}
    TS, tested = old.get("tests") or {}, old.get("tested")
    week_ago = (datetime.now(IST) - timedelta(days=7)).strftime("%Y-%m-%d")
    if not TS or (tested or "")[:10] < week_ago:
        try:
            TS, tested = tests(), now_ist()
            for k, t in TS.items():
                print(f"   test {k}: {t['verdict']} — {t['summary']}")
        except Exception as e:
            print(f"   tests failed: {e}")
    frames = {k: frame(k) for k in KEYS}
    frames = {k: d for k, d in frames.items() if d is not None and len(d) > 80}
    sm = smt(frames)
    T = (load("traps.json", {}) or {}).get("instruments") or {}
    H = (load("heavy.json", {}) or {}).get("today") or {}
    inst = {k: build(k, d, sm, T.get(k) or {}, H, TS) for k, d in frames.items()}
    save("narrative.json", {"generated": now_ist(), "tested": tested, "tests": TS, "instruments": inst})
    for k, s in inst.items():
        print(f"\n{NAME[k]}: {s['verdict_hi']}\n   {s['summary_hi']}")
        for w in s["why_hi"]:
            print(f"   • {w}")
        for w in s["watch_hi"]:
            print(f"   → {w}")


if __name__ == "__main__":
    main()
