# Alpha Intel Desk: news_odds.py (Dec 26, 2026, owner). "Live odds beside each headline".
# Runs after match_markets.py and warroom.py in every "Update markets" run. For each headline in desk.json (the news line and
# Conflict Radar) it looks for an open market about the same thing and adds "odds": {t, p, site, url}. The page shows it next to
# the headline and puts headlines with a market first.
# Strict on purpose: a wrong market beside a headline is worse than none. A match needs BOTH
#   - the same names (country, person, company), and every named place in the market must be in the headline, and
#   - the same topic (strike, ceasefire, rate decision...), from TOPICS below.
# Never raises: a problem here only means headlines without odds.
import json, re, time
from datetime import datetime

# name -> words that mean it. "main" names can carry a match; US and Trump are in too many headlines to count by themselves.
NAMES = {
    "iran": r"iran\w*|tehran|khamenei", "israel": r"israel\w*|idf", "gaza": r"gaza\w*|hamas", "lebanon": r"leban\w*|beirut|hezbollah",
    "ukraine": r"ukrain\w*|kyiv|zelensk\w*", "russia": r"russia\w*|moscow|kremlin|putin", "cuba": r"cuba\w*|havana", "venezuela": r"venezuel\w*|maduro|caracas",
    "china": r"chin(a|ese)|beijing|xi jinping", "taiwan": r"taiwan\w*", "northkorea": r"north korea\w*|pyongyang|kim jong\W?un", "india": r"india\w*|modi",
    "pakistan": r"pakistan\w*", "yemen": r"yemen\w*|houthis?", "saudi": r"saudi\w*|riyadh", "syria": r"syria\w*", "iraq": r"iraq\w*", "nato": r"nato",
    "poland": r"poland|polish", "greenland": r"greenland\w*", "turkey": r"turk(ey|ish)|erdogan", "hormuz": r"hormuz", "france": r"france|french|macron", "uk": r"uk|britain|british|starmer",
    "eu": r"eu|european union|finland|finnish|estonia\w*|latvia\w*|lithuania\w*|poland|polish|romania\w*|sweden|swedish|denmark|danish",      # Dec 27: "attack on an EU country" is not a story about Kyiv
    "germany": r"german\w*|merz", "japan": r"japan\w*", "mexico": r"mexic\w*|sheinbaum", "canada": r"canad\w*|carney", "brazil": r"brazil\w*|lula",
    "fed": r"fed|federal reserve|fomc|powell|warsh", "netanyahu": r"netanyahu", "eisenkot": r"eisenkot", "hegseth": r"hegseth", "rubio": r"rubio", "vance": r"vance", "newsom": r"newsom",
    "lisacook": r"lisa cook", "openai": r"openai|altman", "anthropic": r"anthropic", "nvidia": r"nvidia|jensen huang", "tesla": r"tesla", "spacex": r"spacex|starship", "apple": r"apple",
    "bitcoin": r"bitcoin|btc", "ethereum": r"ethereum|ether", "supremecourt": r"supreme court", "opec": r"opec", "cpi": r"cpi|consumer price\w*|inflation", "jobs": r"payrolls?|jobs report|unemployment|employment situation|jobless",
    "gas": r"gas prices?|gasoline", "oil": r"oil prices?|crude|brent|wti", "epstein": r"epstein", "tiktok": r"tiktok", "shutdown": r"shutdown"}
PLACES = {"eu", "iran", "israel", "gaza", "lebanon", "ukraine", "russia", "cuba", "venezuela", "china", "taiwan", "northkorea", "india", "pakistan", "yemen", "saudi", "syria", "iraq",
          "poland", "greenland", "turkey", "france", "uk", "germany", "japan", "mexico", "canada", "brazil", "hormuz", "nato"}
