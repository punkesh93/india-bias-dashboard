"""Morning brief at ~10:45, Zen style: Sensex phase, gap, bias and range; watch signals only if fired."""
import html
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from common import load, save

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


def phase_line(d, S):
    k, up = d.get("kind"), d.get("side") == "PDH"
    if k == "rejection":
        return f"🪤 Fake move {'↑' if up else '↓'} — previous day ka {'high' if up else 'low'} {inr(d.get('level'))} sweep, wapas andar. History: {S.get('daily_rej', '71%')} din range ke andar close."
    if k == "held":
        return f"🚀 Real move {'↑' if up else '↓'} — previous day ka {'high' if up else 'low'} {inr(d.get('level'))} toot ke hold."
    if k == "both":
        return "↔️ Dono side sweep — volatile din."
    if k == "inside":
        return f"Range day — first hour previous day ki range ({inr(d.get('pdl'))} – {inr(d.get('pdh'))}) ke andar."
    return "First hour abhi complete nahi."


def gap_line(d, S, key):
    if not d.get("gap_adr") or d["gap_adr"] < 0.2:
        return None
    gs = (S.get("gaps") or {}).get(key) or {}
    head = f"Gap {'up' if d['gap'] > 0 else 'down'} {inr(abs(d['gap']))} — prev close {inr(d['prev_close'])}"
    if d.get("gap_filled"):
        return head + " touch ho chuka ✓"
    return head + " abhi baaki" + (f" (history: {gs['fill']}% din same day touch, normal {gs['control']}%)" if gs else "")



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
    L = [f"☀️ <b>Sensex</b> · {d.get('date', today)} · 10:15"]
    st = N.get("SENSEX") or {}
    if st.get("verdict_hi"):
        L.append(st["verdict_hi"])
    cl = st.get("clarity") or {}
    if cl.get("head_hi"):
        L.insert(1, f"🧭 <b>{cl['head_hi']}</b> — {cl.get('why_hi', '')}")
    L += ["", phase_line(d, S)]
    g = gap_line(d, S, "SENSEX")
    if g:
        L.append(g)
    dt = Dj.get("today") or {}
    if dt.get("date") == d.get("date") and dt.get("bias_hi"):
        L.append(f"Bias: {dt['bias_hi']} · baaki din (70%): {inr(dt.get('lo70'))} – {inr(dt.get('hi70'))}")
        for w in Dj.get("watch") or []:
            L.append(f"👀 Watch (proven nahi): {w['title_hi']}")
    L.append("")
    short = {"rejection": "fake move", "held": "real move", "both": "volatile", "inside": "range day", "pending": "—"}
    for key in ("NIFTY", "BANKNIFTY"):
        d2 = (I.get(key) or {}).get("daily") or {}
        if d2:
            arrow = "" if d2.get("kind") in ("inside", "both", "pending") else (" ↑" if d2.get("side") == "PDH" else " ↓")
            L.append(f"{NAMES[key]}: {short.get(d2.get('kind'), '—')}{arrow}")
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
