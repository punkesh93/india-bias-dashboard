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


def phase_line(d, S):
    k, up = d.get("kind"), d.get("side") == "PDH"
    lvl_tag = f"pichhla high (PDH) {inr(d.get('level'))}" if up else f"pichhla low (PDL) {inr(d.get('level'))}"
    liq_tag = "liquidity above highs" if up else "liquidity below lows"
    if k == "rejection":
        return (
            f"🪤 Trap (fake move {'↑' if up else '↓'}) — {lvl_tag} ke paas {liq_tag} sweep hua, phir price wapas range mein aa gaya.\n"
            f"History ({S.get('daily_rej', '71%')} din): price range ke andar close hota hai — ye close location hai, trade win rate nahi (Proven)."
        )
    if k == "held":
        return (
            f"🚀 Real move {'↑' if up else '↓'} — {lvl_tag} toot ke price bahar hold kar raha hai.\n"
            f"History ({S.get('daily_brk', '26%')} din): sirf itne din wapas range mein close hote hain, baaki bahar tikte hain (Proven)."
        )
    if k == "both":
        return "↔️ Dono side sweep (liquidity above highs aur below lows dono li gayi) — volatile din (context)."
    if k == "inside":
        return (
            f"📦 Range day — first hour (09:15–10:15) pichhle session ki range "
            f"(low {inr(d.get('pdl'))} · high {inr(d.get('pdh'))}) ke andar hi raha (context)."
        )
    return "First hour (09:15–10:15) abhi complete nahi hua."


def gap_line(d, S, key):
    if not d.get("gap_adr") or d["gap_adr"] < 0.2:
        return None
    gs = (S.get("gaps") or {}).get(key) or {}
    g_pts = f"{'+' if d['gap'] > 0 else '-'}{inr(abs(d['gap']))} pts"
    head = f"NDOG (aaj ka opening gap) {g_pts} — pichhla close {inr(d['prev_close'])}"
    if d.get("gap_filled"):
        return head + " aaj touch ho chuka ✓ (chhota real edge — Proven)"
    extra = f"\nHistory: {gs['fill']}% din same day touch hota hai vs {gs['control']}% normal (chhota real edge — Proven)." if gs else ""
    return head + " abhi fill nahi hua." + extra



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
    c, chg = px(prices, "SENSEX")
    L = [f"🌙 <b>Sensex ({dkey})</b> {inr(c)} ({chg:+.2f}%)" if c else f"🌙 <b>Sensex ({dkey})</b>"]
    cl = st.get("clarity") or {}
    if cl.get("head_hi") and cl.get("state") != "wait":
        L.append(f"🧭 <b>{cl['head_hi']}</b> — {cl.get('why_hi', '')} (context)")
    if st.get("verdict_hi"):
        L.append(f"Bada trend: {st['verdict_hi']} (context)")
    L.append("")
    nx = Dj.get("next") or {}
    if nx.get("high70"):
        asof_lbl = f", as of {nx.get('asof')}" if nx.get("asof") else ""
        L.append(f"Next session ki expected range (70% chance{asof_lbl}): {inr(nx['low70'])} – {inr(nx['high70'])} (Proven)")
    F = K.get("focus") or {}
    a, b = (F.get("above") or [None])[0], (F.get("below") or [None])[0]
    lv = [x for x in (f"↑ {inr(a['price'])} (liquidity above highs)" if a else "", f"↓ {inr(b['price'])} (liquidity below lows)" if b else "") if x]
    if lv:
        L.append("Key levels: " + " · ".join(lv))
    view = next((w for w in st.get("watch_hi", []) if "View change" in w or "daily close" in w), None)
    if view:
        L.append(f"{view} (context)")
    w = K.get("weekly") or {}
    wk_lbl = f" ({w.get('week_start')})" if w.get("week_start") else ""
    if w.get("kind") == "rejection":
        L.append(
            f"Week{wk_lbl}: Trap (fake move {'↑' if w.get('side') == 'PWH' else '↓'}) — "
            f"pichhle week ka {'high' if w.get('side') == 'PWH' else 'low'} {inr(w.get('level'))} sweep, "
            f"price range ke {'andar' if w.get('back_inside') else 'bahar'} "
            f"({S.get('weekly_rej', '61%')} weeks andar close since 2008 — close location, win rate nahi, Proven)."
        )
    elif w.get("kind") == "held":
        L.append(
            f"Week{wk_lbl}: Real move {'↑' if w.get('side') == 'PWH' else '↓'} — "
            f"pichhle week ka {'high' if w.get('side') == 'PWH' else 'low'} {inr(w.get('level'))} toot ke hold (Proven)."
        )
    L.append("First hour (09:15–10:15): 78% dinon mein din ka high ya low isi ghante mein banta hai (Proven); direction abhi proven nahi.")
    wl = {k: v for k, v in (Dj.get("watch_live") or {}).items() if v.get("n")}
    if wl:
        L.append("👀 Watch record (live, proven nahi): " + " · ".join(f"{k.replace('w_', '')} {v['hit']}/{v['n']}" for k, v in wl.items()))
    L.append("")
    for key in ("NIFTY", "BANKNIFTY"):
        c2, chg2 = px(prices, key)
        if c2:
            L.append(f"{NAMES[key]} {inr(c2)} ({chg2:+.2f}%) · {(N.get(key) or {}).get('verdict_hi', '')} (context)")
    items = sorted(sorted((load("news.json", {}) or {}).get("items", []), key=lambda x: x.get("time") or "", reverse=True), key=lambda x: -x.get("w", 0))
    if items and items[0].get("w", 0) >= 3:
        L += ["", f'📰 <a href="{items[0]["link"]}">{html.escape(items[0]["title"])}</a>']
    L += ["", f'<a href="{SITE}">Full map</a> · <i>education only, not advice</i>']
    if send("\n".join(L)):
        state["evening"] = dkey
        save("alert_state.json", state)



# ---- wording helpers (Yesterday / Tomorrow + today's result per index) ----
def _day_word(sym):
    try:
        import yfinance as yf
        d = yf.download(sym, period="10d", interval="1d", progress=False, auto_adjust=False)
        if hasattr(d.columns, "levels"):
            d.columns = d.columns.get_level_values(0)
        d = d.dropna()
        if len(d) < 2:
            return ""
        c = float(d["Close"].iloc[-1]); ph = float(d["High"].iloc[-2]); pl = float(d["Low"].iloc[-2])
        return "UP day" if c > ph else ("DOWN day" if c < pl else "Range day")
    except Exception as e:
        print("day word failed for", sym, e)
        return ""

def _relabel(text):
    import re as _re
    fixes = [
        (r"\b[Kk]al ki range\b", "previous day ki range"),
        (r"\bKal ka range\b", "Next session ki range"),
        (r"\bkal ka range\b", "next session ki range"),
        (r"\bKal ka direction\b", "Next session ka direction"),
        (r"\bkal ka direction\b", "next session ka direction"),
    ]
    for p, r in fixes:
        text = _re.sub(p, r, text)
    syms = {"Nifty 50": "^NSEI", "Bank Nifty": "^NSEBANK"}
    out = []
    for line in text.split("\n"):
        m = _re.match(r"^(Nifty 50|Bank Nifty)( [\d,\.]+ \([^)]*\)) · (?!Aaj:)(.+)$", line)
        if m:
            w = _day_word(syms[m.group(1)])
            if w:
                line = f"{m.group(1)}{m.group(2)} · Aaj: {w} · Trend: {m.group(3)}"
        out.append(line)
    return "\n".join(out)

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
