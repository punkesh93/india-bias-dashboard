"""Pre-open (~08:45 IST): estimate the Sensex opening gap from GIFT Nifty, with meanings from the tested gap study.
The gap tells where we open, not where we go after the open: direction still comes after 10:15."""
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

import yfinance as yf

from common import check_latest_hl, hl_check_line, load, now_ist, save
from trap_alert import SITE, inr, send

# ---- US overnight context (added 2 Dec 2026; evidence in data/us_study.json) ----
VIX_SPIKE = 0.15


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
            out[key] = {"last": round(float(c.iloc[-1]), 2),
                        "chg": round(float(c.iloc[-1] / c.iloc[-2] - 1), 4),
                        "date": str(last_date)}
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
        lines.append(f"🇺🇸 US close{d_lbl}: " + " · ".join(parts))
        lines.append("Isse aaj ka opening gap samajh aata hai — open ke baad ki direction nahi.")
    if "vix" in us and us["vix"]["chg"] > VIX_SPIKE:
        lines.append(f"⚠️ US VIX (volatility index) {us['vix']['chg'] * 100:+.0f}% badha (context).")
        lines.append("Aise dinon mein Sensex ki range normal se ~+25% badi hoti hai (context).")
        lines.append("~36% din trend day hote hain vs ~26% normal (context); direction proven nahi.")
    return lines


_send_base = send


def _dt_add(text, mode):
    try:
        from daytype import add_to
        return add_to(text, mode)
    except Exception as e:
        print("day-type skipped:", e)
        return text


def _save_us(us):
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "us_overnight.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(us, f, indent=1)
    except Exception as e:
        print("us_overnight.json not saved:", e)


def _insert_lines(text, extra):
    lines = text.split("\n")
    idx = next((i for i in range(len(lines) - 1, -1, -1) if "Full map" in lines[i]), None)
    if idx is None:
        return text + "\n\n" + "\n".join(extra)
    while idx > 0 and lines[idx - 1].strip() == "":
        idx -= 1
    return "\n".join(lines[:idx] + [""] + extra + lines[idx:])


def send(text, *args, **kwargs):
    try:
        us = _us_overnight()
        _save_us(us)
        extra = _us_lines(us)
        if extra and isinstance(text, str):
            text = _insert_lines(text, extra)
        text = _dt_add(text, "preopen")
    except Exception as e:
        print("US context skipped:", e)
    return _send_base(text, *args, **kwargs)
# ---- end US overnight context ----

IST = timezone(timedelta(hours=5, minutes=30))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36", "Content-Type": "application/json"}
SENSEX_CANDS = ["INDIAINX:SENSEX1!", "INX:SENSEX1!", "INDIAINX:SX1!"]


def tv(tickers):
    body = json.dumps({"symbols": {"tickers": tickers, "query": {"types": []}}, "columns": ["close", "volume", "update_mode"]}).encode()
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


