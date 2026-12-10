"""Morning brief at ~10:45, Zen style: Sensex phase, gap, bias and range; watch signals only if fired."""
import html
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from common import hl_check_line, load, save

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
SITE = os.environ.get("SITE_URL", "https://punkesh93.github.io/india-bias-dashboard/")
IST = timezone(timedelta(hours=5, minutes=30))
NAMES = {"SENSEX": "Sensex", "NIFTY": "Nifty 50", "BANKNIFTY": "Bank Nifty"}


def inr(x, d=0):
    if x is None:
        return "-"
    s = f"{abs(x):.{d}f}"
    i, _, f = s.partition(".")
    if len(i) > 3:
        i = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", i[:-3]) + "," + i[-3:]
    return ("-" if x < 0 else "") + i + ("." + f if f else "")


def px(prices, key):
    rows = ((prices.get("series") or {}).get(key) or {}).get("rows", [])
    if len(rows) < 2:
        return None, None
    return rows[-1]["c"], (rows[-1]["c"] / rows[-2]["c"] - 1) * 100


def _send_raw(text):
    if os.environ.get("DRY_RUN"):
        print(text)
        return
    if not TOKEN or not CHAT:
        print("Telegram secrets not set - skipping.")
        return
    data = urllib.parse.urlencode({"chat_id": CHAT, "text": text, "parse_mode": "HTML", "disable_web_page_preview": "true"}).encode()
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{TOKEN}/sendMessage", data=data, timeout=30) as r:
            res = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="ignore")
        res = json.loads(body) if body.startswith("{") else {"ok": False, "description": body}
    print("Telegram:", "sent" if res.get("ok") else res)
    return bool(res.get("ok"))


def _d(s):
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").strftime("%d %b")
    except Exception:
        return str(s or "")


def phase_line(d, S):
    k, up = d.get("kind"), d.get("side") == "PDH"
    if k == "rejection":
        return (
            f"🪤 Trap: first hour mein price pichhle official session ke {'high' if up else 'low'} {inr(d.get('level'))} ke {'upar' if up else 'neeche'} gaya, phir wapas range ke andar aa gaya.\n"
            f"📚 History (Proven): aise din {S.get('daily_rej', '71%')} baar close range ke andar hua, vs {S.get('daily_brk', '26%')} jab break tika raha. Ye close ki jagah hai, trade result nahi."
        )
    if k == "held":
        return (
            f"{'⬆️ Upar ka break' if up else '⬇️ Neeche ka break'}: first hour mein price pichhle official session ke {'high' if up else 'low'} {inr(d.get('level'))} ke {'upar' if up else 'neeche'} gaya aur bahar tika raha.\n"
            f"📚 History (Proven): aise din sirf {S.get('daily_brk', '26%')} baar close wapas range ke andar hua, vs {S.get('daily_rej', '71%')} trap dinon mein."
        )
    if k == "both":
        return "↔️ Dono side sweep: first hour mein pichhle official session ke high aur low dono taraf liquidity sweep hui."
    if k == "inside":
        return (
            f"📦 Range ke andar: first hour (09:15–10:15) pichhle official session ki range "
            f"(low {inr(d.get('pdl'))} · high {inr(d.get('pdh'))}) ke andar hi raha."
        )
    return "First hour (09:15–10:15) abhi complete nahi hua."


def gap_line(d, S, key):
    if not d.get("gap_adr") or d["gap_adr"] < 0.2:
        return None
    gs = (S.get("gaps") or {}).get(key) or {}
    g_pts = f"{'+' if d['gap'] > 0 else '-'}{inr(abs(d['gap']))} pts"
    if d.get("gap_filled"):
        return f"Opening gap {g_pts} bhar gaya ✓ (price pichhle official close {inr(d['prev_close'])} tak wapas aaya)"
    extra = f"\n📚 History (chhota real edge — Proven): {gs['fill']}% din same day touch hota hai vs {gs['control']}% normal." if gs else ""
    return f"Opening gap {g_pts} abhi bharna baaki hai (pichhla official close {inr(d['prev_close'])})" + extra



