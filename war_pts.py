"""Dec 27, 2026 (owner): WHERE things are happening, for the regional maps on the Intel Hub (war_pts.json).

The heat map already downloads these with their coordinates and only counted them. Here they are kept:
  ev - conflict reports by town, last 24 h: GDELT events (show of force, assault, fighting, mass violence) placed in a city
       or town. Events GDELT could only place in a whole country or province are left out (they'd pile up in its middle).
       Counted as different articles, state-run outlets left out. Each town keeps links to stories from outlets in NAMES. These are automated readings of the news, not confirmed attacks.
  fi - satellite fire/heat spots (NASA FIRMS), last 24 h, grouped. Farm burning and gas flares show up too.
  ac - military planes at the last update (adsb.lol + adsb.fi): type and position rounded to 0.1 degrees, no identities.
war_pts_state.json holds the last 24 h of reports between runs. Never raises: a failure leaves the maps without dots.
"""
import json
import re
import time
import urllib.parse

OUT, STATE = "war_pts.json", "war_pts_state.json"
KEEP = 24 * 3600
_new, _fires, _planes = {}, {}, {}
_seen = set()


# outlets whose stories we link from the map (a town's card); everything else is only counted
NAMES = {"nytimes.com": "New York Times", "washingtonpost.com": "Washington Post", "wsj.com": "Wall Street Journal", "foxnews.com": "Fox News", "cnn.com": "CNN", "nbcnews.com": "NBC News",
         "cbsnews.com": "CBS News", "abcnews.go.com": "ABC News", "abcnews.com": "ABC News", "npr.org": "NPR", "apnews.com": "AP News", "reuters.com": "Reuters", "bbc.com": "BBC", "bbc.co.uk": "BBC", "aljazeera.com": "Al Jazeera",
         "theguardian.com": "The Guardian", "independent.co.uk": "The Independent", "telegraph.co.uk": "The Telegraph", "news.sky.com": "Sky News", "france24.com": "France 24", "dw.com": "DW", "politico.com": "Politico", "politico.eu": "Politico Europe",
         "thehill.com": "The Hill", "axios.com": "Axios", "newsweek.com": "Newsweek", "usatoday.com": "USA Today", "nypost.com": "New York Post", "bloomberg.com": "Bloomberg", "cnbc.com": "CNBC", "upi.com": "UPI", "pbs.org": "PBS",
         "timesofisrael.com": "Times of Israel", "jpost.com": "Jerusalem Post", "haaretz.com": "Haaretz", "ynetnews.com": "Ynet", "middleeasteye.net": "Middle East Eye", "arabnews.com": "Arab News", "thenationalnews.com": "The National",
         "lorientlejour.com": "L'Orient-Le Jour", "iranintl.com": "Iran International", "kyivindependent.com": "Kyiv Independent", "kyivpost.com": "Kyiv Post", "ukrinform.net": "Ukrinform", "themoscowtimes.com": "Moscow Times", "rferl.org": "Radio Free Europe",
         "dawn.com": "Dawn", "tribune.com.pk": "Express Tribune", "thehindu.com": "The Hindu", "hindustantimes.com": "Hindustan Times", "indianexpress.com": "Indian Express", "timesofindia.indiatimes.com": "Times of India", "ndtv.com": "NDTV",
         "scmp.com": "South China Morning Post", "taipeitimes.com": "Taipei Times", "focustaiwan.tw": "Focus Taiwan", "inquirer.net": "Inquirer", "rappler.com": "Rappler", "koreaherald.com": "Korea Herald", "koreatimes.co.kr": "Korea Times",
         "japantimes.co.jp": "Japan Times", "miamiherald.com": "Miami Herald", "cibercuba.com": "CiberCuba", "14ymedio.com": "14ymedio", "diariodecuba.com": "Diario de Cuba",
         "balkaninsight.com": "Balkan Insight", "sarajevotimes.com": "Sarajevo Times", "oc-media.org": "OC Media", "civil.ge": "Civil Georgia", "dailysabah.com": "Daily Sabah", "hurriyetdailynews.com": "Hurriyet Daily News", "news.err.ee": "ERR News",
         "madamasr.com": "Mada Masr", "egyptindependent.com": "Egypt Independent", "libyaobserver.ly": "Libya Observer", "libyaherald.com": "Libya Herald", "al-monitor.com": "Al-Monitor", "sudantribune.com": "Sudan Tribune", "dabangasudan.org": "Radio Dabanga",
         "addisstandard.com": "Addis Standard", "garoweonline.com": "Garowe Online", "hiiraan.com": "Hiiraan Online", "punchng.com": "Punch", "premiumtimesng.com": "Premium Times", "vanguardngr.com": "Vanguard", "dailytrust.com": "Daily Trust",
         "clubofmozambique.com": "Club of Mozambique", "tolonews.com": "TOLOnews", "khaama.com": "Khaama Press", "thedailystar.net": "The Daily Star", "irrawaddy.com": "The Irrawaddy", "mizzima.com": "Mizzima", "bangkokpost.com": "Bangkok Post",
         "nationthailand.com": "The Nation Thailand", "khmertimeskh.com": "Khmer Times", "philstar.com": "Philippine Star", "gmanetwork.com": "GMA News", "thejakartapost.com": "Jakarta Post", "mexiconewsdaily.com": "Mexico News Daily",
         "borderreport.com": "Border Report", "haitiantimes.com": "Haitian Times", "allafrica.com": "AllAfrica", "eurasianet.org": "Eurasianet"}
