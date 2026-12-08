"""Evening brief, Zen style: verdict, tomorrow's range, two levels, the line that changes the view."""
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


def _d(s):
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").strftime("%d %b")
    except Exception:
        return str(s or "")


def phase_line(d, S):
    k, up = d.get("kind"), d.get("side") == "PDH"
    if k == "rejection":
        return (
            f"🪤 Trap: first hour mein price pichhle session ke {'high' if up else 'low'} {inr(d.get('level'))} ke {'upar' if up else 'neeche'} gaya, phir wapas range ke andar aa gaya.\n"
            f"📚 History (Proven): aise din {S.get('daily_rej', '71%')} baar close range ke andar hua, vs {S.get('daily_brk', '26%')} jab break tika raha. Ye close ki jagah hai, trade result nahi."
        )
    if k == "held":
        return (
            f"🚀 Breakout: first hour mein price pichhle session ke {'high' if up else 'low'} {inr(d.get('level'))} ke {'upar' if up else 'neeche'} gaya aur bahar tika raha.\n"
            f"📚 History (Proven): aise din sirf {S.get('daily_brk', '26%')} baar close wapas range ke andar hua, vs {S.get('daily_rej', '71%')} trap dinon mein."
        )
    if k == "both":
        return "↔️ Dono side sweep: first hour mein pichhle session ke high aur low dono taraf liquidity sweep hui."
    if k == "inside":
        return (
            f"📦 Range ke andar: first hour (09:15–10:15) pichhle session ki range "
            f"(low {inr(d.get('pdl'))} · high {inr(d.get('pdh'))}) ke andar hi raha."
        )
    return "First hour (09:15–10:15) abhi complete nahi hua."


def gap_line(d, S, key):
    if not d.get("gap_adr") or d["gap_adr"] < 0.2:
        return None
    gs = (S.get("gaps") or {}).get(key) or {}
    g_pts = f"{'+' if d['gap'] > 0 else '-'}{inr(abs(d['gap']))} pts"
    if d.get("gap_filled"):
        return f"Opening gap {g_pts} bhar gaya ✓ (price pichhle close {inr(d['prev_close'])} tak wapas aaya)"
    extra = f"\n📚 History (chhota real edge — Proven): {gs['fill']}% din same day touch hota hai vs {gs['control']}% normal." if gs else ""
    return f"Opening gap {g_pts} abhi bharna baaki (pichhla close {inr(d['prev_close'])})" + extra



def trend_label(vh):
    if not vh:
        return ""
    t = vh.split("—")[0].strip()
    for base in ("Rally", "Drop", "Consolidation"):
        if t.startswith(base):
            return base
    return t


