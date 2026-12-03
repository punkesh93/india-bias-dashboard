"""News context: market-moving headlines only (Fed/US rates, dollar/rupee, RBI/India macro, FII flows, crude, global risk,
India market wrap). Headlines + links only; tips, personal finance and IPO content excluded."""
import html
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from common import now_ist, save

IST = timezone(timedelta(hours=5, minutes=30))
FEEDS = [
    ("ET Markets", "india", "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"),
    ("Moneycontrol", "india", "https://www.moneycontrol.com/rss/marketreports.xml"),
    ("Livemint", "india", "https://www.livemint.com/rss/markets"),
    ("RBI", "rbi", "https://www.rbi.org.in/pressreleases_rss.xml"),
    ("Federal Reserve", "fed", "https://www.federalreserve.gov/feeds/press_all.xml"),
    ("CNBC Economy", "us", "https://www.cnbc.com/id/20910258/device/rss/rss.html"),
    ("CNBC Markets", "us", "https://www.cnbc.com/id/15839069/device/rss/rss.html"),
]
YAHOO = [("^NSEI", "india"), ("DX-Y.NYB", "us"), ("INR=X", "us"), ("^TNX", "us")]
TAGS = [
    ("Fed / US rates", 5, r"\bfed\b|fomc|powell|federal reserve|(us|u\.s\.|treasury) (bond )?yields?|treasuries|rate cuts?|rate hikes?|payrolls|jobs report|\bcpi\b|\bpce\b|us inflation"),
    ("Dollar / Rupee", 5, r"(?<![-\w])dollar\b|\brupee\b|\binr\b|forex|\bdxy\b"),
    ("RBI / India macro", 4, r"\brbi\b|repo rate|monetary policy|\bmpc\b|india'?s? (gdp|inflation|growth)|retail inflation|\bwpi\b|fiscal deficit|current account"),
    ("FII flows", 4, r"\bfiis?\b|\bfpis?\b|foreign investors?|foreign portfolio|foreign funds?"),
    ("Crude oil", 3, r"\bcrude\b|oil prices?|\bbrent\b|\bopec\b"),
    ("Global risk", 3, r"tariffs?|\bwar\b|sanctions?|recession|geopolit|wall street|global markets?|nasdaq|s&p 500|dow jones"),
]
INDIA_MKT = r"\bsensex\b|\bnifty\b|bank nifty|dalal street|closing bell|opening bell|market (today|outlook|week)|week ahead"
EXCLUDE = r"money festival|should you buy|stocks? to (buy|watch)|buy or sell|check targets?|target price|price targets?|multibagger|\bipo\b|\bgmp\b|\bloans?\b|jewell|personal finance|\btax\b|\bsip\b|credit card|insurance|real estate|gold rates?|silver rates?|investing rules|retire|horoscope|quiz"
FED_POLICY = r"fomc|monetary policy|federal funds|minutes|discount rate|economic projections|powell|speech|testimony|statement"


def to_iso(s):
    if not s:
        return None
    try:
        return parsedate_to_datetime(s).astimezone(IST).isoformat(timespec="minutes")
    except Exception:
        pass
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(IST).isoformat(timespec="minutes")
    except Exception:
        return None


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Market Pulse education dashboard)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read()


def parse_rss(raw, source, group):
    out = []
    for it in ET.fromstring(raw).iter():
        if it.tag.split("}")[-1] not in ("item", "entry"):
            continue
        title = link = when = None
        for ch in it:
            t = ch.tag.split("}")[-1]
            if t == "title":
                title = (ch.text or "").strip()
            elif t == "link":
                link = (ch.text or "").strip() or ch.attrib.get("href")
            elif t in ("pubDate", "published", "updated", "date") and not when:
                when = (ch.text or "").strip()
        if title and link:
            out.append({"title": html.unescape(re.sub(r"<[^>]+>", "", title)), "link": link, "source": source, "group": group, "time": to_iso(when)})
    return out


