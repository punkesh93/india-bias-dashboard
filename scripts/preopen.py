"""Pre-open (~08:45 IST): estimate the Sensex opening gap from GIFT Nifty."""
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

import yfinance as yf

from common import DATA, check_latest_hl, load, now_ist, save
from trap_alert import SITE, inr, send as _send_base

VIX_SPIKE = 0.15
STALE_SECONDS = 20 * 60
IST = timezone(timedelta(hours=5, minutes=30))
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
    "Content-Type": "application/json",
}
SENSEX_CANDS = ["INDIAINX:SENSEX1!", "INX:SENSEX1!", "INDIAINX:SX1!"]


def _us_overnight():
    out = {}
    for key, t in (("spx", "^GSPC"), ("ndx", "^IXIC"), ("vix", "^VIX")):
        try:
            h = yf.Ticker(t).history(period="10d", auto_adjust=False)
            c = h["Close"].dropna()
            if len(c) < 2:
                continue
            last_date = c.index[-1].date()
            if (datetime.now(timezone.utc).date() - last_date).days > 4:
                continue
            out[key] = {
                "last": round(float(c.iloc[-1]), 2),
                "chg": round(float(c.iloc[-1] / c.iloc[-2] - 1), 4),
                "date": str(last_date),
            }
        except Exception as e:
            print("US data failed", t, e)
    return out


def _d(s):
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").strftime("%d %b")
    except Exception:
        return str(s or "")


def _us_lines(us):
    lines = []
    parts = []
    us_date = next((us[k]["date"] for k in ("spx", "ndx", "vix") if k in us and us[k].get("date")), "")
    if "spx" in us:
        parts.append(f"S&P {us['spx']['chg'] * 100:+.1f}%")
    if "ndx" in us:
        parts.append(f"Nasdaq {us['ndx']['chg'] * 100:+.1f}%")
    if "vix" in us:
        parts.append(f"VIX {us['vix']['last']:.1f} ({us['vix']['chg'] * 100:+.0f}%)")
    if parts:
        d_lbl = f" ({_d(us_date)})" if us_date else ""
        lines.append(f"US close{d_lbl}: " + ", ".join(parts) + ".")
        lines.append("This explains the gap, not what happens after the open.")
    return lines