_UP = {"us", "uk", "un", "eu", "idf", "irgc", "nato", "uae", "isis", "ai", "fbi", "cia", "icc", "ap", "gop", "nyc", "uss", "usaf", "ii", "tv", "fm", "pm", "mps", "mp", "rsf", "iaea"}
_LOW = {"a", "an", "the", "of", "in", "on", "at", "to", "for", "and", "or", "as", "by", "from", "with", "after", "over", "amid", "vs", "but", "near", "into"}


def outlet(url):
    d = re.sub(r"^https?://(?:www\.|edition\.|m\.|amp\.|english\.|eng\.)?", "", url or "").split("/")[0].split(":")[0].lower()
    while d:
        if d in NAMES:
            return NAMES[d]
        if d.count(".") < 2:
            return None
        d = d.split(".", 1)[1]
    return None


def headline(url):
    """The story's headline, read from its web address (GDELT gives no titles). None when the address has no words in it."""
    best = []
    url = urllib.parse.unquote(url or "").replace("\u2019", "")      # %e2%80%99 = an apostrophe
    for seg in re.sub(r"[?#].*", "", url or "").split("/")[3:]:
        seg = re.sub(r"\.(s?html?|php|aspx?|cms|ece|amp)$", "", seg.lower())
        w = [x for x in re.split(r"[-_]+", seg) if x]
        while w and (re.fullmatch(r"[0-9a-f]{6,}|\d{4,}|(?:rcna|idus|id|g|art|n)\w*\d\w*", w[-1])):
            w.pop()
        while w and re.fullmatch(r"\d{4,}|article|articles|news|story", w[0]):
            w.pop(0)
        if len(w) > len(best):
            best = w
    if len(best) < 5 or any(len(x) > 22 for x in best):
        return None
    t = " ".join(x.upper() if x in _UP else x if x in _LOW and i else x[:1].upper() + x[1:] for i, x in enumerate(best))
    return t[:150]


# Dec 31 (owner, news audit): words GDELT's place finder reads as a town. Shahed (the drone) -> a village in Iran, Zvezda
# (Russian TV / "star") -> a village in Ukraine, Fitna ("Fitna al-Khawarij", Pakistan's name for the TTP) -> a town in
# Pakistan, George Washington (the US carrier) -> a town in Cuba. The story still counts for the area; only the dot is skipped.
NOT_PLACES = {"shahed", "zvezda", "fitna", "george washington", "geran", "iskander", "kinzhal", "kalibr", "oreshnik", "tomahawk",
              "patriot", "storm shadow", "lancet", "bayraktar", "ronald reagan", "abraham lincoln", "gerald ford", "nimitz",
              "harry truman", "carl vinson", "theodore roosevelt", "dwight eisenhower"}


