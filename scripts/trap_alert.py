import os as _os, sys as _sys
if _os.environ.get('LEGACY_SEND') != '1': print('retired: Third Lens bot sends this now'); _sys.exit(0)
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
    print("10:15 Telegram message disabled (handled by Worker bot).")
    return


def send(text, *args, **kwargs):
    return _send_raw(text, *args, **kwargs)


if __name__ == "__main__":
    main()
