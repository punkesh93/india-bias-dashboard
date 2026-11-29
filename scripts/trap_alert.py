"""Morning Trap Watch alert (~10:45 IST). Sends only when a first-hour trap or held breakout forms (FORCE=1 always sends)."""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from common import load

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


def send(text):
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



def main():
    T = load("traps.json", {}) or {}
    S = T.get("stats") or {}
    today = datetime.now(IST).strftime("%Y-%m-%d")
    force = bool(os.environ.get("FORCE"))
    lines, hit = [], False
    for key in ("SENSEX", "NIFTY", "BANKNIFTY"):
        d = ((T.get("instruments") or {}).get(key) or {}).get("daily") or {}
        if d.get("date") != today and not force:
            continue
        side = "high" if d.get("side") == "PDH" else "low"
        rng = f"first hour {inr(d.get('fh_low'))}–{inr(d.get('fh_high'))}" if d.get("fh_high") else "first hour pending"
        k = d.get("kind")
        if k == "rejection":
            hit = True
            lines.append(f"🪤 <b>{NAMES[key]}</b>: kal ka {side} {inr(d.get('level'))} sweep hua aur pehla ghanta wapas andar close hua — <b>trap</b> ({rng})")
        elif k == "held":
            hit = True
            lines.append(f"🚀 <b>{NAMES[key]}</b>: kal ka {side} {inr(d.get('level'))} toota aur beyond hold kiya — trap nahi ({rng})")
        elif force:
            lines.append(f"• <b>{NAMES[key]}</b>: {'koi opening sweep nahi' if k == 'inside' else (k or 'no data')} ({rng})")
    sc = load("scan.json", {}) or {}
    srows = [r for r in sc.get("rows", []) if (r.get("daily") or {}).get("date") == today]
    st_traps = [f"{r['sym']} ({r['daily'].get('side')})" for r in srows if r["daily"].get("kind") == "rejection"]
    st_held = [f"{r['sym']} ({r['daily'].get('side')})" for r in srows if r["daily"].get("kind") == "held"]
    if st_traps:
        hit = True
        lines.append("🪤 <b>Stocks trap</b>: " + ", ".join(st_traps[:10]))
    if st_held:
        lines.append("🚀 <b>Stocks breakout hold</b>: " + ", ".join(st_held[:10]))
    dj = load("direction.json", {}) or {}
    dt = dj.get("today") or {}
    if dt.get("date") == today and dt.get("phase") in ("after-first-hour", "closed"):
        hit = True
        am = ((dj.get("amd") or {}).get("SENSEX") or {}).get("daily") or {}
        lines = [f"🔄 <b>Sensex phase</b>: {am.get('title_hi', '-')}", am.get("line_hi", ""), "",
                 f"🧭 <b>Bias (10:15 ke baad)</b>: <b>{dt['bias_hi']}</b>",
                 f"Situation: {dt['label_hi']}",
                 f"Pichhle {dt['n']} aise dinon mein: {dt['p_up']}% din 10:15 price se upar close, {100 - dt['p_up']}% neeche",
                 f"Baaki din ka range (70% din): {inr(dt['lo70'])} – {inr(dt['hi70'])}", ""] + lines
    hv = load("heavy.json", {}) or {}
    ht = hv.get("today") or {}
    if ht.get("date") == today and ht.get("n"):
        lines.append(f"🏋️ <b>Sensex heavyweights</b>: {ht['green']}/{ht['n']} green · kal ke high ke upar hold {ht['up']} · low ke neeche {ht['down']} → {hv.get('lean_hi', 'No clear edge ↔️')}")
    wlist = dj.get("watch") or []
    if dt.get("date") == today and wlist:
        wv = dj.get("watch_live") or {}
        for w in wlist:
            lv = wv.get(w["id"], {"n": 0, "hit": 0})
            lines.append(f"👀 <b>Watch (proven nahi)</b>: {w['title_hi']} → historically {w['hist_pct']}% din {'neeche' if w['dir'] == 'DOWN' else 'upar'} close ({w['hist_n']} din) · live {lv['hit']}/{lv['n']}")
    stn = ((load("narrative.json", {}) or {}).get("instruments") or {}).get("SENSEX") or {}
    if stn.get("verdict_hi") and lines:
        lines.insert(0, f"📖 <b>Sensex daily story</b>: {stn['verdict_hi']}")
    if not hit and not force:
        print("No first-hour trap today - nothing sent.")
        return
    msg = [f"🪤 <b>Trap Watch</b> · {datetime.now(IST):%d %b %H:%M}", ""] + (lines or ["Aaj ka first-hour data abhi available nahi."]) + [
        "",
        f"Data (2 saal): rejection ke baad {S.get('daily_rej', '71%')} din range ke andar close hua; breakout hold par sirf {S.get('daily_brk', '26%')}.",
        f"~{S.get('first_hour', '78%')} din, din ka high ya low pehle ghante mein ban chuka hota hai.",
        f'🔗 <a href="{SITE}">Trap Watch dekho</a>',
        "<i>Sirf education · koi buy/sell advice nahi</i>"]
    send("\n".join(msg))


if __name__ == "__main__":
    main()