def event(hid, ts, geo_type, lat, lon, place, url, key=None):
    """One conflict event from a 15-minute file. geo_type: 3 = US city, 4 = city elsewhere."""
    if str(geo_type) not in ("3", "4") or not place or (hid, place, key or url) in _seen:
        return
    if _plain(place.split(",")[0]).strip() in NOT_PLACES:
        return
    _seen.add((hid, place, key or url))
    hour = str(int(ts) // 3600)
    p = _new.setdefault(hid, {}).setdefault(hour, {}).setdefault(place.split(",")[0].strip(), [round(lat, 3), round(lon, 3), 0, []])
    p[2] += 1
    if outlet(url) and headline(url) and len(p[3]) < 6:
        p[3].append([url, int(ts)])


def fires(hid, pts):
    _fires[hid] = pts


def planes(hid, pts):
    _planes[hid] = pts


def _group(pts, frame):
    """Fire spots grouped on a grid of about 1/70 of the area's width."""
    g = max(0.05, (frame[3] - frame[2]) / 70)
    c = {}
    for la, lo in pts:
        k = (round(la / g), round(lo / g))
        x = c.setdefault(k, [0, 0, 0])
        x[0] += la; x[1] += lo; x[2] += 1
    return [[round(a / n, 2), round(b / n, 2), n] for a, b, n in sorted(c.values(), key=lambda x: -x[2])[:90]]


ABOUT = re.compile(r"(?i)\b(strikes?|struck|attack\w*|kill\w*|war|wars|warship\w*|missiles?|drones?|militar\w*|militants?|militia\w*|troops?|forces|army|navy|naval|soldiers?|bomb\w*|blasts?|explo\w*|"
                   r"shell\w*|raid\w*|clash\w*|invasion|invad\w*|ceasefire|truce|hostages?|rockets?|airstrikes?|fighting|offensive|casualt\w*|dead|deadly|hezbollah\w*|hamas|houthis?|irgc|guantanamo|nuclear|sanctions?|troop|tanks?|jets?|air force|aggression)\b")


# Dec 31 (owner, news audit): opinion columns are not reports of fighting ("Has World War III already begun", a Cuba column
# placed in Gaza); a story naming ANOTHER watched area but not this town or area was placed here by mistake; strikes that
# aren't fighting (hunger strike, a court striking down a law) don't count.
OPINION = re.compile(r"(?i)/(?:opinions?|commentary|columns?|columnists?|editorials?|op-?eds?|views|perspectives?|analysis-opinion)/")


def _names(h, place, terms):
    t = " %s " % _plain(h)
    return any(" %s " % w in t for w in [_plain(place)] + [_plain(x).strip() for x in (terms or "").split(",")] if w.strip())


NOT_FIGHT = re.compile(r"(?i)\b(?:hunger|labou?r|general|rail|teachers?|doctors?|nurses?|workers?)[' ]?s? strikes?\b|\bstr(?:uck|ikes?) down\b|\bstrike (?:a |the )?deal\b")


def stories(urls, place, terms="", others=""):
    """Up to 4 linked stories for a town: newest first, ones naming the town ahead of the rest, one per outlet, no repeats.
    No opinion columns, no non-fighting strikes, none that name only another watched area."""
    key, out, seen, per = _plain(place), [], set(), set()
    rows = [(key in _plain(headline(u) or ""), t, u) for u, t in urls if ABOUT.search(headline(u) or "")
            and not OPINION.search(u) and not NOT_FIGHT.search(headline(u) or "")
            and (_names(headline(u), place, terms) or not _names(headline(u), "", others))]
    for named, t, u in sorted(rows, key=lambda r: (-r[0], -r[1])):
        o, h = outlet(u), headline(u)
        if not o or not h or o in per or h.lower()[:40] in seen:
            continue
        per.add(o)
        seen.add(h.lower()[:40])
        out.append([o, h, u, t])
    return out[:4]


_TITLES = {}                                    # url -> [real headline or "", time read]; kept in war_pts_state.json "_titles"


def real_titles(urls, budget=24, wait=5):
    """Dec 31 (owner, news audit): the story's real headline from its own page (og:title, else <title>), read once and
    kept 3 days. The address-based headline stays as the fallback when the site refuses or has no title."""
    import html as _h
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor
    todo = [u for u in dict.fromkeys(urls) if u not in _TITLES][:budget]

    def one(u):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (compatible; AlphaIntelDesk/1.0; +https://alphainteldesk.com)"})
            with urllib.request.urlopen(req, timeout=wait) as r:
                page = r.read(200000).decode("utf-8", "ignore")
        except Exception:
            return u, ""
        m = (re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']{8,300})', page, re.I)
             or re.search(r'<meta[^>]+content=["\']([^"\']{8,300})["\'][^>]+property=["\']og:title', page, re.I)
             or re.search(r"<title[^>]*>([^<]{8,300})</title>", page, re.I))
        t = re.sub(r"\s+", " ", _h.unescape(m.group(1))).strip() if m else ""
        t = re.sub(r"\s+[|\u2013\u2014-]\s+[^|\u2013\u2014-]{2,40}$", "", t)     # " | Al Jazeera", " - Reuters"
        return u, t[:200]
    if todo:
        with ThreadPoolExecutor(8) as ex:
            for u, t in ex.map(one, todo):
                _TITLES[u] = [t, int(time.time())]
        print("WR headlines read: %d new, %d found" % (len(todo), sum(1 for u in todo if _TITLES[u][0])))


def _plain(s):
    return re.sub(r"[^a-z ]", "", (s or "").lower())


def save(now, hotspots, show=None):
    """show = the ids on the page (areas with an open market); the others only keep their reports in the state file."""
    try:
        st = json.load(open(STATE))
    except Exception:
        st = {}
    _TITLES.update({u: v for u, v in (st.pop("_titles", None) or {}).items() if now - v[1] < 3 * 86400})
    if st.pop("_v", None) != 2:              # Dec 27: towns are counted in stories now (news_filter.py); start from the last day counted that way
        try:
            st = json.load(open("gd_pts_seed.json"))
            st.pop("_v", None)
        except Exception:
            st = {}
    try:
        prev = json.load(open(OUT)).get("areas") or {}
    except Exception:
        prev = {}
    for hid, hours in _new.items():
        for h, places in hours.items():
            cur = st.setdefault(hid, {}).setdefault(h, {})
            for nm, (la, lo, n, u) in places.items():
                x = cur.setdefault(nm, [la, lo, 0, []])
                x[2] += n
                x[3] = (x[3] + u)[:6]
    lim = (now - KEEP) / 3600
    ids = {h["id"]: h for h in hotspots}
    st = {hid: {h: v for h, v in hs.items() if int(h) >= lim} for hid, hs in st.items() if hid in ids}
    areas = {}
    for hid, h in ids.items():
        if show is not None and hid not in show:
            continue
        tot = {}
        for places in (st.get(hid) or {}).values():
            for nm, (la, lo, n, u) in places.items():
                if _plain(nm).strip() in NOT_PLACES:
                    continue
                x = tot.setdefault(nm, [nm, la, lo, 0, []])
                x[3] += n
                x[4] += u
        b0 = h["boxes"]
        near = max(0.12, max((x[3] - x[2] for x in b0), default=4) / 50)      # Gaza and Gaza City, Delhi and New Delhi: one dot
        m = []
        for x in sorted(tot.values(), key=lambda x: -x[3]):
            y = next((y for y in m if abs(y[1] - x[1]) < near and abs(y[2] - x[2]) < near), None)
            if y:
                y[3] += x[3]
                y[4] += x[4]
            else:
                m.append(x)
        ev = sorted((x for x in m if x[3] >= 2), key=lambda x: -x[3])[:16]      # one or two reports are often a wrongly placed story
        ev = [[x[0], x[1], x[2], x[3], stories(x[4], x[0], h.get("terms"), ", ".join(y.get("terms") or "" for k, y in ids.items() if k != hid))] for x in ev]
        try:
            real_titles([s_[2] for x in ev for s_ in x[4]], budget=max(0, 60 - sum(1 for v in _TITLES.values() if now - v[1] < 600)))
        except Exception as err:
            print("  Headlines failed:", err)
        for x in ev:
            for s_ in x[4]:
                t = (_TITLES.get(s_[2]) or [""])[0]
                if t:
                    s_[1] = t
        b = h["boxes"]
        fr = (min(x[0] for x in b), max(x[1] for x in b), min(x[2] for x in b), max(x[3] for x in b)) if b else (0, 1, 0, 1)
        fi = _group(_fires[hid], fr) if hid in _fires else (prev.get(hid) or {}).get("fi") or []
        areas[hid] = {"ev": ev, "fi": fi, "ac": _planes.get(hid) or []}
    json.dump({"updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), "areas": areas}, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(dict(st, _v=2, _titles=_TITLES), open(STATE, "w"), ensure_ascii=False, separators=(",", ":"))
    print("WR map points:", {k: (len(v["ev"]), len(v["fi"]), len(v["ac"])) for k, v in areas.items()})
