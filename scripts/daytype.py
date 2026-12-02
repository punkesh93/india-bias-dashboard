#!/usr/bin/env python3
"""Day-type warnings for Telegram (proven conditions only; numbers come from data/daytype_study.json).
flags('preopen')  -> lines for the 08:45 message (about today)
flags('evening')  -> lines for the 20:15 message (about the next session)
first_hour()      -> line for the 10:30 message (small first hour -> both-sides break risk)"""
import json
import os
import re
from datetime import datetime, timedelta, timezone

import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
IST = timezone(timedelta(hours=5, minutes=30))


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
    last = h.iloc[-1]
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

    who = "Previous day" if mode == "preopen" else "Aaj ka din"
    target = "aaj" if mode == "preopen" else "next session mein"
    lines = []
    if r_last >= 1.5:
        rq, rs = _row(st, "big_y_quiet"), _row(st, "big_y_sd")
        if rq:
            extra = f", seek & destroy ka risk thoda zyada ({rs['event']} vs {rs['normal']})" if rs else ""
            lines.append(f"• {who} bada tha ({r_last:.1f}× ATR) — {target} quiet day ka chance kam hai "
                         f"({rq['event']} vs normal {rq['normal']}){extra}.")
    if nr7:
        r = _row(st, "nr7_sd")
        if r:
            lines.append(f"• {who} NR7 tha (7 din mein sabse chhota) — {target} seek & destroy (dono sides sweep) "
                         f"ka risk zyada hai ({r['event']} vs normal {r['normal']}).")
    if iv_chg is not None and iv_chg > 0.10:
        r = _row(st, "iv_jump_quiet")
        if r:
            lines.append(f"• India VIX {iv_chg * 100:+.0f}% badha — {target} quiet day ka chance kam hai "
                         f"({r['event']} vs normal {r['normal']}).")
    out = ["📊 Day type (proven):"] + lines if lines else []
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
    return [f"📊 First hour chhota raha ({fhr:.2f}× ATR) — aise din {r['event']} baar baaki din first hour ke "
            f"dono sides todta hai (normal {r['normal']}). Fake breakout ka risk zyada hai."]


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
        extra = first_hour() if mode == "1015" else flags(mode)
    except Exception as e:
        print("day-type skipped:", e)
        return text
    return insert_lines(text, extra) if extra else text
