"""News context: Indian market + RBI + Fed/US rates + dollar/rupee + crude headlines from public RSS feeds and Yahoo.
Stores headlines and links only."""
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
    ("Federal Reserve", "us", "https://www.federalreserve.gov/feeds/press_all.xml"),
    ("CNBC Economy", "us", "https://www.cnbc.com/id/20910258/device/rss/rss.html"),
    ("CNBC Markets", "us", "https://www.cnbc.com/id/15839069/device/rss/rss.html"),
]
YAHOO = [("^NSEI", "india"), ("DX-Y.NYB", "us"), ("INR=X", "us"), ("^TNX", "us")]
TAGS = [
    ("Fed / US rates", r"\bfed\b|fomc|powell|treasury|us yields?|rate cut|rate hike|payrolls|jobs report|\bcpi\b|us inflation"),
    ("Dollar / Rupee", r"dollar|rupee|\binr\b|forex|currenc|dxy"),
    ("RBI / India policy", r"\brbi\b|repo rate|monetary policy|\bmpc\b|\bsebi\b|union budget|\bgst\b"),
    ("FII flows", r"\bfiis?\b|\bfpis?\b|foreign investor|foreign portfolio|outflow|inflow"),
    ("Crude / commodities", r"crude|\boil\b|brent|opec|\bgold\b"),
    ("Global risk", r"tariff|\bwar\b|sanction|recession|geopolit|china"),
]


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


def main():
    items, ok, failed = [], [], []
    for name, group, url in FEEDS:
        try:
            got = parse_rss(fetch(url), name, group)
            items += got
            ok.append(f"{name} ({len(got)})")
        except Exception as e:
            failed.append(name)
            print(f"   news: {name} failed ({str(e)[:80]})")
    for sym, group in YAHOO:
        try:
            got = yahoo(sym, group)
            items += got
            ok.append(f"Yahoo {sym} ({len(got)})")
        except Exception as e:
            failed.append(f"Yahoo {sym}")
            print(f"   news: Yahoo {sym} failed ({str(e)[:80]})")
    cutoff = (datetime.now(IST) - timedelta(hours=36)).isoformat(timespec="minutes")
    seen, out = set(), []
    for x in sorted([i for i in items if i["time"] and i["time"] >= cutoff], key=lambda i: i["time"], reverse=True):
        k = re.sub(r"\W+", " ", x["title"].lower()).strip()[:90]
        if k in seen:
            continue
        seen.add(k)
        tags = [t for t, rx in TAGS if re.search(rx, x["title"], re.I)]
        if not tags and x["group"] == "india":
            tags = ["India markets"]
        if not tags and x["group"] == "rbi":
            tags = ["RBI / India policy"]
        if not tags and x["source"] == "Federal Reserve":
            tags = ["Fed / US rates"]
        if tags:
            x["tags"] = tags
            out.append(x)
    save("news.json", {"generated": now_ist(), "sources": ok, "failed": failed, "items": out[:60]})
    print(f"news: {len(out[:60])} headlines kept from {len(ok)} sources ({len(failed)} unavailable)")


if __name__ == "__main__":
    main()