def main():
    now = datetime.now(IST)
    today, hm = now.strftime("%Y-%m-%d"), now.strftime("%H:%M")
    force = bool(os.environ.get("FORCE"))
    S = last_session("^BSESN", today, hm)
    N = last_session("^NSEI", today, hm)
    pc, ph, pl = float(S["Close"].iloc[-1]), float(S["High"].iloc[-1]), float(S["Low"].iloc[-1])
    hl_check = check_latest_hl("^BSESN", S.index[-1].strftime("%Y-%m-%d"), ph, pl)
    adr = float((S["High"] - S["Low"]).iloc[-14:].mean())
    try:
        q = tv(["NSEIX:NIFTY1!", "NSE:NIFTY1!"] + SENSEX_CANDS)
    except Exception as e:
        print(f"GIFT feed failed: {e}")
        return
    g = q.get("NSEIX:NIFTY1!")
    if not g or not g[0]:
        print("GIFT Nifty not available - nothing to report.")
        return
    fut = q.get("NSE:NIFTY1!")
    ref = float(fut[0]) if fut and fut[0] else float(N["Close"].iloc[-1])
    src = "GIFT Nifty vs NSE Nifty futures close" if fut and fut[0] else "GIFT Nifty vs Nifty spot close"
    gp = float(g[0]) / ref - 1
    gap = gp * pc
    est = pc + gap
    r = abs(gap) / adr if adr else 0
    size = "flat" if r < 0.2 else "small" if r < 0.5 else "big"
    loc = "above" if est > ph else "below" if est < pl else "inside"
    gs = next(((k, v) for k, v in q.items() if k in SENSEX_CANDS and v and v[0] and (v[1] or 0) > 0), None)

    st = ((load("gift_study.json", {}) or {}).get("indices") or {}).get("Sensex") or {}
    side = "up" if gap > 0 else "down"
    b = next((x for x in st.get("buckets", []) if x["size"] == size and x["side"] == side), None)
    word = "upar" if gap > 0 else "neeche"
    prev_date = f"{S.index[-1]:%d %b}"
    if size == "flat":
        head = f"Flat open ({gap:+,.0f} pts) — Sensex ~{inr(est)}"
        lines = [
            f"Gap (expected open vs {prev_date} official close) chhota hai.",
            f"Pichhla official session ({prev_date}): low {inr(pl)} · high {inr(ph)}.",
        ]
    else:
        head = f"Gap {side} {gap:+,.0f} pts ({size}) — Sensex open ~{inr(est)}"
        lines = []
        if b:
            lines.append(
                f"{'Small' if size == 'small' else 'Big'} gap: {prev_date} ka official close {inr(pc)} touch hona (NDOG gap fill) "
                f"{'aksar hota hai' if b['fill'] >= 50 else 'kam hota hai'} (~{b['fill']}% din, history)."
            )
            lines.append(
                f"History mein ~{b['kept_gap_side']}% din {prev_date} ke close ke {word} hi close hote hain (context)."
            )
    if loc != "inside":
        o = (st.get("outside") or {}).get("above high" if loc == "above" else "below low") or {}
        stay = 100 - o["back_inside"] if o.get("back_inside") is not None else None
        n_out = o.get("n")
        lvl_name = f"pichhla official high {inr(ph)}" if loc == "above" else f"pichhla official low {inr(pl)}"
        lines.append(f"Agar open {prev_date} ki official range ke {'upar' if loc == 'above' else 'neeche'} hua ({lvl_name}):")
        lines.append(
            f"History mein ~{stay}% din close range ke bahar hua (context{f', n={n_out}' if n_out else ''}; koi comparison test nahi)."
            if stay else "History mein aksar close range ke bahar hua (context; koi comparison test nahi)."
        )
    lines.append("First hour (09:15–10:15): 78% dinon mein din ka high ya low banta hai vs ~27% random (Proven).")
    lines.append("Open ke baad ki direction gap se proven nahi.")

    out = {"generated": now_ist(), "date": today, "source": src, "gift_nifty": round(float(g[0]), 1), "ref": round(ref, 1),
           "gap_pct": round(gp * 100, 2), "sensex_gap": round(gap), "est_open": round(est), "prev_close": round(pc, 2),
           "prev_high": round(ph, 2), "prev_low": round(pl, 2), "size": size, "open_loc": loc,
           "gift_sensex": {"symbol": gs[0], "price": gs[1][0], "volume": gs[1][1]} if gs else None,
           "head_hi": head, "lines_hi": lines}
    if hl_check:
        out["hl_check"] = hl_check
    save("preopen.json", out)
    print(f"source: {src} | GIFT {g[0]} vs ref {ref:.1f} → {gp * 100:+.2f}% | GIFT Sensex: {gs[0] + ' ' + str(gs[1][0]) if gs else 'not found / not trading'}")

    state = load("alert_state.json", {}) or {}
    if not force:
        if now.weekday() >= 5 or not ("08:00" <= hm <= "09:20"):
            print(f"Outside the pre-open window (08:00-09:20 IST weekdays, now {hm}) - nothing sent.")
            return
        if state.get("preopen") == today:
            print("Pre-open already sent today - nothing sent.")
            return
    L = [f"🌅 <b>Pre-open · Sensex</b> · {now:%d %b}", f"<b>{head}</b>", "", "Matlab:"] + [f"• {x}" for x in lines]
    hc_msg = hl_check_line(hl_check, inr)
    if hc_msg:
        L.append(hc_msg)
    if gs:
        L.append(f"GIFT Sensex: {inr(gs[1][0])}")
    L += ["", f'<a href="{SITE}">Full map</a> · <i>education only, not advice</i>']
    if send("\n".join(L)):
        state["preopen"] = today
        save("alert_state.json", state)


if __name__ == "__main__":
    main()