def yahoo(sym, group):
    import yfinance as yf
    out = []
    for n in (yf.Ticker(sym).news or [])[:20]:
        c = n.get("content") or n
        title = c.get("title")
        link = (c.get("canonicalUrl") or {}).get("url") or (c.get("clickThroughUrl") or {}).get("url") or c.get("link")
        when = c.get("pubDate") or (datetime.fromtimestamp(c["providerPublishTime"], timezone.utc).isoformat() if c.get("providerPublishTime") else None)
        prov = (c.get("provider") or {}).get("displayName") or c.get("publisher") or "Yahoo"
        if title and link:
            out.append({"title": title, "link": link, "source": f"{prov} (Yahoo)", "group": group, "time": to_iso(when)})
    return out


def classify(x):
    t = x["title"]
    if re.search(EXCLUDE, t, re.I):
        return None
    if x["group"] == "fed" and not re.search(FED_POLICY, t, re.I):
        return None
    if x["group"] == "rbi" and re.search(r"auction|treasury bills?|money market operations|\bvrrr?\b|government stock|state government securities|underwriting|penalty|imposes|cancels|licen[cs]e|directions under", t, re.I):
        return None
    tags = [(name, w) for name, w, rx in TAGS if re.search(rx, t, re.I)]
    if re.search(r"canad|australia|aussie|new zealand|kiwi|eurozone|\becb\b|bank of england|\bboe\b|\bboj\b|japan|swiss|sterling|\byen\b|\beuro\b", t, re.I) \
            and not re.search(r"\bfed\b|fomc|powell|federal reserve|\bus\b|u\.s\.|treasur|wall street|rupee|india", t, re.I):
        tags = [(n, w) for n, w in tags if n not in ("Fed / US rates", "Dollar / Rupee")]
    if x["group"] == "fed" and not tags:
        tags = [("Fed / US rates", 5)]
    if x["group"] == "rbi" and not tags:
        tags = [("RBI / India macro", 4)]
    if not tags and x["group"] == "india" and re.search(INDIA_MKT, t, re.I):
        tags = [("India markets", 2)]
    if not tags:
        return None
    x["tags"] = [n for n, _ in tags]
    x["w"] = max(w for _, w in tags)
    return x


def main():
    items, ok, failed = [], [], []
    for name, group, url in FEEDS:
        try:
            got = parse_rss(fetch(url), name, group)
            items += got
            ok.append(f"{name} ({len(got)})")
        except Exception as e:
            failed.append(name)
            print(f"   news: {name} failed ({str(e)[:60]})")
    for sym, group in YAHOO:
        try:
            got = yahoo(sym, group)
            items += got
            ok.append(f"Yahoo {sym} ({len(got)})")
        except Exception as e:
            failed.append(f"Yahoo {sym}")
            print(f"   news: Yahoo {sym} failed ({str(e)[:60]})")
    cutoff = (datetime.now(IST) - timedelta(hours=36)).isoformat(timespec="minutes")
    seen, out = set(), []
    for x in sorted([i for i in items if i["time"] and i["time"] >= cutoff], key=lambda i: i["time"], reverse=True):
        k = re.sub(r"\W+", " ", x["title"].lower()).strip()[:90]
        if k in seen:
            continue
        seen.add(k)
        y = classify(x)
        if y:
            out.append(y)
    save("news.json", {"generated": now_ist(), "sources": ok, "failed": failed, "items": out[:60]})
    print(f"news: {len(out[:60])} market-moving headlines from {len(ok)} sources ({len(failed)} unavailable)")


if __name__ == "__main__":
    main()


# --- AI re-ranking of headlines (order only; keyword order kept if it fails) ---
if __name__ == "__main__":
    try:
        import news_rank
        news_rank.run()
    except Exception as _e:
        print("news_rank skipped:", _e)
