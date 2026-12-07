"""Market phase (AMD) for Sensex/Nifty/Bank Nifty + Sensex bias after 10:15.
AMD is mapped only onto proven behaviour: first-hour sweep + rejection (manipulation), back inside (distribution),
held break (expansion). Bias says Lean UP/DOWN only with >=40 cases, |z|>=2 and the same side in both halves."""
import math
import re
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
LABEL_HI = {"trap_pdh": "Previous day ka high pe trap 🪤 (upar sweep, wapas andar close)",
            "trap_pdl": "Previous day ka low pe trap 🪤 (neeche sweep, wapas andar close)",
            "held_up": "Previous day ka high ke upar breakout hold ⬆️",
            "held_down": "Previous day ka low ke neeche breakdown hold ⬇️",
            "inside_up": "Previous day ki range ke andar, pehla ghanta green",
            "inside_down": "Previous day ki range ke andar, pehla ghanta red"}
BIAS_HI = {"Lean UP": "Lean UP ⬆️", "Lean DOWN": "Lean DOWN ⬇️", "No clear edge": "No clear edge ↔️"}


def f(x):
    if x is None:
        return "-"
    s = f"{abs(x):.0f}"
    if len(s) > 3:
        s = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3]) + "," + s[-3:]
    return ("-" if x < 0 else "") + s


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
            fr, rest = g.iloc[0], g.iloc[1:]
            st = classify(fr["o"], fr["h"], fr["l"], fr["c"], prev["h"].max(), prev["l"].min())
            close = g["c"].iloc[-1]
            rows.append({"date": k, "state": st, "up": bool(close > fr["c"]), "mv": (close / fr["c"] - 1) * 100,
                         "hi": (rest["h"].max() / fr["c"] - 1) * 100, "lo": (rest["l"].min() / fr["c"] - 1) * 100})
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


def sensex_today(tbl, T):
    d = ((T.get("instruments") or {}).get("SENSEX") or {}).get("daily") or {}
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


def amd(x, S, weekly=False):
    if not x:
        return None
    hi_k, lo_k = ("pwh", "pwl") if weekly else ("pdh", "pdl")
    hi, lo = x.get(hi_k), x.get(lo_k)
    k, side = x.get("kind"), x.get("side")
    up_side = side in ("PDH", "PWH")
    lvl = hi if up_side else lo
    rej, brk = (S.get("weekly_rej", "61%"), S.get("weekly_brk", "33%")) if weekly else (S.get("daily_rej", "71%"), S.get("daily_brk", "26%"))
    who, who_hi = ("the week's first day", "Week ke pehle din") if weekly else ("the first hour", "Pehle ghante")
    rng_hi = "last week ki range" if weekly else "previous day ki range"
    unit, unit_hi = ("week", "hafte") if weekly else ("day", "din")
    o = {"levels": {"above": hi, "below": lo}, "skip_m": False}
    if k in (None, "pending"):
        o.update(phase="Accumulation", step=1, title="Accumulation — waiting for the sweep", title_hi="Accumulation — sweep ka intezaar",
                 line=f"Range {f(lo)}–{f(hi)}. Whichever side {who} sweeps and rejects is the manipulation.",
                 line_hi=f"Range {f(lo)}–{f(hi)}. {who_hi} mein jo side sweep hoke wapas andar aaye, wahi manipulation.")
    elif k == "inside":
        o.update(phase="Accumulation", step=1, title="Accumulation — no manipulation yet", title_hi="Accumulation — abhi manipulation nahi",
                 line=f"{who.capitalize()} stayed inside {f(lo)}–{f(hi)}. Liquidity rests on both sides; no trap so far.",
                 line_hi=f"{who_hi} {rng_hi} ({f(lo)}–{f(hi)}) ke andar rahe. Liquidity dono side — abhi tak trap nahi.")
    elif k == "rejection":
        o.update(phase="Distribution", step=3, swept=lvl,
                 title=f"Manipulation done ({'buy-side' if up_side else 'sell-side'} sweep) → Distribution",
                 title_hi=f"Manipulation ✓ ({'upar' if up_side else 'neeche'} ke stop-loss liye) → Distribution",
                 line=f"{who.capitalize()} ran {'above' if up_side else 'below'} {f(lvl)} and closed back inside. Historically the {unit} closed back inside {rej} of the time.",
                 line_hi=f"{who_hi} ne {f(lvl)} ke {'upar' if up_side else 'neeche'} sweep karke wapas andar close kiya. Historically {rej} {unit_hi} range ke andar close.")
    elif k == "held":
        o.update(phase="Expansion", step=3, skip_m=True,
                 title=f"No trap — real breakout {'up' if up_side else 'down'}", title_hi=f"Trap nahi — asli breakout {'upar ⬆️' if up_side else 'neeche ⬇️'}",
                 line=f"{who.capitalize()} broke {f(lvl)} and held. Continuation is more common: only {brk} of such {unit}s closed back inside.",
                 line_hi=f"{who_hi} ne {f(lvl)} toda aur hold kiya. Sirf {brk} aise {unit_hi} wapas andar close — continuation zyada common.")
    else:
        o.update(phase="Manipulation", step=2, title="Two-sided sweep — volatile", title_hi="Dono side sweep — volatile",
                 line=f"{who.capitalize()} took both {f(hi)} and {f(lo)}. Direction unclear.",
                 line_hi=f"{who_hi} ne {f(hi)} aur {f(lo)} dono tode. Direction clear nahi.")
    done = x.get("complete") if not weekly else None
    if x.get("side") and x.get("back_inside") is not None and (done or weekly):
        o["result"] = ("range ke andar ✓" if x["back_inside"] else "range ke bahar ✗")
    return o


