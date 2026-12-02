"""Sensex heavyweights at 10:15: do the biggest Sensex stocks confirm the index or diverge (SMT)?
Lean shown only if a pattern passed on 2 years of hourly data (>=40 cases, |z|>=2, same side in both halves)."""
import math
from datetime import datetime, timedelta, timezone

import pandas as pd

from common import load, now_ist, save
from scanner import batch

IST = timezone(timedelta(hours=5, minutes=30))
HEAVY = ["RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "BHARTIARTL", "TCS", "LT", "ITC", "SBIN", "AXISBANK"]
CONDS = [
    ("breadth_strong", "8+ of 10 heavyweights green in the first hour", "8+ bade stocks ka pehla ghanta green",
     lambda r: r["green"] >= 0.8 * r["n"]),
    ("breadth_weak", "2 or fewer heavyweights green in the first hour", "Sirf 0-2 bade stocks green",
     lambda r: r["green"] <= 0.2 * r["n"]),
    ("breakouts_up", "3+ heavyweights held above yesterday's high (none below low)", "3+ bade stocks previous day ka high ke upar hold",
     lambda r: r["ups"] >= 3 and r["downs"] == 0),
    ("breakouts_down", "3+ heavyweights held below yesterday's low (none above high)", "3+ bade stocks previous day ka low ke neeche hold",
     lambda r: r["downs"] >= 3 and r["ups"] == 0),
    ("smt_high", "SMT: Sensex swept yesterday's high but 3 or fewer heavyweights did", "SMT: Sensex ne previous day ka high sweep kiya, par bade stocks ne nahi (3 ya kam)",
     lambda r: r["sx_sw_h"] and not r["sx_sw_l"] and r["h_conf"] <= 3),
    ("smt_low", "SMT: Sensex swept yesterday's low but 3 or fewer heavyweights did", "SMT: Sensex ne previous day ka low sweep kiya, par bade stocks ne nahi (3 ya kam)",
     lambda r: r["sx_sw_l"] and not r["sx_sw_h"] and r["l_conf"] <= 3),
]
LEAN_HI = {"Lean UP": "Lean UP ⬆️", "Lean DOWN": "Lean DOWN ⬇️", "No clear edge": "No clear edge ↔️"}


def feats(g, pg):
    f, pdh, pdl = g.iloc[0], pg["h"].max(), pg["l"].min()
    return {"green": bool(f["c"] > f["o"]), "up": bool(f["c"] > pdh), "down": bool(f["c"] < pdl),
            "sw_h": bool(f["h"] > pdh), "sw_l": bool(f["l"] < pdl)}


def history():
    data = batch([s + ".NS" for s in HEAVY] + ["^BSESN"], "730d", "1h")
    if "^BSESN" not in data:
        return pd.DataFrame()
    by_day = lambda df: {k: g for k, g in df.groupby(df.index.date) if len(g) >= 5}
    S = by_day(data["^BSESN"])
    stocks = {s: by_day(data[s + ".NS"]) for s in HEAVY if s + ".NS" in data}
    days, rows = sorted(S), []
    for i in range(1, len(days)):
        d, p = days[i], days[i - 1]
        fs = feats(S[d], S[p])
        st = [feats(stocks[s][d], stocks[s][p]) for s in stocks if d in stocks[s] and p in stocks[s]]
        if len(st) < 7:
            continue
        rows.append({"date": d, "up_close": bool(S[d]["c"].iloc[-1] > S[d]["c"].iloc[0]), "n": len(st),
                     "green": sum(x["green"] for x in st), "ups": sum(x["up"] for x in st), "downs": sum(x["down"] for x in st),
                     "h_conf": sum(x["sw_h"] for x in st), "l_conf": sum(x["sw_l"] for x in st),
                     "sx_sw_h": fs["sw_h"], "sx_sw_l": fs["sw_l"]})
    return pd.DataFrame(rows)


def run_tests(df):
    out = []
    for cid, title, title_hi, fn in CONDS:
        g = df[df.apply(fn, axis=1)].sort_values("date") if len(df) else df
        n = len(g)
        if n < 10:
            out.append({"id": cid, "title": title, "title_hi": title_hi, "n": n, "p_up": None, "z": 0, "bias": "No clear edge",
                        "summary": f"only {n} cases"})
            continue
        p = g["up_close"].mean()
        z = (p - 0.5) / math.sqrt(0.25 / n)
        half = n // 2
        p1, p2 = g["up_close"].iloc[:half].mean(), g["up_close"].iloc[half:].mean()
        edge = n >= 40 and abs(z) >= 2 and (p1 - 0.5) * (p2 - 0.5) > 0
        out.append({"id": cid, "title": title, "title_hi": title_hi, "n": int(n), "p_up": int(round(100 * p)), "z": round(z, 1),
                    "halves": [int(round(100 * p1)), int(round(100 * p2))],
                    "bias": ("Lean UP" if p > 0.5 else "Lean DOWN") if edge else "No clear edge",
                    "summary": f"{int(round(100 * p))}% of {n} days closed above the 10:15 price (z {z:+.1f}, halves {int(round(100 * p1))}%/{int(round(100 * p2))}%)"})
    return out


def today_row():
    sc = load("scan.json", {}) or {}
    rows = {r["sym"]: r.get("daily") or {} for r in sc.get("rows", [])}
    hs = [(s, rows[s]) for s in HEAVY if s in rows and rows[s].get("fh_open") is not None]
    if not hs:
        return None, []
    date = hs[0][1].get("date")
    show, agg = [], {"green": 0, "ups": 0, "downs": 0, "h_conf": 0, "l_conf": 0}
    for s, d in hs:
        green = d["fh_close"] > d["fh_open"]
        k, side = d.get("kind"), d.get("side")
        up, down = k == "held" and side == "PDH", k == "held" and side == "PDL"
        sw_h, sw_l = side == "PDH" or k == "both", side == "PDL" or k == "both"
        agg["green"] += green; agg["ups"] += up; agg["downs"] += down; agg["h_conf"] += sw_h; agg["l_conf"] += sw_l
        sit = {"rejection": f"Trap at {'yesterday high' if side == 'PDH' else 'yesterday low'}",
               "held": f"Held {'above yesterday high' if side == 'PDH' else 'below yesterday low'}",
               "both": "Swept both sides", "inside": "Inside yesterday's range"}.get(k, "Pending")
        show.append({"sym": s, "green": bool(green), "sit": sit, "move": d.get("move")})
    sx = (((load("traps.json", {}) or {}).get("instruments") or {}).get("SENSEX") or {}).get("daily") or {}
    sk, ss = sx.get("kind"), sx.get("side")
    row = {"date": date, "n": len(hs), **agg, "sx_sw_h": ss == "PDH" or sk == "both", "sx_sw_l": ss == "PDL" or sk == "both"}
    return row, show


def main():
    old = load("heavy.json", {}) or {}
    tests = old.get("tests")
    week_ago = (datetime.now(IST) - timedelta(days=7)).strftime("%Y-%m-%d")
    if not tests or (old.get("tested") or "")[:10] < week_ago:
        df = history()
        tests = run_tests(df)
        tested = now_ist()
        print(f"heavyweights tested on {len(df)} sessions:")
        for t in tests:
            print(f"   {t['title']:66} n={t['n']:>3}  {t.get('summary', '')}  -> {t['bias']}")
    else:
        tested = old.get("tested")
    row, show = today_row()
    lean, why, why_hi = "No clear edge", "No tested heavyweight pattern with an edge fired today.", "Aaj koi tested heavyweight pattern edge wala nahi bana."
    if row:
        fired = [(c, t) for (cid, title, title_hi, fn), t in zip(CONDS, tests) for c in [cid] if fn(row)]
        edged = [t for _, t in fired if t["bias"] != "No clear edge"]
        sides = {t["bias"] for t in edged}
        if len(sides) == 1:
            lean = sides.pop()
            why = "; ".join(f"{t['title']}: {t['summary']}" for t in edged)
            why_hi = "; ".join(f"{t['title_hi']} — {t['p_up']}% din upar close ({t['n']} din)" for t in edged)
        elif fired:
            why = "Fired today (no edge): " + "; ".join(t["title"] for _, t in fired)
            why_hi = "Aaj bana (edge nahi): " + "; ".join(t["title_hi"] for _, t in fired)
    today = {"date": row["date"], "n": row["n"], "green": row["green"], "up": row["ups"], "down": row["downs"], "h_conf": row["h_conf"], "l_conf": row["l_conf"], "sx_sw_h": row["sx_sw_h"], "sx_sw_l": row["sx_sw_l"], "rows": show} if row else {}
    save("heavy.json", {"generated": now_ist(), "tested": tested, "list": HEAVY, "tests": tests, "today": today,
                        "lean": lean, "lean_hi": LEAN_HI[lean], "lean_why": why, "lean_why_hi": why_hi})
    if row:
        print(f"heavyweights today ({row['date']}): {row['green']}/{row['n']} green, {row['ups']} held up, {row['downs']} held down -> {lean}")


if __name__ == "__main__":
    main()
