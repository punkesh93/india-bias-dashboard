"""Re-rank data/news.json with an OpenRouter Decisions model.
Only changes the ORDER of headlines (and adds a topic tag). Never touches market numbers.
If the key is missing or the model fails, the keyword order is kept unchanged."""
import os, re, json, time
import requests

MODEL = os.environ.get("NEWS_MODEL", "antdigital/lingdt-decision-fast-1.0:free")
URL = "https://openrouter.ai/api/alpha/decisions"
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "news.json")
PROMO = re.compile(r"(ETFs? to |stocks? to (buy|watch)|to play|multibagger|best (funds|stocks)|should you buy|top \d+ (stocks|funds|ETFs))", re.I)
TAG = {"rbi_policy": "RBI", "fed_us": "Fed/US", "fii_flows": "FII", "oil_commodities": "Crude/₹",
       "earnings": "Results", "govt_policy": "Govt", "geopolitics": "Geo"}
Q = {
    "moves_india": {"type": "noul",
        "instructions": "Could this news move the Indian stock market indices (Sensex / Nifty) today or in the next session?",
        "criteria": {"true": "Broad index impact is plausible: RBI or government policy, US Fed or US data, FII flows, crude oil shock, results or big news of an index heavyweight, war or geopolitical shock.",
                     "false": "Small single company, personal finance tips, opinion pieces, lifestyle, or minor news unlikely to move the whole index."}},
    "topic": {"type": "choice", "instructions": "Which topic is this headline mainly about?",
        "criteria": {"rbi_policy": "RBI, interest rates, inflation, Indian monetary policy", "fed_us": "US Fed, US economy, US markets, US dollar",
                     "fii_flows": "Foreign or domestic institutional fund flows", "oil_commodities": "Crude oil, gold, commodities, rupee",
                     "earnings": "Company results or big news of a large Indian company", "govt_policy": "Indian government policy, budget, tax, regulation, SEBI",
                     "geopolitics": "War, conflict, sanctions, elections, trade tensions", "other": "None of the above"}},
}

def _ask(key, it):
    body = {"model": MODEL, "questions": Q,
            "state": {"headline": it.get("title", ""), "source": it.get("source", ""), "time": it.get("time", "")}}
    for attempt in range(3):
        r = requests.post(URL, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, json=body, timeout=40)
        if r.status_code == 429:
            time.sleep(10 * (attempt + 1)); continue
        return r.status_code, (r.json() if r.content else {})
    return 429, {}

def run(max_items=40, pause=3.0):
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        print("news_rank: no OPENROUTER_API_KEY - keyword order kept"); return False
    data = json.load(open(PATH, encoding="utf-8"))
    items = data.get("items", [])
    ok = 0
    for it in items[:max_items]:
        try:
            code, j = _ask(key, it)
        except Exception:
            code, j = 0, {}
        if code == 200:
            a = j.get("answers", {})
            p = (a.get("moves_india") or {}).get("noul")
            if p is not None:
                it["ai_p"] = round(float(p), 2)
                it["ai_topic"] = (a.get("topic") or {}).get("choice")
                ok += 1
        time.sleep(pause)
    if ok < max(5, len(items) // 2):
        print(f"news_rank: only {ok}/{len(items)} answered - keyword order kept"); return False
    for it in items:
        kw = float(it.get("w_kw", it.get("w")) or 0)
        it["w_kw"] = kw
        p = it.get("ai_p")
        score = 0.6 * kw + (6 * p if p is not None else 2)
        if it.get("ai_topic") == "fed_us":
            score += 1.5                      # model underrates global macro; keep one Fed/US item alive
        if PROMO.search(it.get("title", "")):
            score -= 5                        # "stocks/ETFs to buy" pitches
        it["w"] = round(score, 2)
        tag = TAG.get(it.get("ai_topic"))
        tags = it.get("tags") or []
        if tag and tag not in tags:
            it["tags"] = [tag] + tags
    items.sort(key=lambda x: x.get("w", 0), reverse=True)
    data["items"] = items
    data["ranked_by"] = MODEL
    json.dump(data, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"news_rank: {ok}/{len(items)} headlines scored by {MODEL}")
    return True

if __name__ == "__main__":
    run()