def main():
    T = (load("traps.json", {}) or {})
    I, S = T.get("instruments") or {}, T.get("stats") or {}
    N = (load("narrative.json", {}) or {}).get("instruments") or {}
    Dj = load("direction.json", {}) or {}
    today = datetime.now(IST).strftime("%Y-%m-%d")
    force = bool(os.environ.get("FORCE"))
    d = (I.get("SENSEX") or {}).get("daily") or {}
    state = load("alert_state.json", {}) or {}
    hm = datetime.now(IST).strftime("%H:%M")
    if not force:
        if not ("10:20" <= hm <= "14:00"):
            print(f"Outside the morning window (10:20-14:00 IST, now {hm}) - nothing sent.")
            return
        if state.get("morning") == today:
            print("Morning alert already sent today - nothing sent.")
            return
    if (d.get("date") != today or d.get("kind") in (None, "pending")) and not force:
        print("No completed first hour for today - nothing sent.")
        return
    L = [f"☀️ <b>Sensex</b> · {_d(d.get('date', today))} · 10:15"]
    st = N.get("SENSEX") or {}
    if st.get("verdict_hi"):
        L.append(f"Bada trend: {st['verdict_hi']}")
    cl = st.get("clarity") or {}
    if cl.get("head_hi"):
        if cl.get("state") == "wait":
            fh_loc = "andar raha" if d.get("kind") == "inside" else "bahar gaya"
            L.insert(1, f"🧭 First hour (09:15–10:15): range {inr(d.get('fh_low'))} – {inr(d.get('fh_high'))} (pichhle official session {inr(d.get('pdl'))} – {inr(d.get('pdh'))} ke {fh_loc})")
        else:
            L.insert(1, f"🧭 <b>{cl['head_hi']}</b> — {cl.get('why_hi', '')}")
    L += ["", phase_line(d, S)]
    hc_msg = hl_check_line(d.get("hl_check"), inr)
    if hc_msg:
        L.append(hc_msg)
    g = gap_line(d, S, "SENSEX")
    if g:
        L.append(g)
    rs = load("range_stats.json", {}) or {}
    rc = (rs.get("rest_of_day") or {}).get("close_in_range_pct", 65)
    dt = Dj.get("today") or {}
    if dt.get("date") == d.get("date") and dt.get("bias_hi"):
        L.append(f"Bias (direction): {dt['bias_hi']} (direction proven nahi)")
        L.append(f"Baaki din ka andaza: {inr(dt.get('lo70'))} – {inr(dt.get('hi70'))} "
                 f"(estimate: close ~{rc}% din is range ke andar raha; high/low aksar bahar jaata hai)")
        for w in Dj.get("watch") or []:
            L.append(f"👀 Watch (proven nahi): {w['title_hi']}")
    L.append("")
    for key in ("NIFTY", "BANKNIFTY"):
        d2 = (I.get(key) or {}).get("daily") or {}
        if d2:
            k2 = d2.get("kind")
            if k2 == "rejection":
                desc2 = f"trap ({'upar' if d2.get('side') == 'PDH' else 'neeche'} ka move fake nikla)"
            elif k2 == "held":
                desc2 = f"{'upar' if d2.get('side') == 'PDH' else 'neeche'} ka break tika raha"
            elif k2 == "both":
                desc2 = "dono side sweep"
            elif k2 == "inside":
                desc2 = "range ke andar"
            else:
                desc2 = "—"
            d2_dt = f" ({_d(d2['date'])})" if d2.get("date") else ""
            L.append(f"{NAMES[key]}{d2_dt}: {desc2}")
    L += ["", f'<a href="{SITE}">Full map</a> · <i>education only, not advice</i>']
    if send("\n".join(L)):
        state["morning"] = today
        save("alert_state.json", state)



def _polish_text(text):
    try:
        from hinglish import polish
        return polish(text)
    except Exception as e:
        print("hinglish polish skipped:", e)
        return text

def _dt_add(text, mode):
    try:
        from daytype import add_to
        return add_to(text, mode)
    except Exception as e:
        print("day-type skipped:", e)
        return text


def send(text, *args, **kwargs):
    if __name__ == "__main__":
        text = _dt_add(text, "1015")
    return _send_raw(_polish_text(text), *args, **kwargs)


if __name__ == "__main__":
    main()
