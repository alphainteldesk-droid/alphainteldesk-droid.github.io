# Alpha Intel Desk: builds desk.json for the "Live Intel Desk" screens on the homepage banner.
# Markets (delayed quotes), oil, DXY, 10-year, VIX, crypto, Google Trends (US + UK)
# and Conflict Radar (world conflict headlines from Google News, tagged by region).
# Public data only. Runs every hour from the Update markets workflow.
import json, re, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

UA = {"User-Agent": "Mozilla/5.0 (AlphaIntelDesk/1.0)"}

def get(url, raw=False):
    req = urllib.request.Request(url, headers=UA)
    data = urllib.request.urlopen(req, timeout=30).read()
    return data if raw else json.loads(data)

# name shown on the desk -> Yahoo Finance symbol
QUOTES = [("dow", "^DJI"), ("sp500", "^GSPC"), ("nasdaq", "^IXIC"), ("vix", "^VIX"), ("brent", "BZ=F"),
          ("wti", "CL=F"), ("dxy", "DX-Y.NYB"), ("tnx", "^TNX"), ("gold", "GC=F")]

def quote(sym):
    s = urllib.request.quote(sym)
    for host in ("query1", "query2"):
        try:
            m = get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{s}?range=1d&interval=5m")
            m = m["chart"]["result"][0]["meta"]
            price = float(m["regularMarketPrice"])
            prev = float(m.get("chartPreviousClose") or m.get("previousClose") or price)
            if sym == "^TNX" and price > 20:   # older feeds give yield x10
                price, prev = price / 10, prev / 10
            return {"price": round(price, 4), "change": round((price - prev) / prev * 100, 2) if prev else 0,
                    "time": datetime.fromtimestamp(m["regularMarketTime"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        except Exception as err:
            last = err
    print("Quote", sym, "failed:", last)
    return None

def crypto():
    d = get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,algorand"
            "&vs_currencies=usd&include_24hr_change=true")
    out = {}
    for key, cid in (("btc", "bitcoin"), ("eth", "ethereum"), ("algo", "algorand")):
        c = d.get(cid) or {}
        if "usd" in c:
            out[key] = {"price": c["usd"], "change": round(c.get("usd_24h_change") or 0, 2)}
    return out

def trends(geo, n=3):
    root = ET.fromstring(get(f"https://trends.google.com/trending/rss?geo={geo}", raw=True))
    return [{"geo": "UK" if geo == "GB" else geo, "title": (i.findtext("title") or "").strip()}
            for i in root.iter("item")][:n]

# ---------- Conflict Radar ----------
CONFLICT_Q = ("(war OR military OR troops OR missile OR airstrike OR drone OR ceasefire OR invasion OR "
              "sanctions OR clashes OR insurgents OR shelling OR \"peace talks\" OR coup OR \"naval drills\" OR blockade OR "
              "cyberattack OR \"cyber attack\" OR hackers OR ransomware) when:1d")   # Nov 25 (James): + cyber incidents
CONFLICT_WORDS = ("war", "military", "troops", "missile", "strike", "drone", "ceasefire", "invasion", "invade",
                  "sanction", "clash", "attack", "shelling", "peace", "coup", "army", "navy", "rebel", "militant",
                  "hostage", "nuclear", "border", "offensive", "bomb", "killed", "forces", "drill", "naval",
                  "warship", "tension", "blockade", "escalat", "retaliat", "occupation",
                  "cyber", " hack", "ransomware", "malware", "ddos", "data breach")   # Nov 25 (James): cyber incidents
NOT_CONFLICT = ("nfl", "nba", "mlb", "nhl", "game", "season", "coach", "box office", "movie", "trailer",
                "video game", "star wars", "price war", "culture war", "bidding war", "recipe", "stock",
                "holy war", "rivalry", "podcast", "lifestyle", "fashion", "album", "byu", "playoff", "tournament",
                "life hack", "lifehack", "hackathon",
                # Dec 13: home-front military admin and feature pieces, not conflict (tuition cuts, base schools,
                # campus research, memorial honours, interviews about past events)
                # ("school" alone stays allowed: "airstrike hits school" is real conflict news)
                "tuition", "base schools", "scholarship", "first responder", "veterans day",
                "[interview]", "[opinion]", "(opinion)", "opinion:",
                # Dec 13 (James): consumer / hobby drones and gadget shopping, not conflict (Amazon Ring's indoor
                # security drone). Words like "deal", "review" and "amazon" stay allowed: "ceasefire deal", "Pentagon
                # review", "Amazon hit by cyberattack" are real.
                "amazon ring", "ring's", "home security", "smart home", "indoor drone", "drone delivery",
                "delivery drone", "drone show", "light show", "drone racing", "hobbyist", "camera drone", "selfie",
                "gift guide", "black friday", "cyber monday", "prime day", "unboxing", "best drones", "dji mini",
                # Dec 17 (James: "refine the filter for actual conflicts"): crime, traffic, ceremonies and home-front
                # military admin/culture stories that slipped through ("home invasion", traffic "sanctions",
                # "Military Appreciation Day", enlistment oaths, an armed forces "cultural overhaul")
                "home invasion", "burglar", "robbery", "carjack", "homeowner", "hit-and-run", "motorist", "impaired",
                "driving", "dui", "arrested in", "appreciation day", "appreciation month", "city council", "parade",
                "ceremony", "commemorat", "enlistment", "oath", "recruiting", "recruitment", "bootcamp", "boot camp",
                "cultural overhaul", "rebranding", "decoloni", "declonis", "haircut", "uniform policy", "[image")
# Paywalled outlets: their links make visitors pay, so the radar only shows free-to-read sources.
PAYWALLED = ("wsj.com", "washingtonpost.com", "nytimes.com", "bloomberg.com", "ft.com", "economist.com",
             "theatlantic.com", "barrons.com", "thetimes.co.uk", "thetimes.com", "telegraph.co.uk", "haaretz.com",
             "newyorker.com", "foreignaffairs.com", "foreignpolicy.com", "businessinsider.com", "theinformation.com",
             "latimes.com", "bostonglobe.com", "wired.com", "spectator.co.uk", "asia.nikkei.com", "scmp.com",
             "japantimes.co.jp", "seekingalpha.com", "marketwatch.com", "thetimes.co.uk", "newstatesman.com",
             "nationalreview.com", "thediplomat.com", "stratfor.com", "janes.com")
PAYWALLED_NAMES = ("wsj", "wall street journal", "washington post", "new york times", "nytimes", "bloomberg",
                   "financial times", "the economist", "the atlantic", "barron", "the times", "telegraph",
                   "haaretz", "new yorker", "foreign affairs", "foreign policy", "business insider",
                   "the information", "los angeles times", "boston globe", "wired", "the spectator",
                   "nikkei", "south china morning post", "japan times", "seeking alpha", "marketwatch")


# Dec 17 (James): a headline that names no conflict region must carry a hard conflict word to stay on the radar.
# Region-less items were almost all noise (US home-front admin, crime, ceremonies); real ones say missile, airstrike...
HARD = re.compile(r"\b(missiles?|air ?strikes?|drone strikes?|shell(?:ed|ing)|warships?|(?<!home )invasion|invade[sd]?|coup|"
                  r"blockade|ceasefire|truce|cyber ?attacks?|ransomware|insurgen\w*|militants?|hostages?|troops|naval|"
                  r"frontline|front line|war ?zone|mobiliz\w*|escalat\w*|retaliat\w*)\b")
TOPUP_STRONG = re.compile(r"\b(wars?|missiles?|air ?strikes?|strikes?|drones?|ceasefire|truce|troops|shell(?:s|ed|ing)|drills?|invasion|invade[sd]?|"
                          r"military|army|navy|attacks?|bomb\w*|blockade|sanctions?|rebels?|militants?|hostages?|"
                          r"nuclear|coup|warships?|offensive|frontline|front line|insurgen\w*|escalat\w*)\b")
TOPUP_NOT = re.compile(r"(?i)turf war|gang|police|shooting|trade deal|strikes? (?:a )?deal|strike action|workers|"
                       r"border patrol|off-duty|helicopter crash|plane crash|sculpture|money man|fire drill|earthquake drill")
_KEY_STOP = {"after", "from", "with", "says", "said", "over", "into", "amid", "that", "this", "their", "they", "have",
             "been", "were", "will", "what", "when", "more", "than", "about", "news", "live", "update", "updates"}


def story_key(low):
    """Dec 13 (James: "tighten"): word roots of a headline, so the same story told two ways counts as one
    ("Gaza baby saved by C-section after Israeli airstrike kills mother" = "Gaza doctors save baby ... killed in
    Israeli air strike"). First 4 letters of each word (save/saved, kill/kills/killed), "air strike" = "airstrike"."""
    low = re.sub(r"\bair strikes?\b", "airstrike", low)
    return {w[:4] for w in re.findall(r"[a-z]{4,}", low) if w not in _KEY_STOP}


SOCIAL = {"facebook", "instagram", "x", "x.com", "twitter", "tiktok", "linkedin", "threads", "reddit", "youtube"}


def paywalled(domain, name):
    d, nm = (domain or "").lower(), (name or "").lower().strip()
    return any(d == p or d.endswith("." + p) for p in PAYWALLED) or any(nm == p or nm.startswith(p) for p in PAYWALLED_NAMES)


REGIONS = [  # first match wins
    ("MDE", "israel gaza hamas hezbollah lebanon iran iraq syria yemen houthi saudi qatar jordan red sea "
            "west bank tehran tel aviv iranian israeli palestinian lebanese syrian yemeni iraqi saudi"),
    ("EUR", "ukraine russia kremlin kyiv moscow putin zelensky nato poland belarus moldova serbia kosovo "
            "baltic europe eu ukrainian russian polish belarusian serbian european"),
    ("ASIA", "china taiwan beijing korea pyongyang japan india modi pakistan kashmir afghanistan myanmar "
             "philippines south china sea thailand cambodia chinese taiwanese korean japanese indian pakistani afghan"),
    ("AFR", "sudan congo somalia ethiopia nigeria sahel mali niger libya burkina kenya chad sudanese somali "
            "ethiopian nigerian congolese libyan"),
    ("AMER", "venezuela cuba mexico cartel haiti colombia ecuador brazil panama canada pentagon "
             "venezuelan cuban mexican haitian colombian united states u.s. us "),
]


def conflict(n=12):
    q = CONFLICT_Q + "".join(" -site:" + s for s in ("wsj.com", "washingtonpost.com", "nytimes.com", "bloomberg.com", "ft.com"))
    url = ("https://news.google.com/rss/search?q=" + urllib.request.quote(q) +
           "&hl=en-US&gl=US&ceid=US:en")
    root = ET.fromstring(get(url, raw=True))
    out, seen = [], []
    for i in root.iter("item"):
        full = (i.findtext("title") or "").strip()
        title, _, source = full.rpartition(" - ")
        title = title or full
        src = i.find("source")
        domain = urllib.parse.urlparse(src.get("url") or "").netloc if src is not None else ""
        if src is not None and (src.text or "").strip():
            source = src.text
        if paywalled(domain, source):
            continue                                     # skip paywalled outlets: links must be free to read
        # Dec 13: social-media posts aren't articles (Facebook captions with hashtags, a 3-week-old reshared NYT link)
        if (source or "").strip().lower() in SOCIAL or any(d in domain for d in ("facebook.", "instagram.", "tiktok.",
                                                                                 "linkedin.", "threads.", "reddit.")):
            continue
        try:
            from email.utils import parsedate_to_datetime
            if (datetime.now(timezone.utc) - parsedate_to_datetime(i.findtext("pubDate") or "")).total_seconds() > 2 * 86400:
                continue                                 # older than 2 days: Google News sometimes slips old items in
        except Exception:
            pass
        if "#" in title or "visitlink.me" in title or len(title) > 220:
            continue                                     # a post caption, not a headline
        low = " " + title.lower().replace("\u2019", "'") + " "   # curly apostrophe = straight
        if not any(w in low for w in CONFLICT_WORDS) or any(w in low for w in NOT_CONFLICT):
            continue
        ws = story_key(low)                              # same story, different headline? skip it
        if any(len(ws & k) >= 0.5 * min(len(ws), len(k)) for k in seen if k):
            continue
        region = next((r for r, words in REGIONS if any(re.search(r"\b" + re.escape(w) + r"(?:\b|['\u2019]s)", low)
                                                         for w in words.split())), "WORLD")
        if region == "WORLD" and not HARD.search(low):
            continue                                     # Dec 17: no region named and no hard conflict word = not conflict news
        seen.append(ws)
        out.append({"region": region, "title": title, "source": source.strip(),
                    "url": (i.findtext("link") or "").strip(), "time": (i.findtext("pubDate") or "").strip()})
        if len(out) >= n:
            break
    if len(out) < n:
        # Dec 13: Google News' "when:1d" often hands back weeks-old stories (Oct 30, Nov 20 items showed as live). With
        # the 2-day rule above, top the radar up from the free world feeds the news line already reads, newest first.
        from email.utils import parsedate_to_datetime, format_datetime
        extra = []
        for src_name, feed in (("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml"),
                               ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
                               ("The Guardian", "https://www.theguardian.com/world/rss"),
                               ("DW", "https://rss.dw.com/xml/rss-en-world"),
                               ("NPR", "https://feeds.npr.org/1004/rss.xml")):
            try:
                froot = ET.fromstring(get(feed, raw=True))
            except Exception as err:
                print("Conflict Radar top-up feed failed:", feed, err)
                continue
            for i in froot.iter("item"):
                title = (i.findtext("title") or "").strip()
                try:
                    when = parsedate_to_datetime(i.findtext("pubDate") or "")
                    if (datetime.now(timezone.utc) - when).total_seconds() > 2 * 86400:
                        continue
                except Exception:
                    continue
                low = " " + title.lower().replace("\u2019", "'") + " "
                if not TOPUP_STRONG.search(low) or TOPUP_NOT.search(low) or any(w in low for w in NOT_CONFLICT):
                    continue                     # whole words only ("warning" is not "war"), no crime / trade stories
                if not any(re.search(r"\b" + re.escape(w) + r"(?:\b|'s)", low) for r, ws_ in REGIONS[:4]
                           for w in ws_.split()) and not re.search(r"\b(nato|pentagon|venezuela|cuba|cartel|houthis?)\b", low):
                    continue                     # must name a conflict region (US-only stories stay out)
                extra.append((when, src_name, title, (i.findtext("link") or "").strip().split("?")[0], low))
        for when, src_name, title, link, low in sorted(extra, key=lambda x: x[0], reverse=True):
            ws = story_key(low)
            if any(len(ws & k) >= 0.5 * min(len(ws), len(k)) for k in seen if k):
                continue
            seen.append(ws)
            region = next((r for r, words in REGIONS if any(re.search(r"\b" + re.escape(w) + r"(?:\b|['\u2019]s)", low)
                                                             for w in words.split())), "WORLD")
            out.append({"region": region, "title": title, "source": src_name, "url": link,
                        "time": format_datetime(when.astimezone(timezone.utc), usegmt=True)})
            if len(out) >= n:
                break
        print("Conflict Radar: %d headlines (%d topped up from world feeds)" % (len(out), sum(1 for x in out if x["source"] in
              ("BBC", "Al Jazeera", "The Guardian", "DW", "NPR") and "news.google" not in x["url"])))
    return out


# LATEST news line (Nov 10): several free-to-read sources merged, newest first, market-relevant only.
NEWS_FEEDS = [
    ("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("BBC", "https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml"),
    ("BBC", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("CNBC", "https://www.cnbc.com/id/100003114/device/rss/rss.html"),
    ("CNBC", "https://www.cnbc.com/id/10000664/device/rss/rss.html"),
    ("CNBC", "https://www.cnbc.com/id/10000113/device/rss/rss.html"),
    ("The Hill", "https://thehill.com/news/feed/"),
    ("NPR", "https://feeds.npr.org/1001/rss.xml"),
    ("NPR", "https://feeds.npr.org/1014/rss.xml"),
    ("Fox News", "https://moxie.foxnews.com/google-publisher/politics.xml"),   # Nov 12: balances NPR
    ("Fox News", "https://moxie.foxnews.com/google-publisher/world.xml"),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),               # Nov 13: overnight / weekend coverage
    ("The Guardian", "https://www.theguardian.com/world/rss"),
    ("The Guardian", "https://www.theguardian.com/business/rss"),
    ("DW", "https://rss.dw.com/xml/rss-en-world"),
]
# Dec 26 (James): official releases, straight from the source. They skip the word filter: every one of them can move a market.
OFFICIAL_FEEDS = [
    ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_monetary.xml"),
    ("Federal Reserve", "https://www.federalreserve.gov/feeds/speeches.xml"),
]
NEWS_SKIP = ("/pro/", "investingclub", "/select/", "/video/", "/sounds/", "/iplayer/", "/live/")
# Only headlines about things prediction markets trade on (politics, economy, markets, crypto, conflict, big tech)
NEWS_RELEVANT = re.compile(r"\b(" + "|".join([
    "trump", "biden", "vance", "harris", "newsom", "congress", "senate", "senator", "house", "speaker", "election",
    "vote", "voters", "ballot", "poll", "impeach\\w*", "supreme court", "court", "judge", "ruling", "white house",
    "pentagon", "hegseth", "rubio", "governor", "mayor", "shutdown", "budget", "bill", "law", "tariffs?", "trade",
    "fed", "federal reserve", "powell", "rates?", "inflation", "cpi", "jobs", "unemployment", "economy", "gdp",
    "recession", "stocks?", "markets?", "dow", "s&p", "nasdaq", "shares", "earnings", "ipo", "bonds?", "treasury",
    "dollar", "oil", "opec", "gold", "bitcoin", "crypto\\w*", "ethereum", "bank", "banks", "layoffs", "merger",
    "ai", "openai", "anthropic", "nvidia", "apple", "tesla", "musk", "google", "microsoft", "amazon", "meta",
    "war", "strikes?", "missiles?", "drone", "ceasefire", "troops", "military", "nato", "sanctions", "nuclear",
    "iran", "israel", "gaza", "hamas", "hezbollah", "ukraine", "russia", "putin", "zelensky", "china", "xi",
    "taiwan", "north korea", "venezuela", "cuba", "mexico", "india", "pakistan", "saudi", "hormuz", "oman"]) + r")\b", re.I)


def news(n=15, per_source=6):
    """Market-relevant headlines (free to read) for the LATEST line under the ticker. Newest first, last 24h."""
    from email.utils import parsedate_to_datetime
    items, seen = [], set()
    official = {u for _, u in OFFICIAL_FEEDS}
    for src, url in OFFICIAL_FEEDS + NEWS_FEEDS:
        try:
            root = ET.fromstring(get(url, raw=True))
        except Exception as err:
            print("News feed failed:", url, err)
            continue
        for i in root.iter("item"):
            title = (i.findtext("title") or "").strip()
            link = (i.findtext("link") or "").strip()
            try:
                when = parsedate_to_datetime(i.findtext("pubDate") or "")
            except Exception:
                continue
            key = title.lower()
            if not title or key in seen or any(x in link for x in NEWS_SKIP) or not (url in official or NEWS_RELEVANT.search(title)):
                continue
            if (datetime.now(timezone.utc) - when).total_seconds() > 86400:
                continue
            seen.add(key)
            items.append({"title": title, "url": link.split("?")[0], "src": src,
                          "time": when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    try:                                             # CPI and jobs numbers on release day (the BLS feed refuses robots; its data service doesn't)
        import bls_news
        items += bls_news.items()
    except Exception as err:
        print("BLS numbers skipped:", err)
    items.sort(key=lambda x: x["time"], reverse=True)
    out, count = [], {}
    for x in items:                                  # no single source takes over the line
        if count.get(x["src"], 0) < per_source:
            out.append(x)
            count[x["src"]] = count.get(x["src"], 0) + 1
    print("News:", {s: c for s, c in count.items()}, "kept of", len(items), "relevant")
    return out[:n]


out = {"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "quotes": {}}
for name, sym in QUOTES:
    q = quote(sym)
    if q:
        out["quotes"][name] = q
for key, fn in (("crypto", crypto), ("trends_us", lambda: trends("US", 5)), ("trends_uk", lambda: trends("GB", 5)),
                ("conflict", conflict), ("news", news)):
    try:
        out[key] = fn()
    except Exception as err:
        print(key, "failed:", err)
        out[key] = {} if key == "crypto" else []
if not out.get("conflict"):                     # keep the last good headlines if Google News fails
    try:
        out["conflict"] = json.load(open("desk.json")).get("conflict", [])
    except Exception:
        out["conflict"] = []

for key in ("news",):           # keep the last good headlines if the feeds fail
    if not out.get(key):
        try:
            out[key] = json.load(open("desk.json")).get(key, [])
        except Exception:
            out[key] = []

# Interleave US and UK trends: US, UK, US, UK...
out["trends"] = [t for pair in zip(out.pop("trends_us"), out.pop("trends_uk")) for t in pair]

with open("desk.json", "w") as fh:
    json.dump(out, fh, indent=1, ensure_ascii=False)
print("Wrote desk.json:", len(out["quotes"]), "of", len(QUOTES), "quotes |",
      len(out["crypto"]), "crypto |", len(out["trends"]), "trends |", len(out["conflict"]), "conflict headlines |", len(out.get("news", [])), "news headlines")