def main():
    T = load("traps.json", {}) or {}
    S = T.get("stats") or {}
    df = history()
    tbl = table(df)
    phases = {}
    for key, I in (T.get("instruments") or {}).items():
        phases[key] = {"daily": amd(I.get("daily"), S), "weekly": amd(I.get("weekly"), S, weekly=True)}
    out = {"generated": now_ist(), "index": "SENSEX", "sample": f"{len(df)} sessions (2 years, hourly)",
           "base_up": int(round(100 * df["up"].mean())), "today": sensex_today(tbl, T), "next": preopen(),
           "table": tbl, "amd": phases}
    # ---- WATCH signals: frozen 2026-11-28 from the in-sample near-misses; judged only on live data from now on ----
    WATCH = {
        "w_smt_high": ("DOWN", "SMT at yesterday's high (Sensex swept it, 3 or fewer heavyweights did)", "SMT: Sensex ne previous day ka high sweep kiya, bade stocks ne nahi", 66, 29),
        "w_heavy_down": ("DOWN", "3+ heavyweights held below yesterday's low", "3+ bade stocks previous day ka low ke neeche hold", 59, 116),
        "w_trap_high": ("DOWN", "Sensex trap at yesterday's high", "Sensex: previous day ka high pe trap", 58, 97),
        "w_break_down": ("DOWN", "Sensex breakdown below yesterday's low held", "Sensex: previous day ka low ke neeche breakdown hold", 57, 159),
        "w_heavy_up": ("UP", "3+ heavyweights held above yesterday's high", "3+ bade stocks previous day ka high ke upar hold", 57, 135),
    }
    t = out["today"]
    ht = (load("heavy.json", {}) or {}).get("today") or {}
    fired = []
    if t.get("phase") in ("after-first-hour", "closed"):
        if t.get("state") == "trap_pdh":
            fired.append("w_trap_high")
        if t.get("state") == "held_down":
            fired.append("w_break_down")
        if ht.get("date") == t.get("date") and ht.get("n"):
            if ht.get("down", 0) >= 3 and ht.get("up", 0) == 0:
                fired.append("w_heavy_down")
            if ht.get("up", 0) >= 3 and ht.get("down", 0) == 0:
                fired.append("w_heavy_up")
            if ht.get("sx_sw_h") and not ht.get("sx_sw_l") and ht.get("h_conf", 99) <= 3:
                fired.append("w_smt_high")
    out["watch_ids"] = fired
    out["watch"] = [{"id": w, "dir": WATCH[w][0], "title": WATCH[w][1], "title_hi": WATCH[w][2], "hist_pct": WATCH[w][3], "hist_n": WATCH[w][4]} for w in fired]
    out["watch_frozen"] = "2026-11-28"
    log = load("bias_log.json", {}) or {}
    ent = {e["date"]: e for e in log.get("entries", [])}
    t = out["today"]
    if t.get("phase") == "closed" and t.get("outcome"):
        ent[t["date"]] = {"date": t["date"], "state": t["state"], "bias": t["bias"], "watch": out.get("watch_ids", []), "fh_close": t.get("fh_close"),
                          "close": t.get("close"), "outcome": t["outcome"]}
    entries = sorted(ent.values(), key=lambda e: e["date"])
    save("bias_log.json", {"since": log.get("since") or now_ist()[:10], "entries": entries})
    live = {}
    for e in entries:
        s = live.setdefault(e["state"], {"n": 0, "down": 0})
        s["n"] += 1
        s["down"] += e["outcome"] == "DOWN"
    out["live"] = {k: {"n": v["n"], "down": v["down"], "label": LABEL[k], "label_hi": LABEL_HI[k]} for k, v in live.items()}
    wl = {}
    for e in entries:
        for w in e.get("watch", []):
            s = wl.setdefault(w, {"n": 0, "hit": 0})
            s["n"] += 1
            s["hit"] += e["outcome"] == WATCH.get(w, ("?",))[0]
    out["watch_live"] = wl
    out["live_since"] = log.get("since") or now_ist()[:10]
    print(f"Live bias log: {len(entries)} days tracked since {out['live_since']}")
    save("direction.json", out)
    print(f"Sensex bias table ({out['sample']}; all days: {out['base_up']}% closed above the 10:15 price)")
    for st, r in sorted(tbl.items(), key=lambda kv: -kv[1]["n"]):
        print(f"   {r['label']:58} n={r['n']:>3}  up {r['p_up']:>3}%  z {r['z']:+.1f}  halves {r['halves']}  -> {r['bias']}")
    for key, p in phases.items():
        print(f"{key:9} daily: {(p['daily'] or {}).get('title', '-')}  |  weekly: {(p['weekly'] or {}).get('title', '-')}")
    t = out["today"]
    print(f"Sensex today ({t.get('date')}, {t['phase']}): {t.get('label', '-')} -> {t.get('bias', '-')}")
    print(f"Next session range estimate (close ~65% inside; whole day ~40%): low > {out['next']['low70']:,}  high < {out['next']['high70']:,}")


if __name__ == "__main__":
    main()