def _save_us(us):
    try:
        p = os.path.join(DATA, "us_overnight.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(us, f, indent=1)
    except Exception as e:
        print("us_overnight.json not saved:", e)


def send(text, *args, **kwargs):
    return _send_base(text, *args, **kwargs)


def tv(tickers):
    body = json.dumps({
        "symbols": {"tickers": tickers, "query": {"types": []}},
        "columns": ["close", "volume", "update_mode", "last_bar_update_time"],
    }).encode()
    req = urllib.request.Request("https://scanner.tradingview.com/global/scan", data=body, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        d = json.loads(r.read().decode())
    return {x["s"]: x["d"] for x in d.get("data", [])}


def last_session(t, today, hm):
    h = yf.Ticker(t).history(period="1mo")
    h = h[h["High"] > h["Low"]]
    if hm < "09:15":
        h = h[h.index.strftime("%Y-%m-%d") < today]
    return h


def _update_log(S, today, est_val=None):
    log_path = os.path.join(DATA, "preopen_log.json")
    try:
        with open(log_path, encoding="utf-8") as f:
            log = json.load(f)
    except Exception:
        log = []
    if not isinstance(log, list):
        log = []

    date_map = {idx.strftime("%Y-%m-%d"): row for idx, row in S.iterrows()}
    for entry in log:
        d_str = entry.get("date")
        if not d_str or d_str >= today:
            continue
        if entry.get("actual_open") is None and d_str in date_map:
            actual = round(float(date_map[d_str]["Open"]))
            entry["actual_open"] = actual
            if entry.get("estimate") is not None:
                entry["error"] = round(entry["estimate"] - actual)

    completed = [x for x in log if x.get("date", "") < today and x.get("error") is not None]
    check_line = None
    if completed:
        recent = completed[-5:]
        avg_err = round(sum(abs(x["error"]) for x in recent) / len(recent))
        last_err = recent[-1]["error"]
        lbl = "last 5 estimates" if len(recent) == 5 else f"last {len(recent)} estimates"
        check_line = f"Estimate check: {lbl} were off by an average of {inr(avg_err)} pts (yesterday: {last_err:+d} pts)."

    if est_val is not None:
        existing = next((x for x in log if x.get("date") == today), None)
        if existing:
            existing["estimate"] = round(est_val)
        else:
            log.append({"date": today, "estimate": round(est_val), "actual_open": None, "error": None})

    try:
        with open(log_path, "w", encoding="utf-8") as f:
            json.dump(log, f, indent=1)
    except Exception as e:
        print("preopen_log.json not saved:", e)

    return check_line


def _is_stale(g, now_ts):
    if not g or len(g) < 4 or g[0] is None:
        return True
    try:
        q_ts = float(g[3])
    except (TypeError, ValueError):
        return True
    return (now_ts - q_ts) > STALE_SECONDS


def main():
    now = datetime.now(IST)
    today, hm = now.strftime("%Y-%m-%d"), now.strftime("%H:%M")
    force = bool(os.environ.get("FORCE"))
    S = last_session("^BSESN", today, hm)
    N = last_session("^NSEI", today, hm)
    pc, ph, pl = float(S["Close"].iloc[-1]), float(S["High"].iloc[-1]), float(S["Low"].iloc[-1])
    hl_check = check_latest_hl("^BSESN", S.index[-1].strftime("%Y-%m-%d"), ph, pl)
    adr = float((S["High"] - S["Low"]).iloc[-20:].mean())
    prev_date = f"{S.index[-1]:%d %b}"
    wk = os.environ.get("WORKER_KEY")
    if wk:
        try:
            base = "https://market-pulse.punkesh93.workers.dev"
            q_ = json.loads(urllib.request.urlopen(urllib.request.Request(f"{base}/quote?key={wk}", headers=UA), timeout=20).read().decode())
            sx = ((q_.get("live") or {}).get("idx") or {}).get("SENSEX") or {}
            b_ = json.loads(urllib.request.urlopen(urllib.request.Request(f"{base}/bars?date={today}&days=4&key={wk}", headers=UA), timeout=60).read().decode()).get("bars", [])
            days_ = {}
            for t_, o_, h_, l_, c_ in b_:
                d_ = datetime.fromtimestamp(t_, IST).strftime("%Y-%m-%d")
                if d_ < today: days_.setdefault(d_, []).append((h_, l_))
            if days_ and sx.get("prevClose"):
                ld = max(days_); ph = max(x[0] for x in days_[ld]); pl = min(x[1] for x in days_[ld]); pc = float(sx["prevClose"])
                prev_date = datetime.strptime(ld, "%Y-%m-%d").strftime("%d %b")
                print("yesterday from Worker:", ld, pc, ph, pl)
        except Exception as e:
            print("Worker yesterday unavailable:", e)

    q = {}
    try:
        q = tv(["NSEIX:NIFTY1!", "NSE:NIFTY1!"] + SENSEX_CANDS)
    except Exception as e:
        print(f"GIFT feed failed: {e}")

    g = q.get("NSEIX:NIFTY1!")
    stale = _is_stale(g, now.timestamp())

    us = _us_overnight()
    if us:
        _save_us(us)

    measured = []
    if stale:
        check_line = _update_log(S, today, est_val=None)
        est = None
        gap = None
        gap_size = None
    else:
        fut = q.get("NSE:NIFTY1!")
        ref = float(fut[0]) if fut and fut[0] else float(N["Close"].iloc[-1])
        src = "GIFT Nifty vs NSE Nifty futures close" if fut and fut[0] else "GIFT Nifty vs Nifty spot close"
        gp = float(g[0]) / ref - 1
        gap = gp * pc
        est = pc + gap
        r = abs(gap) / adr if adr else 0
        gap_size = "small" if r < 0.2 else "medium" if r <= 0.5 else "large"
        study_size = "flat" if r < 0.2 else "small" if r <= 0.5 else "big"
        loc = "above" if est > ph else "below" if est < pl else "inside"
        gs = next(((k, v) for k, v in q.items() if k in SENSEX_CANDS and v and v[0] and (v[1] or 0) > 0), None)

        st = ((load("gift_study.json", {}) or {}).get("indices") or {}).get("Sensex") or {}
        gap_ctrl = (((load("traps.json", {}) or {}).get("stats") or {}).get("gaps") or {}).get("SENSEX", {}).get("control", 45)
        side = "up" if gap >= 0 else "down"
        b = next((x for x in st.get("buckets", []) if x["size"] == study_size and x["side"] == side), None)

        if b:
            meaning = "Price often revisits the prior close." if b["fill"] >= 50 else "Price often stays away from the prior close."
            measured.append(
                f"Measured: {gap_size} gap {side} touches the prior close ({inr(pc)}) in {b['fill']} of 100 days; usual {gap_ctrl}. {meaning}"
            )
        measured.append(
            "Measured: the first hour (09:15-10:15 IST) sets the day's high or low in 78 of 100 days; usual 27. Most sessions print one extreme in the opening hour."
        )

        # Keep existing data/preopen.json schema intact for the dashboard
        head = f"Gap {side} {gap:+,.0f} pts ({gap_size}) — Sensex open ~{inr(est)}"
        out = {
            "generated": now_ist(),
            "date": today,
            "source": src,
            "gift_nifty": round(float(g[0]), 1),
            "ref": round(ref, 1),
            "gap_pct": round(gp * 100, 2),
            "sensex_gap": round(gap),
            "est_open": round(est),
            "prev_close": round(pc, 2),
            "prev_high": round(ph, 2),
            "prev_low": round(pl, 2),
            "size": study_size,
            "open_loc": loc,
            "gift_sensex": {"symbol": gs[0], "price": gs[1][0], "volume": gs[1][1]} if gs else None,
            "head_hi": head,
            "lines_hi": list(measured),
        }
        if hl_check:
            out["hl_check"] = hl_check
        save("preopen.json", out)
        print(f"source: {src} | GIFT {g[0]} vs ref {ref:.1f} -> {gp * 100:+.2f}% | est {round(est)}")
        check_line = _update_log(S, today, est_val=round(est))

    if "vix" in us and us["vix"]["chg"] > VIX_SPIKE:
        measured.append(
            "Measured: after a US VIX spike, 36 of 100 days are trend days; usual 26. Expect a larger range today."
        )

    try:
        from daytype import flags
        for dt_line in flags("preopen"):
            if len(measured) < 3:
                measured.append(dt_line)
    except Exception as e:
        print("day-type skipped:", e)
    measured = measured[:3]

    state = load("alert_state.json", {}) or {}
    if not force:
        if now.weekday() >= 5 or not ("08:00" <= hm <= "09:20"):
            print(f"Outside the pre-open window (08:00-09:20 IST weekdays, now {hm}) - nothing sent.")
            return
        if state.get("preopen") == today:
            print("Pre-open already sent today - nothing sent.")
            return

    L = [f"🌅 <b>Sensex pre-open · {now:%d %b}</b>", ""]
    if stale:
        L.append("Estimate not reliable today: the overnight quote is stale.")
    else:
        side_word = "up" if gap >= 0 else "down"
        L.append(f"Estimated open: about {inr(est)} (gap {side_word} {inr(abs(round(gap)))} pts from the official close {inr(pc)}).")
        L.append(f"Gap size: {gap_size} ({r:.2f}x the 20-day average range).")
    L.append(f"Yesterday ({prev_date}): range {inr(pl)} - {inr(ph)}, official close {inr(pc)}.")
    if check_line:
        L.append(check_line)

    if measured:
        L.append("")
        L.extend(measured)

    us_lines = _us_lines(us)
    if us_lines:
        L.append("")
        L.extend(us_lines)

    L.extend(["", f'<a href="{SITE}">Full map</a> · <i>education only, not advice</i>'])

    if send("\n".join(L)):
        state["preopen"] = today
        save("alert_state.json", state)


if __name__ == "__main__":
    main()