def main():
    T = (load("traps.json", {}) or {})
    I, S = T.get("instruments") or {}, T.get("stats") or {}
    N = (load("narrative.json", {}) or {}).get("instruments") or {}
    Dj = load("direction.json", {}) or {}
    prices = load("prices.json", {}) or {}
    K, st = I.get("SENSEX") or {}, N.get("SENSEX") or {}
    dkey = (K.get("daily") or {}).get("date") or datetime.now(IST).strftime("%Y-%m-%d")
    state = load("alert_state.json", {}) or {}
    hm_now = datetime.now(IST).strftime("%H:%M")
    if not os.environ.get("FORCE") and "09:00" <= hm_now < "15:35":
        print(f"Market hours ({hm_now} IST) - evening brief waits until after 15:35.")
        return
    if not os.environ.get("FORCE") and state.get("evening") == dkey:
        print(f"Evening brief for {dkey} already sent - nothing sent.")
        return

    blocks = []

    c, chg = px(prices, "SENSEX")
    blocks.append([f"🌙 <b>Sensex ({_d(dkey)})</b> {inr(c)} ({chg:+.2f}%)" if c else f"🌙 <b>Sensex ({_d(dkey)})</b>"])

    rows = ((prices.get("series") or {}).get("SENSEX") or {}).get("rows", [])
    today_row = rows[-1] if rows else {}
    prev_row = rows[-2] if len(rows) >= 2 else {}
    c_val = today_row.get("c")
    h_val = today_row.get("h")
    l_val = today_row.get("l")
    ph = prev_row.get("h") or (K.get("daily") or {}).get("pdh")
    pl = prev_row.get("l") or (K.get("daily") or {}).get("pdl")

    aaj_lines = ["Aaj kya hua"]
    if ph is not None and pl is not None and c_val is not None:
        if c_val > ph:
            aaj_lines.append(f"Close previous day ke high ({inr(ph)}) ke upar")
            if h_val is not None:
                aaj_lines.append(f"Day ka high: {inr(h_val)}")
        elif c_val < pl:
            aaj_lines.append(f"Close previous day ke low ({inr(pl)}) ke neeche")
            if l_val is not None:
                aaj_lines.append(f"Day ka low: {inr(l_val)}")
        else:
            aaj_lines.append(f"Close previous day ki range ({inr(pl)} – {inr(ph)}) ke andar")
            if h_val is not None:
                aaj_lines.append(f"Day ka high: {inr(h_val)}")
    blocks.append(aaj_lines)

    if st.get("verdict_hi"):
        blocks.append([f"Bada trend: {trend_label(st['verdict_hi'])}"])

    rs = load("range_stats.json", {}) or {}
    ns = rs.get("next_session") or {}
    nc = ns.get("close_in_range_pct", 65)
    nf = ns.get("full_hl_in_range_pct", 40)
    nx = Dj.get("next") or {}
    if nx.get("high70"):
        blocks.append([
            f"Kal ka range (andaza): {inr(nx['low70'])} - {inr(nx['high70'])}",
            f"• ~{nc}% dinon mein close is range ke andar raha",
            f"• Poora din andar sirf ~{nf}% dinon mein raha",
        ])

    F = K.get("focus") or {}
    a, b = (F.get("above") or [None])[0], (F.get("below") or [None])[0]
    lv = [x for x in (f"↑ {inr(a['price'])} (liquidity above highs)" if a else "", f"↓ {inr(b['price'])} (liquidity below lows)" if b else "") if x]
    if lv:
        blocks.append(["Key levels: " + " · ".join(lv)])

    view = next((w for w in st.get("watch_hi", []) if "View change" in w or "daily close" in w), None)
    if view:
        m = re.search(r"daily close ([\d,]+).*(?:ke )?(neeche|upar)", view)
        if m:
            blocks.append([f"Trend label tab badlega jab daily close {m.group(1)} ke {m.group(2)} ho."])
        else:
            blocks.append([view])

    w = K.get("weekly") or {}
    wk_lbl = f" ({_d(w.get('week_start'))})" if w.get("week_start") else ""
    if w.get("kind") == "rejection":
        side_w = "high" if w.get("side") == "PWH" else "low"
        blocks.append([
            f"Week{wk_lbl}: pichhle week ka official {side_w} {inr(w.get('level'))} sweep hua, "
            f"phir price range ke {'andar wapas aaya (trap)' if w.get('back_inside') else 'bahar hi raha'}"
        ])
    elif w.get("kind") == "held":
        side_w = "high" if w.get("side") == "PWH" else "low"
        dir_w = "upar" if w.get("side") == "PWH" else "neeche"
        blocks.append([
            f"Week{wk_lbl}: pichhle week ka official {side_w} {inr(w.get('level'))} toota aur price {dir_w} tika hua hai (trap nahi)"
        ])

    wl = {k: v for k, v in (Dj.get("watch_live") or {}).items() if v.get("n")}
    if wl:
        watch_lines = ["Watch record (live, proven nahi; sample abhi bahut chhota)"]
        for k, v in wl.items():
            watch_lines.append(f"• {k.replace('w_', '')}: {v['n']} baar aaya, {v['hit']} baar sahi")
        blocks.append(watch_lines)

    idx_lines = []
    for key in ("NIFTY", "BANKNIFTY"):
        c2, chg2 = px(prices, key)
        if c2:
            idx_lines.append(f"{NAMES[key]} {inr(c2)} ({chg2:+.2f}%)")
    if idx_lines:
        blocks.append(idx_lines)

    blocks.append(["Agla update: 10:15 ke baad"])

    items = sorted(sorted((load("news.json", {}) or {}).get("items", []), key=lambda x: x.get("time") or "", reverse=True), key=lambda x: -x.get("w", 0))
    if items and items[0].get("w", 0) >= 3:
        blocks.append([f'📰 <a href="{items[0]["link"]}">{html.escape(items[0]["title"])}</a>'])

    blocks.append([f'<a href="{SITE}">Full map</a> · <i>education only, not advice</i>'])

    message = "\n\n".join("\n".join(b) for b in blocks if b)
    if send(message):
        state["evening"] = dkey
        save("alert_state.json", state)



# ---- wording helpers ----
def _relabel(text):
    text = re.sub(r"\b(?:Next session|Tomorrow) ka direction 10:15 ke baad(?: clear hoga)?\.?\s*", "", text)
    return text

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
    return _send_raw(_polish_text(_relabel(_dt_add(text, "evening"))), *args, **kwargs)


if __name__ == "__main__":
    main()