SELF = {"cpi": "inflation", "jobs": "jobs", "gas": "fuel", "oil": "fuel", "shutdown": "shutdown"}     # the name is the topic
TOPICS = {
    "force": r"strikes? (on|in|against|cuba|iran)|strike|striking|airstrikes?|attack\w*|military (action|activity|strike|clash|force|intervention|operation)|invasion|war|clash\w*|missiles?|troops|bomb\w*|drones?",
    "invade": r"invad\w*|invasion|ground (troops|forces|war)|military (action|strikes?|operation|intervention)|strikes? on",
    "truce": r"cease-?fires?|truce|peace (deal|agreement|talks|plan)", "nuclear": r"nuclear (deal|talks|agreement)|uranium|enrich\w*", "regime": r"regime (falls?|change|collapse|is|out)|regime's|uprising|overthrow\w*|topple\w*",
    "blockade": r"blockade\w*|fuel shipment|tankers? seiz\w*", "out": r"out as (prime|president|leader|secretary|fed|likud|premier|supreme|nvidia|ceo|chair)\w*|resign\w*|step(s|ping)? down|oust\w*|sacked|fired by|no.confidence", "arrest": r"arrested|arrest warrant|indict\w*|extradit\w*",
    "election": r"election|elections|vote[sd]?|ballot|nominee|primary|polls?|runoff", "rates": r"rate (cuts?|hikes?|decision)|rates?|bps|fomc|dissent\w*|monetary policy|minutes", "inflation": r"cpi|inflation|consumer price\w*",
    "jobs": r"payrolls?|unemployment|jobs report|employment situation|jobless", "fuel": r"gas prices?|gasoline|oil prices?|crude|brent|wti", "shutdown": r"shutdown", "impeach": r"impeach\w*",
    "tariff": r"tariffs?", "ipo": r"ipo|valuation|public offering|goes? public", "diplomacy": r"(re)?opens? (its |an |the )?embassy|diplomatic (ties|relations|meeting)|normaliz\w*|(peace|nuclear|direct) talks", "visit": r"visits?|summit|meets? (with|in)|meeting",
    "launch": r"launch\w*", "ndaa": r"ndaa|defense bill", "veto": r"veto\w*", "price": r"prices?|all.time high|record high|falls below|hits \$|tops \$|plung\w+|surg\w+|slump\w*|rall(y|ies)"}
NX = {k: re.compile(r"\b(?:%s)\b" % v, re.I) for k, v in NAMES.items()}
TX = {k: re.compile(r"\b(?:%s)\b" % v, re.I) for k, v in TOPICS.items()}
PEOPLE = {"netanyahu", "eisenkot", "hegseth", "rubio", "vance", "newsom", "lisacook", "epstein"}      # a market about a person needs that person in the headline
HYPE = {"price": {"bitcoin", "ethereum", "oil", "gas"}}          # "price" only counts for things that have one
NOT_OUR_STORY = re.compile(r"\b(opinion|review|pitch|player|recap|quiz|podcast|photos?|world cup|football|soccer|film|movie|box office)\b", re.I)


def tags(s):
    n = {k for k, r in NX.items() if r.search(s)}
    t = {k for k, r in TX.items() if r.search(s)}
    t |= {SELF[x] for x in n if x in SELF}
    if re.search(r"\binvades?\b", s, re.I):
        t.discard("force")                                       # an "invade" market needs more than an attack in the headline
    if "price" in t and not n & HYPE["price"]:
        t.discard("price")
    return n, t


def load(f, d):
    try:
        return json.load(open(f))
    except Exception:
        return d


