#!/usr/bin/env python3
"""Day-type warnings for Telegram (proven conditions only; numbers come from data/daytype_study.json).
flags('preopen')  -> lines for the 08:45 message (about today)
flags('evening')  -> lines for the 20:15 message (about the next session)
first_hour()      -> line for the 10:30 message (small first hour -> both-sides break risk)
Wording: '100 mein se X din' + a 'Matlab:' sentence. Fixed templates, so numbers are always exact."""
import json
import os
import re
from datetime import datetime, timedelta, timezone

import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
IST = timezone(timedelta(hours=5, minutes=30))
HEADER = "📊 Day type (data se proven):"


def _study():
    try:
        with open(os.path.join(DATA, "daytype_study.json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _row(st, rid):
    for r in st.get("rows", []):
        if r.get("id") == rid and r.get("verdict") == "Holds":
            return r
    return None


def _n(pct):
    return str(pct).replace("%", "").strip()


def _who(mode):
    return "Previous day" if mode == "preopen" else "Aaj ka din"


def _target(mode):
    return "aaj" if mode == "preopen" else "next session mein"


# ---------------- sentence templates ----------------
def line_big(mode, r_last, rq, rs=None):
    s = (f"• {_who(mode)} bada tha (range normal din se {r_last:.1f} guna). Aise din ke baad aane wale "
         f"100 sessions mein se sirf ~{_n(rq['event'])} quiet hote hain (normal: ~{_n(rq['normal'])}).")
    if rs:
        s += (f" Dono taraf sweep wale (seek & destroy) din bhi thode zyada hote hain: "
              f"~{_n(rs['event'])} (normal: ~{_n(rs['normal'])}).")
    return s + f" Matlab: {_target(mode)} market shaant rehne ke chance kam hain."


def line_nr7(mode, r):
    return (f"• {_who(mode)} pichhle 7 dinon mein sabse chhota din tha (NR7). Aise din ke baad aane wale "
            f"100 sessions mein se ~{_n(r['event'])} seek & destroy hote hain — price pehle ek taraf, phir doosri "
            f"taraf ke stops le jaata hai (normal: ~{_n(r['normal'])}). Matlab: {_target(mode)} chop ka risk zyada hai.")


def line_ivj(mode, chg, r):
    when = "previous day" if mode == "preopen" else "aaj"
    return (f"• India VIX {when} {chg * 100:.0f}% badha. Aise din ke baad aane wale 100 sessions mein se sirf "
            f"~{_n(r['event'])} quiet hote hain (normal: ~{_n(r['normal'])}). "
            f"Matlab: {_target(mode)} market shaant rehne ke chance kam hain.")


def line_first_hour(fhr, r, dt_str=""):
    d_lbl = f"{dt_str} · " if dt_str else ""
    return (f"📊 {d_lbl}First hour (09:15–10:15) chhota raha — range normal din ki sirf {fhr * 100:.0f}% thi. "
            f"Aise 100 dinon mein se ~{_n(r['event'])} din baaki din mein price first hour ka high aur low dono "
            f"tod deta hai (normal: ~{_n(r['normal'])}). Matlab: ek taraf ka breakout baad mein palat sakta hai — "
            f"fake breakout ka risk zyada hai.")


# ---------------- data ----------------
def _clean_index(df):
    idx = pd.to_datetime(df.index)
    if idx.tz is not None:
        idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
    df.index = idx.normalize()
    return df[~df.index.duplicated(keep="last")].sort_index()


def _daily(ticker, period="6mo"):
    h = yf.Ticker(ticker).history(period=period, auto_adjust=False)
    h = h[["Open", "High", "Low", "Close"]].dropna()
    return _clean_index(h)


def _completed(h, now):
    today = pd.Timestamp(now.date())
    after_close = (now.hour, now.minute) >= (15, 35)
    return h[h.index <= today] if after_close else h[h.index < today]


def _atr_next(h):
    pc = h.Close.shift(1)
    tr = pd.concat([h.High - h.Low, (h.High - pc).abs(), (h.Low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(20).mean()


def _save(payload):
    try:
        with open(os.path.join(DATA, "daytype_today.json"), "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=1, ensure_ascii=False)
    except Exception as e:
        print("daytype_today.json not saved:", e)


def flags(mode):
    now = datetime.now(IST)
    st = _study()
    h = _completed(_daily("^BSESN"), now)
    if len(h) < 30:
        return []
    atr_prior = _atr_next(h).shift(1)
    rng = h.High - h.Low
    r_last = float(rng.iloc[-1] / atr_prior.iloc[-1])
    nr7 = bool(rng.iloc[-1] <= rng.iloc[-7:].min())
    iv_chg = None
    try:
        iv = _completed(_daily("^INDIAVIX", "3mo"), now)
        if len(iv) >= 2:
            iv_chg = float(iv.Close.iloc[-1] / iv.Close.iloc[-2] - 1)
    except Exception as e:
        print("India VIX failed:", e)

    lines = []
    if r_last >= 1.5:
        rq = _row(st, "big_y_quiet")
        if rq:
            lines.append(line_big(mode, r_last, rq, _row(st, "big_y_sd")))
    if nr7:
        r = _row(st, "nr7_sd")
        if r:
            lines.append(line_nr7(mode, r))
    if iv_chg is not None and iv_chg > 0.10:
        r = _row(st, "iv_jump_quiet")
        if r:
            lines.append(line_ivj(mode, iv_chg, r))
    out = [HEADER] + lines if lines else []
    _save({"mode": mode, "time": now.strftime("%Y-%m-%d %H:%M"), "session": str(h.index[-1].date()),
           "range_x_atr": round(r_last, 2), "nr7": nr7,
           "india_vix_chg": round(iv_chg, 4) if iv_chg is not None else None, "lines": out})
    return out


def first_hour():
    now = datetime.now(IST)
    if (now.hour, now.minute) < (10, 15):
        return []
    st = _study()
    r = _row(st, "fh_fh_small_both")
    if not r:
        return []
    m = re.search(r"<= ([\d.]+)x", r.get("name", ""))
    if not m:
        return []
    thr = float(m.group(1))
    d = _daily("^BSESN")
    before = d[d.index < pd.Timestamp(now.date())]
    if len(before) < 25:
        return []
    atr = float(_atr_next(before).iloc[-1])
    hh = yf.Ticker("^BSESN").history(period="5d", interval="60m", auto_adjust=False)
    if hh is None or hh.empty:
        return []
    idx = pd.to_datetime(hh.index)
    hh.index = idx.tz_convert("Asia/Kolkata") if idx.tz is not None else idx.tz_localize("Asia/Kolkata")
    today = hh[hh.index.date == now.date()]
    if today.empty or today.index[0].strftime("%H:%M") != "09:15":
        return []
    fb = today.iloc[0]
    fhr = float((fb.High - fb.Low) / atr)
    if fhr > thr:
        return []
    return [line_first_hour(fhr, r, now.strftime("%d %b"))]


def insert_lines(text, extra):
    lines = text.split("\n")
    idx = next((i for i in range(len(lines) - 1, -1, -1) if "Full map" in lines[i]), None)
    if idx is None:
        return text + "\n\n" + "\n".join(extra)
    while idx > 0 and lines[idx - 1].strip() == "":
        idx -= 1
    return "\n".join(lines[:idx] + [""] + extra + lines[idx:])


def add_to(text, mode):
    if not isinstance(text, str):
        return text
    try:
        if mode == "1015":
            today_lbl = datetime.now(IST).strftime("%d %b")
            if today_lbl not in text.split("\n")[0]:
                return text
        extra = first_hour() if mode == "1015" else flags(mode)
    except Exception as e:
        print("day-type skipped:", e)
        return text
    return insert_lines(text, extra) if extra else text