def ts(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0


def question(title, outcome):
    """The market's question in one short line, with its date or option filled in."""
    t, o = (title or "").strip(), (outcome or "").strip()
    if " · " in t:                                                # the heat map writes "Question by...? · December 31"
        t, o = t.split(" · ", 1)
        t = re.sub(r"\s*\([^)]*\)$", "", t)
    if not o or o == "Yes":
        return t
    if re.search(r"_{2,}", t):
        return re.sub(r"_{2,}", o, t)
    if re.search(r"\s*(\.{3}|…)\??$", t):
        return re.sub(r"\s*(\.{3}|…)\??$", " " + o + "?", t)
    return t.rstrip("?") + ": " + o


def markets(now):
    """Every open matched market, with one price: Alpha Arcade when it traded in the last 2 days, else the busiest site."""
    import private_topics, rules_check
    last, out = load("alpha_trades.json", {}), []
    for m in load("matches.json", {}).get("matches") or []:
        t, o, pr, st = m.get("title") or "", m.get("outcome") or "", m.get("prices") or {}, m.get("sites") or {}
        if ts(m.get("close")) < now or private_topics.is_private(t, o) or any("sport" in str(c).lower() for c in m.get("categories") or []):
            continue
        pick, best = None, -1
        for s in ("polymarket", "kalshi"):
            v = float((st.get(s) or {}).get("volume24h") or 0)
            if pr.get(s) is not None and (st.get(s) or {}).get("url") and v > best:
                pick, best = s, v
        a = (st.get("alpha") or {}).get("url")
        at = (last.get(a) or {}).get("last") if a else None
        if a and pr.get("alpha") is not None and at and now - at < 2 * 86400:
            pick = "alpha"
        if not pick or not 1 <= pr[pick] <= 99:
            continue
        add(out, question(t, o), pr[pick], pick, st[pick]["url"], ts(m.get("close")), best)
    for h in load("warroom.json", {}).get("hotspots") or []:           # the heat map's own markets, some of them on one site only
        for m in ((h.get("markets") or {}).get("alpha") or []) + ((h.get("markets") or {}).get("other") or []):
            if m.get("price") is not None and (m.get("vol") or 0) >= 100 and not private_topics.is_private(m.get("title") or ""):
                add(out, question(m.get("title"), m.get("move_opt")), m["price"], m.get("site"), m.get("url"), now + 200 * 86400, m["vol"])
    return out


def add(out, q, p, site, url, close, vol):
    if re.search(r"(\.{3}|…|_{2,})\??$", q) or not 1 <= p <= 99 or not str(url).startswith("https://"):     # no date filled in = unclear question
        return
    n, k = tags(q)
    if n and k:
        out.append({"t": q, "p": round(p, 1), "site": site, "url": url, "n": n, "k": k, "close": close, "vol": vol})


def find(head, mk):
    if NOT_OUR_STORY.search(head):
        return None
    n, k = tags(re.sub(r"^.{0,30}\b(live|live updates)\s*:", "", head, flags=re.I))      # "Iran war live:" is a page name, not the story
    best = None
    for m in mk:
        same, topic = n & m["n"], k & m["k"]
        if not same or not topic or (m["n"] & (PLACES | PEOPLE)) - n:   # a place or person in the market that the headline never mentions: other story
            continue
        if topic == {"visit"} and len(same) < 2:
            continue
        s = (len(same) + 2 * len(topic) - .5 * len(m["k"] - k), -m["close"], m["vol"])     # closest topic, then the one settling soonest
        if best is None or s > best[0]:
            best = (s, m)
    return best and {x: best[1][x] for x in ("t", "p", "site", "url")}


def main():
    d, mk = load("desk.json", None), markets(time.time())
    if not d:
        return
    c = {}
    for key in ("news", "conflict"):
        for x in d.get(key) or []:
            x.pop("odds", None)
            o = find(x.get("title") or "", mk)
            if o:
                x["odds"] = o
        c[key] = "%d of %d" % (sum("odds" in x for x in d.get(key) or []), len(d.get(key) or []))
    json.dump(d, open("desk.json", "w"), indent=1, ensure_ascii=False)
    print("News odds:", c, "from", len(mk), "markets")
    for x in (d.get("news") or []) + (d.get("conflict") or []):
        if "odds" in x:
            print("  ", x["title"][:90], "->", x["odds"]["t"][:80], x["odds"]["p"], x["odds"]["site"])


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print("News odds skipped:", err)
