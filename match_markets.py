# Alpha Intel Desk: cross-site matching engine (v1).
# For every open Alpha Arcade market (any end date), find the same event on
# Polymarket and Kalshi, line up the outcomes, and score how sure we are they're the same market.
#   SAME (90+)     same event, same outcome, end times line up  -> used for Gap Scanner math
#   SIMILAR (70-89) probably the same event, something differs   -> shown with a badge, never gap math
#   below 70        hidden
# v6: deadlines read from the label first (Kalshi expiration can be weeks later); empty Polymarket books
#     ignored; Movers skip price-bracket ladders and word-mention markets, rank by move x volume.
# v5: dates written differently line up (December 31 = Before Jan 1, 2027); return = returns.
# v4: also writes movers.json (biggest 24h price moves with real volume) and keeps alpha_hist.json.
# v3: lines up 'Yes' markets with the matching deadline inside multi-deadline events.
# v2: also pairs Polymarket with Kalshi directly (non-sports), so Kalshi shows even when Alpha has no market.
# v7: calendar_links() finds each site's own market for Catalyst Calendar events (cal_links.json).
# v8 (Nov 12): stricter everywhere: titles naming different months/years/quarters never match (Gap Scanner,
#     Momentum Scanner cross-check, Polymarket-Kalshi pairs, Calendar); calendar markets must settle with the event.
# Writes matches.json. Public market data only.
import json, re, time, unicodedata, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from difflib import SequenceMatcher

NOTE = "Matches are automatic. Always check each site's rules before you trade."
MAX_PAGES_KALSHI = 150   # Kalshi events, 200 per page
KALSHI_PAUSE = 0.33      # Dec 31 (owner): seconds between Kalshi pages (about 30 s per run), so Kalshi stops answering "too many requests"
n = datetime.now(timezone.utc)
f = "%Y-%m-%dT%H:%M:%SZ"



def kalshi_end_picker(mk):
    """Nov 15: Kalshi sometimes stamps every rung of a deadline ladder with the FIRST rung's
    expected_expiration_time (KXALIENS: 'Before Jan 20, 2029' said Jan 1, 2027), while close_time is right.
    If 2+ markets in an event share one expected time but have different close times, use the later close_time."""
    by = {}
    for m in mk:
        by.setdefault(m.get("expected_expiration_time"), set()).add(m.get("close_time"))
    def pick(m):
        exp, close = m.get("expected_expiration_time"), m.get("close_time")
        if exp and close and len(by.get(exp, ())) > 1 and ts(close) > ts(exp):
            return close
        return exp or close
    return pick

def get(url):
    """GET JSON. If a site says "too many requests" (HTTP 429), wait and try again (up to 4 tries) - Nov 10."""
    import time, urllib.error
    for attempt in range(4):
        req = urllib.request.Request(url, headers={"User-Agent": "AlphaIntelDesk/1.0", "Accept": "application/json"})
        try:
            return json.load(urllib.request.urlopen(req, timeout=30))
        except urllib.error.HTTPError as err:
            if err.code != 429 or attempt == 3:
                raise
            wait = float(err.headers.get("Retry-After") or 0) or 2 * (attempt + 1)
            print("Matcher: HTTP 429 (too many requests), waiting %.0fs and retrying" % min(wait, 20))
            time.sleep(min(wait, 20))
        except OSError as err:                       # Dec 31: dropped connection or timeout (Dec 27: Kalshi hung up a quarter of the way in)
            if attempt == 3:
                raise
            print("Matcher: connection dropped (%s), retrying" % str(err)[:60])
            time.sleep(3 * (attempt + 1))


def ts(v):
    """Any time value (ms, s or ISO text) -> seconds."""
    if v in (None, ""):
        return 0.0
    if isinstance(v, (int, float)):
        return v / 1000 if v > 1e11 else float(v)
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


# ---------------- words ----------------
STOP = set("""fc cf afc sc ac cd sd ud club the will beat beats win wins winner vs v versus match game
who of to a an in on at by be is it for and or de del la el los las le les u21 u23 women womens
ufc wta atp nba nfl nhl mlb ncaa ncaaf ncaab epl mls lal ser bun cs2 counter strike dota lol valorant
esports bo1 bo3 bo5 2025 2026 2027 2028 jan feb mar apr may jun jul aug sep oct nov dec
how high low get what when which much many more than above below before after end year this next new
happen out again any does did do reach hit price yes no there between during until into become becomes
his her their another""".split())        # Nov 28: filler ("announce his campaign", "another Fed hike")
# place/scope words: "in the US" and worldwide are different markets
SCOPE = set("""us usa uk america american global worldwide world international europe european eu
canada china india japan russia mexico brazil france germany state states federal national
conference byelection emergency""".split())        # Dec 2: "AFC conference champion" is not the Super Bowl; a by-election is not a general election
                                          # Dec 9: "Fed emergency rate cut" is not "Fed rate cut" (any cut)
PROPS = set("""total totals spread over under handicap points goals corners cards half quarter set sets
map maps rounds exact score btts both margin first anytime player props period periods inning innings
place runner""".split())        # Nov 28: "4th place" / "runner-up" is not "who wins"

# US team nicknames -> city / region words (Kalshi often names teams by city)
TEAMS = """76ers:philadelphia sixers:philadelphia celtics:boston nets:brooklyn knicks:new york raptors:toronto
bulls:chicago cavaliers:cleveland cavs:cleveland pistons:detroit pacers:indiana bucks:milwaukee hawks:atlanta
hornets:charlotte heat:miami magic:orlando wizards:washington nuggets:denver timberwolves:minnesota
thunder:oklahoma city blazers:portland jazz:utah warriors:golden state clippers:los angeles lakers:los angeles
suns:phoenix kings:sacramento mavericks:dallas rockets:houston grizzlies:memphis pelicans:new orleans
spurs:san antonio bills:buffalo dolphins:miami patriots:new england jets:new york ravens:baltimore
bengals:cincinnati browns:cleveland steelers:pittsburgh texans:houston colts:indianapolis jaguars:jacksonville
titans:tennessee broncos:denver chiefs:kansas city raiders:las vegas chargers:los angeles cowboys:dallas
giants:new york eagles:philadelphia commanders:washington bears:chicago lions:detroit packers:green bay
vikings:minnesota falcons:atlanta panthers:carolina saints:new orleans buccaneers:tampa bay cardinals:arizona
rams:los angeles 49ers:san francisco niners:san francisco seahawks:seattle bruins:boston sabres:buffalo
canadiens:montreal senators:ottawa leafs:toronto blackhawks:chicago avalanche:colorado stars:dallas wild:minnesota
predators:nashville blues:st louis flames:calgary oilers:edmonton canucks:vancouver ducks:anaheim
sharks:san jose kraken:seattle knights:vegas penguins:pittsburgh flyers:philadelphia capitals:washington
hurricanes:carolina devils:new jersey islanders:new york rangers:new york lightning:tampa bay
yankees:new york mets:new york orioles:baltimore rays:tampa bay red sox:boston blue jays:toronto
guardians:cleveland tigers:detroit royals:kansas city twins:minnesota white sox:chicago astros:houston
angels:los angeles athletics:oakland mariners:seattle braves:atlanta marlins:miami phillies:philadelphia
nationals:washington cubs:chicago reds:cincinnati brewers:milwaukee pirates:pittsburgh dodgers:los angeles
padres:san diego diamondbacks:arizona rockies:colorado mammoth:utah
fire:chicago crew:columbus revolution:new england whitecaps:vancouver sounders:seattle timbers:portland
dynamo:houston galaxy:los angeles union:philadelphia earthquakes:san jose rapids:colorado"""
ALIAS = {}
for pair in re.findall(r"([a-z0-9]+(?: sox| jays)?):([a-z ]+?)(?= [a-z0-9]+(?: sox| jays)?:|$)", TEAMS.replace("\n", " ")):
    ALIAS[pair[0]] = pair[1].split()


# Nov 28: same thing, different words (applied to the lower-cased text before it is split)
PHRASES = [(re.compile(r"\bu\.\s?s\.\s?a\b\.?"), " usa "),               # U.S.A. -> usa
           (re.compile(r"\bu\.\s?s\b\.?"), " us "),                        # U.S. / U.S -> us (was dropped as one-letter words)
           (re.compile(r"\bunited states\b"), " us "),
           (re.compile(r"\bu\.\s?k\b\.?"), " uk "),
           (re.compile(r"\b(?:white house|trump)\s+(?:next\s+)?press secretary"), " next press secretary "),
           (re.compile(r"\bpresidential campaign\b"), " presidential run "),
           (re.compile(r"\b(?:trump|biden|he|she)\s+(?:pick|choose|nominate|name)s?\s+as\s+(?:the\s+)?next\b"), " next "),   # Nov 29: "who will Trump pick as the next X" = "who will be Trump's next X"
           (re.compile(r"\bnvidia\s+(?=(?:gb|[hab]|rtx\s?)\d)"), " "),              # "NVIDIA B200" = "B200"
           (re.compile(r"\baverage hourly (?:rental )?price\b"), " average rental price "),   # Kalshi vs Alpha/Polymarket GPU wording
           (re.compile(r"\bnfl\b"), " pro football "),                     # Dec 2: Polymarket/Kalshi now say "Pro Football"
           (re.compile(r"\b(afc|nfc)\s+(champion|championship)\b"), r" \1 conference \2 "),   # Dec 2: AFC title != Super Bowl
           (re.compile(r"\bprime minister of (\w+) after the (?:next|20\d\d) election\b"), r" next prime minister of \1 "),
           (re.compile(r"\bprime minister after the (?:next|20\d\d) israeli? election\b"), " next prime minister of israel "),   # Dec 16: Kalshi KXISRAELPM
           (re.compile(r"\bo\s?/\s?u\b"), " total "),                   # Dec 16: "Mavericks vs. Nets: O/U" is a totals market
           (re.compile(r"\bby-elections?\b"), " byelection "),             # Dec 2: kept apart from "election" via SCOPE
           (re.compile(r"\bhow many fed rate cuts\b"), " number of rate cuts "),   # Dec 9: = Kalshi "Number of rate cuts in 2026?"
           (re.compile(r"\bwill ai labs announce solving\b"), " will ai solve "),   # Dec 12: Polymarket's title for the same math market
           (re.compile(r"\bnothing ever happens:?\s*(20\d\d)\b"), r" will nothing happen in \1 ")]   # Dec 12: same rules as Alpha
GLOBAL_CHARTS = {"spotify", "youtube", "google"}   # Nov 28: with no place named these mean worldwide, not the US


_MONEY = re.compile(r"\$\s?(\d+(?:,\d{3})*(?:\.\d+)?)\s?(trillion|tn|t|billion|bn|b|million|mn|m|k)\b"
                    r"|(?<![\w.])(\d+(?:,\d{3})*(?:\.\d+)?)\s?(trillion|billion|million)\b", re.I)
_MULT = {"t": 1e12, "tn": 1e12, "trillion": 1e12, "b": 1e9, "bn": 1e9, "billion": 1e9, "m": 1e6, "mn": 1e6, "million": 1e6, "k": 1e3}


def money(s):
    """Nov 29: "$1.0T" = "$1T" = "1 trillion" -> " 1000000000000 " (Alpha "↑$1.0T" never lined up with "↑ $1T", and
    "1.0T" split into the words "1" and "0t"). Only with a $ sign for the one-letter units, so "5 m" stays as it is."""
    def rep(m):
        num, unit = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        v = float(num.replace(",", "")) * _MULT[unit.lower()]
        return " %d " % round(v)
    return _MONEY.sub(rep, s or "")


def words(s):
    s = money(s)                                                       # Nov 29: $1.0T / $900B / $100K as one number
    s = re.sub(r"(\w)[\u2019'\u02bc]s\b", r"\1", s or "")          # Nov 28: possessive "Trump’s" -> "Trump" (curly apostrophe too)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    for pat, rep in PHRASES:
        s = pat.sub(rep, s)
    s = s.replace("&", " and ")
    return [w for w in re.findall(r"[a-z0-9]+", s)]


def key_words(s):
    return [w for w in words(s) if w not in STOP and not w.isdigit() and len(w) > 1]


def numbers(s):
    s = money(s)                                                       # Nov 29: same amount, same number
    s = re.sub(r"(?i)\((?:h\.?\s?r\.?|s\.?|h\.?\s?j\.?\s?res\.?)\s?\d+\)", " ", s or "")   # Nov 14: "(H.R.3633)" is a bill number
    return set(re.findall(r"(?<![a-z0-9])\d+(?:\.\d+)?(?![a-z0-9])", (s or "").lower().replace(",", "")))


_MONTHS = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
_DATES = re.compile(r"\b" + _MONTHS + r"\.?\s+\d{1,2}(?:st|nd|rd|th)?(?:\s*,?\s*20\d\d)?\b|\b20[2-3]\d\b", re.I)


def title_numbers(s):
    """Nov 29: a title's thresholds, without its dates and years. "...hit ___ by December 31, 2026?" and "...hit __ by
    December 31?" are the same ladder; years and dates are checked elsewhere (period_clash and the end-date gate)."""
    return numbers(_DATES.sub(" ", s or ""))


def same_word(a, b):
    if a == b:
        return True
    if len(a) >= 4 and len(b) >= 4 and (a.startswith(b) or b.startswith(a)):
        return True
    if a != b and (a.endswith(b) or b.endswith(a)):
        return False                                   # Dec 6: "jpmorgan" is not "morgan" (Morgan Stanley)
    return len(a) >= 5 and SequenceMatcher(None, a, b).ratio() >= 0.85


def covers(side, text_words):
    """Share of a name's key words found in the other text (1.0 = all found).
    A team nickname also counts if its city is there (76ers <-> Philadelphia); a matched last word
    (a surname, 'City', 'United') counts as the whole name."""
    sw = key_words(side)
    if not sw:
        return 0.0
    hit = lambda w: any(same_word(w, t) for t in text_words)
    found = [hit(w) for w in sw]
    share = sum(found) / len(sw)
    for w in sw:
        city = ALIAS.get(w)
        others = [x for x in sw if x != w and x not in ("trail", "maple", "red", "white", "blue")]
        if city and not others and all(hit(c) for c in city if c not in STOP):
            share = 1.0
    if len(sw) >= 2 and not found[-1] and share < 1.0:
        share = min(share, 0.4)              # a first name alone is not enough
    if len(sw) >= 2 and found[-1] and share >= 0.5:
        share = 1.0
    return share


def sides(title):
    """'A vs. B' or 'Will A beat B?' -> [A, B]; otherwise []."""
    t = re.sub(r"^[A-Za-z0-9 \-]{2,20}:\s*", "", title or "")       # drop 'UFC:' / 'WTA:' prefixes
    m = re.match(r"(?i)\s*will (.+?) (?:beat|defeat) (.+?)\??$", t)
    if m:
        return [m.group(1), m.group(2)]
    parts = re.split(r"(?i)\s+(?:vs\.?|v\.?|versus|@)\s+", t)
    if len(parts) == 2 and all(key_words(p) for p in parts):     # Dec 16: "P vs NP" is not a match-up
        return [parts[0], re.sub(r"[?:].*$", "", parts[1])]
    return []


# ---------------- load the three sites ----------------
def price(p):
    """Alpha Arcade price in millionths -> percent; None when there's no price yet."""
    return round(p / 1e4, 1) if p else None


def lead_of(outs):
    """The leading outcome: highest price, else the first team (not the draw)."""
    priced = [k for k, v in outs.items() if v is not None]
    if priced:
        return max(priced, key=lambda k: outs[k])
    return next((k for k in outs if k.lower() not in ("draw", "tie")), next(iter(outs)))


def load_alpha():
    b = json.load(open("alpha_live.json"))
    out = []
    for m in b["markets"]:
        end = ts(m.get("endTs"))
        if end <= n.timestamp():
            continue
        opts = m.get("options") or []
        vol = float(m.get("volume") or 0)
        # Dec 1 (owner): Alpha's top-level "volume" is 0 on most multi-answer markets (43 of 145, incl. its busiest,
        # Anthropic valuation); the real total is the sum of the answers' volumes. Without this, those markets
        # failed the $50 volume floor and never reached the Gap Scanner.
        vol = max(vol, sum(float(o.get("volume") or 0) for o in opts))
        if not vol and not m.get("twentyFourHrVolume") and not any(o.get("volume") for o in opts):
            opts = [dict(o, yesProb=None) for o in opts]   # Nov 28: never traded: the listed price is only the starting price
        elif vol < 100 or (vol < 2000 and not m.get("twentyFourHrVolume")):
            # thin and no trades today: exactly 50/50 is just the starting price
            opts = [dict(o, yesProb=None) if o.get("yesProb") == 500000 else o for o in opts]
        if len(opts) == 1 or all((o.get("label") or "").lower() in ("yes", "no") for o in opts):
            yes = next((o for o in opts if (o.get("label") or "").lower() == "yes"), opts[0] if opts else {})
            sd = sides(m.get("title"))
            label = re.sub(r"(?i)^the\s+", "", sd[0]) if sd else "Yes"
            outs = {label: price(yes.get("yesProb"))}
            apps = {label: yes.get("marketAppId") or m.get("marketAppId")}
        else:
            outs = {o.get("label") or "?": price(o.get("yesProb")) for o in opts}
            apps = {o.get("label") or "?": o.get("marketAppId") for o in opts}
            live = {k: v for k, v in outs.items()
                    if (label_date(k, end) or end) >= n.timestamp() - 2 * 86400}   # drop deadlines already passed
            outs = live or outs
        out.append({"id": m.get("id"), "title": m.get("title") or "", "end": end, "outcomes": outs,
                    "volume": vol, "volume24h": float(m.get("twentyFourHrVolume") or 0),
                    "categories": (m.get("primaryCategories") or []) + (m.get("categories") or []),
                    "rules": m.get("rules") or "", "fee": m.get("feeBasePercent"),
                    "apps": apps,     # Nov 15: Algorand app id per outcome (the track record reads the result on-chain)
                    "url": "https://www.alphaarcade.com/market/" + (m.get("slug") or "")})
    return out


def load_poly():
    """All open Polymarket events, outcomes -> price (0-100)."""
    # Polymarket won't page past ~2,000 results, so ask for one end-date window at a time
    # Nov 12: smaller windows past 2 weeks - Polymarket's /markets list stops paging at ~2,100 per window
    edges = [n + timedelta(days=d) for d in list(range(0, 15)) +
             [18, 22, 26, 30, 37, 45, 52, 60, 75, 90, 105, 120, 150, 180, 240, 300, 400, 550, 800, 2000]]
    seen, evs, byk, merged = set(), [], {}, 0
    for lo, hi in zip(edges, edges[1:]):
        try:                                       # Nov 12: shared helper (keyset list, old list as backup)
            import polyapi
            d = polyapi.events({"end_date_min": lo.strftime(f), "end_date_max": hi.strftime(f)})
        except Exception as err:
            print("Matcher: Polymarket window", lo.strftime("%b %d"), "failed -", err)
            continue
        for ev in d:
            k = ev.get("id") or ev.get("slug")
            if k not in seen:
                seen.add(k); evs.append(ev); byk[k] = ev
            else:                                  # Nov 14: same event again in a later window = its later deadlines.
                old = byk[k]                       # Before, only the first window's markets were kept, so "by...?" events lost most outcomes
                got = {m.get("id") or m.get("slug") or m.get("question") for m in old.get("markets") or []}
                add = [m for m in ev.get("markets") or [] if (m.get("id") or m.get("slug") or m.get("question")) not in got]
                if add:
                    old["markets"] = (old.get("markets") or []) + add
                    merged += len(add)
    print("Matcher: Polymarket deadline ladders: %d later-deadline markets joined to their events" % merged)
    out = []
    for ev in evs:
        e = poly_event(ev)
        if e:
            out.append(e)
    return out


def poly_fee(m):
    """Nov 15: the fee Polymarket publishes for this market: (rate, exponent), fee per $1 = rate * (p(1-p))^exponent.
    (0, 1) when fees are off; None when the market doesn't say (then we fall back to the category estimate)."""
    if m.get("feesEnabled") is False:
        return (0.0, 1)
    fs = m.get("feeSchedule") or {}
    try:
        return (float(fs["rate"]), float(fs.get("exponent") or 1))
    except (KeyError, TypeError, ValueError):
        return None


def poly_event(ev):
    """One Polymarket event -> our shape (None if it has no live prices). Used for the full list AND for
    the Alpha-first lookups (Nov 14), so every rule here applies to both."""
    if True:
        if "Up or Down" in (ev.get("title") or ""):
            return None
        e = {"title": ev.get("title") or "", "outcomes": {}, "text": "", "end": 0,
             "volume": float(ev.get("volume") or 0), "volume24h": float(ev.get("volume24hr") or 0),
             "rules": ev.get("description") or "", "url": "https://polymarket.com/event/" + (ev.get("slug") or ""),
             "categories": [t.get("label") or "" for t in (ev.get("tags") or []) if isinstance(t, dict)]}
        for m in ev.get("markets") or []:
            if m.get("closed") or m.get("acceptingOrders") is False:
                continue
            if str(m.get("umaResolutionStatus") or "").lower() == "disputed":
                continue                               # Dec 24 (owner OK): an outcome in a UMA dispute (Satoshi, Dec 5 transfer)
                                                       # can settle unlike any other site, so it is compared with none
            try:
                names = json.loads(m.get("outcomes") or "[]")
                prices = [float(p) for p in json.loads(m.get("outcomePrices") or "[]")]
            except (ValueError, TypeError):
                continue
            q = m.get("question") or ""
            e["text"] += " " + q
            e["end"] = e["end"] or ts(m.get("gameStartTime") or m.get("endDate"))
            if [x.lower() for x in names] == ["yes", "no"] and prices:
                bb, ba = m.get("bestBid"), m.get("bestAsk")
                if bb is not None and ba is not None and float(ba) - float(bb) > 0.5:
                    continue                           # nobody really bidding/asking: the price is a placeholder
                lbl = m.get("groupItemTitle") or q
                e["outcomes"][lbl] = round(prices[0] * 100, 1)
                if bb is not None and ba is not None:  # Nov 14: bid/ask width in cents (wide = the midpoint isn't a real price)
                    e.setdefault("spr", {})[lbl] = round((float(ba) - float(bb)) * 100, 1)
                    e.setdefault("ba", {})[lbl] = (round(float(bb) * 100, 1), round(float(ba) * 100, 1))
                try:                                   # Yes token id: lets make_gaps.py read the order book (fillable size)
                    e.setdefault("book", {})[lbl] = json.loads(m.get("clobTokenIds") or "[]")[0]
                except (ValueError, TypeError, IndexError):
                    pass
                e.setdefault("ends", {})[lbl] = ts(m.get("endDate"))
                e.setdefault("qs", {})[lbl] = q
                if m.get("description"):               # Dec 23: this market's own full rules (rules_text.json)
                    e.setdefault("rr", {})[lbl] = m["description"]
                if poly_fee(m) is not None:            # Nov 15: the market's own fee, not our category guess
                    e.setdefault("fr", {})[lbl] = poly_fee(m)
                if m.get("oneDayPriceChange") is not None:
                    e.setdefault("chg", {})[lbl] = round(float(m.get("oneDayPriceChange") or 0) * 100, 1)
                    e.setdefault("v24", {})[lbl] = float(m.get("volume24hr") or 0)
            else:
                try:
                    toks = json.loads(m.get("clobTokenIds") or "[]")
                except (ValueError, TypeError):
                    toks = []
                for i, (nm, p) in enumerate(zip(names, prices)):
                    e["outcomes"][nm] = round(p * 100, 1)
                    if i < len(toks):
                        e.setdefault("book", {})[nm] = toks[i]
        e["end"] = e["end"] or ts(ev.get("endDate"))
        return e if e["outcomes"] else None


ALPHA_FIRST_MAX = 90      # lookups per run (busiest Alpha markets first)
ALPHA_FIRST_SECS = 240    # and never more than 4 minutes of a run


def alpha_first(alpha, poly):
    """Nov 14: Alpha Arcade is our edge, so no Alpha market should miss its Polymarket twin just because
    Polymarket's big list is cut short. For every Alpha market with no good match in the list we loaded,
    ask Polymarket for that one market (search by title, then by link name). Anything found is ADDED TO THE
    SAME POOL the matcher uses, so it is scored, graded and filtered exactly like every other event."""
    import polyapi
    idx = build_index(poly)
    have = {e["url"] for e in poly}
    pos = {e["url"]: i for i, e in enumerate(poly)}
    fuller = 0
    todo = sorted([a for a in alpha if best_match(a, poly, idx, loose=True)[0] < 70], key=lambda a: -a["volume"])
    t0, added, tried, fails = time.time(), 0, 0, 0
    for a in todo[:ALPHA_FIRST_MAX]:
        if time.time() - t0 > ALPHA_FIRST_SECS or fails >= 6:
            break
        tried += 1
        raw, how = [], "search"
        try:
            raw = polyapi.search(re.sub(r"[^\w$%&' -]+", " ", a["title"]).strip())
        except Exception as err:
            fails += 1
            how = "search failed (%s)" % str(err)[:40]
        if not any(ev.get("markets") for ev in raw):
            try:
                raw = polyapi.by_slug(a["url"].rsplit("/", 1)[-1])
                how += " > link name"
            except Exception as err:
                how += " > link name failed (%s)" % str(err)[:40]
        best, seen = (0, None), []
        for ev in raw:
            try:
                e = poly_event(ev)
            except Exception:
                e = None
            if e and len(seen) < 3:
                seen.append("%s [%s%s]" % (e["title"][:38], why(a, e), " had" if e["url"] in have else ""))
            if e and e["url"] in pos and len(e["outcomes"]) > len(poly[pos[e["url"]]]["outcomes"]):
                poly[pos[e["url"]]] = e                # the pool's copy was cut short by Polymarket's list limit
                fuller += 1
            if not e or e["url"] in have:
                continue
            sc = score(a, e)[0]
            if sc > best[0] or best[1] is None:
                best = (sc, e)
            if sc >= 70:
                have.add(e["url"])
                poly.append(e)
                added += 1
        print("  ALPHA-FIRST %3d | %s | %s | P: %s" % (best[0], a["title"][:44], how, " || ".join(seen) or "-"))
    print("Alpha-first: %d Alpha markets had no Polymarket match in the main list, looked up %d, added %d Polymarket events, completed %d cut-short ones (%.0fs)"
          % (len(todo), tried, added, fuller, time.time() - t0))


def kalshi_fees():
    """Nov 15: Kalshi's fee multiplier for every series (one call). Taker fee per $1 = 0.07 * multiplier * p(1-p);
    almost all are 1, a few are 0.5 or 0 (no fee). {} if the call fails (then 0.07 for everything, as before)."""
    try:
        d = get("https://api.elections.kalshi.com/trade-api/v2/series?limit=1000")
        out = {x["ticker"]: float(x.get("fee_multiplier") if x.get("fee_multiplier") is not None else 1)
               for x in d.get("series") or [] if x.get("ticker")}
        print("Kalshi fees: %d series, %d with a lower fee" % (len(out), sum(1 for v in out.values() if v < 1)))
        return out
    except Exception as err:
        print("Kalshi fees: series list failed -", err)
        return {}


def load_kalshi(extra="", fees=None):
    """All open Kalshi events; each market in an event is one outcome. Dec 10: extra (e.g. "&series_ticker=KXH100MS")
    narrows the list to one series; fees={} skips the fee call."""
    fees = kalshi_fees() if fees is None else fees
    evs, cur = [], ""
    for _ in range(MAX_PAGES_KALSHI):
        try:
            d = get("https://api.elections.kalshi.com/trade-api/v2/events?status=open&with_nested_markets=true"
                    f"&limit=200&cursor={cur}{extra}")
        except Exception as err:
            print("Matcher: Kalshi stopped after", len(evs), "events -", err)
            break
        evs += d.get("events") or []
        cur = d.get("cursor") or ""
        if not cur:
            break
        time.sleep(KALSHI_PAUSE)                 # Dec 31 (owner): don't ask for ~92 pages in one burst
    out = []
    for ev in evs:
        k = ev.get("event_ticker") or ""
        e = {"title": ev.get("title") or "", "outcomes": {}, "text": ev.get("sub_title") or "", "end": 0,
             "volume": 0.0, "volume24h": 0.0, "rules": "", "url": "https://kalshi.com/markets/" + (ev.get("series_ticker") or k.split("-")[0]).lower(),
             "categories": [ev.get("category") or ""], "alt": ""}
        if ev.get("series_ticker") in fees:             # Nov 15: the series' own fee (multiplier x 7%)
            e["fr_all"] = (0.07 * fees[ev["series_ticker"]], 1)
        kend = kalshi_end_picker(ev.get("markets") or [])
        for m in ev.get("markets") or []:
            if m.get("status") not in (None, "active", "open"):
                continue
            bid = float(m.get("yes_bid_dollars") or 0)
            ask = float(m.get("yes_ask_dollars") or 0)
            last = float(m.get("last_price_dollars") or 0)
            p = (bid + ask) / 2 if bid > 0 and ask > 0 else last
            label = m.get("yes_sub_title") or m.get("subtitle") or m.get("title") or ev.get("title") or "Yes"
            e["outcomes"][label] = round(p * 100, 1) if p > 0 else None
            if bid > 0 and ask > 0:
                e.setdefault("spr", {})[label] = round((ask - bid) * 100, 1)
                e.setdefault("ba", {})[label] = (round(bid * 100, 1), round(ask * 100, 1))
            if m.get("ticker"):
                e.setdefault("book", {})[label] = m["ticker"]       # for the order book (fillable size)
            e.setdefault("ends", {})[label] = ts(kend(m))
            e.setdefault("qs", {})[label] = m.get("title") or ""
            e.setdefault("rr", {})[label] = ((m.get("rules_primary") or "") + "\n\n" + (m.get("rules_secondary") or "")).strip()
            pb = float(m.get("previous_yes_bid_dollars") or 0)
            pa = float(m.get("previous_yes_ask_dollars") or 0)
            prev = (pb + pa) / 2 if pb > 0 and pa > 0 else float(m.get("previous_price_dollars") or 0)
            if p > 0 and prev > 0:
                e.setdefault("chg", {})[label] = round((p - prev) * 100, 1)
                e.setdefault("v24", {})[label] = float(m.get("volume_24h_fp") or m.get("volume_24h") or 0)
            e["volume"] += float(m.get("volume_fp") or m.get("volume") or 0)
            e["volume24h"] += float(m.get("volume_24h_fp") or m.get("volume_24h") or 0)
            e["text"] += " " + (m.get("title") or "") + " " + label
            e["end"] = e["end"] or ts(kend(m))
            if not e["rules"]:                 # Nov 12: primary + secondary rules (secondary often names the source)
                e["rules"] = ((m.get("rules_primary") or "") + " " + (m.get("rules_secondary") or "")).strip()
        srcs = [x.get("name") or x.get("url") or "" for x in (ev.get("settlement_sources") or []) if isinstance(x, dict)]
        if srcs:                                # Kalshi's own list of settlement sources, when the event has one
            e["rules"] += " Resolution source: " + ", ".join(srcs) + "."
        if len(e["outcomes"]) == 1:          # one-market event: its question is often closer to other sites' titles
            e["alt"] = (ev.get("markets") or [{}])[0].get("title") or ""
        if e["outcomes"]:
            out.append(e)
    return out


# ---------------- matching ----------------
def by_deadline(real, ends, a_end):
    """In a ladder of deadlines (before 2027 / before 2028 ...) pick the one that ends with the Alpha market."""
    if not a_end:
        return None
    when = {k: label_date(k) or (ends or {}).get(k) for k in real}   # the date in the name beats the expiry time
    if not any(when.values()):
        return None
    ds = sorted((abs(when[k] - a_end) if when.get(k) else 9e12, k) for k in real)
    away = max(0.0, a_end - n.timestamp())
    ok = ds[0][0] <= max(2 * 86400, away * 0.05)
    clear = len(ds) < 2 or ds[1][0] - ds[0][0] >= 86400         # same end for all = a price ladder, not dates
    return ds[0][1] if ok and clear else None


MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}


def label_date(label, ref=None):
    """'December 31' / 'Dec 31, 2026' / 'Before Jan 1, 2027' / 'Before 2027' / 'In 2026' -> timestamp, else None."""
    t = (label or "").lower()
    my = re.fullmatch(r"\s*(before|by|in|end of|through)?\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s+(20\d\d)\s*", t)
    if my:                                           # Dec 12 (owner): "Before July 2027" (Kalshi) = by June 30, 2027; "In July 2027"
        mo, yr = MONTHS[my.group(2)], int(my.group(3))   # = by July 31. Was read as "July 20" (the 20 of 2027 taken as the day).
        first = datetime(yr, mo, 1, tzinfo=timezone.utc)
        if my.group(1) == "before":
            return (first - timedelta(days=1)).timestamp()
        nxt = datetime(yr + (mo == 12), mo % 12 + 1, 1, tzinfo=timezone.utc)
        return (nxt - timedelta(days=1)).timestamp()
    m = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(\d{4}))?", t)
    if m:
        mo, d = MONTHS[m.group(1)], int(m.group(2))
        try:
            if m.group(3):
                dt = datetime(int(m.group(3)), mo, d, tzinfo=timezone.utc)
            elif ref:                                # no year: the last time that date falls before the market ends
                r = datetime.fromtimestamp(ref, timezone.utc)
                dt = datetime(r.year, mo, d, tzinfo=timezone.utc)
                if dt > r + timedelta(days=2):
                    dt = datetime(r.year - 1, mo, d, tzinfo=timezone.utc)
            else:                                    # no year: the next time that date comes round
                dt = datetime(n.year, mo, d, tzinfo=timezone.utc)
                if dt < n - timedelta(days=1):
                    dt = datetime(n.year + 1, mo, d, tzinfo=timezone.utc)
        except ValueError:
            return None
    else:
        y = re.fullmatch(r"\s*(before|by|in|end of)?\s*(20\d\d)\s*", t)
        if not y:
            return None
        dt = datetime(int(y.group(2)) + (0 if y.group(1) == "before" else 1), 1, 1, tzinfo=timezone.utc)
        return dt.timestamp() - 86400                # Before 2027 / In 2026 = by Dec 31, 2026
    if "before" in t:
        dt -= timedelta(days=1)                      # Before Jan 1, 2027 = by Dec 31, 2026
    return dt.timestamp()


# ---------------- period check (Nov 12: stricter matching, used everywhere) ----------------
# Two titles that name different months, years or quarters are different markets
# ("Fed decision in December" is not "Fed decision in January"; "CPI in October" is not "CPI in November").
# Month and year words are ignored by key_words(), so this check keeps them from slipping through.
_MON = {"january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3, "april": 4, "apr": 4, "may": 5,
        "june": 6, "jun": 6, "july": 7, "jul": 7, "august": 8, "aug": 8, "september": 9, "sept": 9, "sep": 9,
        "october": 10, "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12}
_MON_RX = re.compile(r"(?<![a-z0-9-])(" + "|".join(sorted(_MON, key=len, reverse=True)) + r")(?![a-z-])\.?(\s*\d)?")


def periods(title):
    """(months, years, quarters) named in a title. 'Before Jan 1, 2027' counts as December 2026, 'Before 2027' as 2026;
    'May' only counts as a month when a number follows it (it is also an ordinary word)."""
    t = " " + (title or "").lower().replace(",", " ") + " "
    t = re.sub(r"before\s+jan(?:uary)?\.?\s+1(?:st)?\s+(20\d\d)", lambda m: "dec 31 %d" % (int(m.group(1)) - 1), t)
    t = re.sub(r"before\s+(20\d\d)", lambda m: "by %d" % (int(m.group(1)) - 1), t)
    months = {_MON[m.group(1)] for m in _MON_RX.finditer(t) if m.group(1) != "may" or m.group(2)}
    years = set(re.findall(r"(?<![0-9])(20\d\d)(?![0-9])", t))
    quarters = set(re.findall(r"(?<![a-z0-9])q([1-4])(?![0-9])", t))
    return months, years, quarters


def period_clash(t1, t2):
    """True when both titles name a month (or year, or quarter) and they don't share one."""
    a, b = periods(t1), periods(t2)
    return any(x and y and not (x & y) for x, y in zip(a, b))


def same_month(t1, t2):
    """Nov 28: both titles are about the same named month ("... in December 2026" / "... in December"):
    the month is the contract, the listed close is only when it settles (often days later)."""
    a, b = periods(t1), periods(t2)
    return bool(a[0] and b[0] and a[0] & b[0]) and not period_clash(t1, t2)


_NEG = re.compile(r"\b(no|not|none|never|nobody|neither|without)\b")


def negated(label):
    """Nov 19: True for outcome names that say something does NOT happen ("No solution by ...", "Not before 2027").
    A plain "No" side is handled separately."""
    t = (label or "").lower().strip()
    return t != "no" and bool(_NEG.search(t))


def by_date_label(label, outs, ends, a_end=0):
    """Alpha option 'December 31' -> the other site's market for the same deadline."""
    d = label_date(label, a_end or None)
    if d is None:
        return None
    # Nov 19: "No solution by Dec 31, 2027" is the opposite of "Before 2028" - the dates match, the sides don't
    real = [k for k in outs if k.lower() != "no" and negated(k) == negated(label)]
    return by_deadline(real, ends, d)


_UP = re.compile(r"\b(above|over|more|higher|at least|or more|greater)\b|\u2265|\u2191|\+|>")
_DOWN = re.compile(r"\b(below|under|less|lower|at most|or less|fewer)\b|\u2264|\u2193|<")


def direction(label):
    """Nov 28: 'up' / 'down' / '' for a price-level outcome ("Above $8.40" = up, "Below 3%" = down)."""
    t = (label or "").lower()
    return "up" if _UP.search(t) else "down" if _DOWN.search(t) else ""


def first_name_clash(a, b):
    """Dec 5: same surname, different first name, both given ("Karina Milei" vs "Javier Milei"). Suffixes (Jr., Sr., II)
    are ignored; a lone surname ("Milei") or a nickname with no surname match never clashes."""
    suf = {"jr", "sr", "ii", "iii", "iv"}
    wa = [w for w in key_words(a) if w not in suf]
    wb = [w for w in key_words(b) if w not in suf]
    if len(wa) < 2 or len(wb) < 2 or numbers(a) or numbers(b) or wa[-1] != wb[-1]:
        return False
    if wa[0].startswith(wb[0]) or wb[0].startswith(wa[0]):
        return False                                   # Dec 6: an abbreviation ("Man City" = "Manchester City")
    return not same_word(wa[0], wb[0])


_COUNT = (re.compile(r"(?i)^\s*(\d+)\s*\(\s*\d+\s*bps?\s*\)\s*$"),        # "1 (25 bps)"
          re.compile(r"(?i)^\s*exactly\s+(\d+)\s+(?:cuts?|hikes?)\s*$"),    # "Exactly 1 cut"
          re.compile(r"(?i)^\s*(\d+)\s+(?:cuts?|hikes?)\s*$"))                 # "1 cut"


_HOLD = re.compile(r"(?i)^\s*(no change|maintain(?:s|ed)?(?: current)?(?: rate)?|hold|unchanged|pause)\s*$")
_MOVE = re.compile(r"(?i)^\s*(?:(?P<n1>\d+)(?P<p1>\+)?\s*bps?\s+(?P<d1>increase|decrease|hike|cut)"
                   r"|(?P<d2>hike|cut|increase|decrease)\s+(?:(?P<rng>1\s*-\s*)?(?P<n2>\d+)\s*bps?|(?P<more>more than|over|>)\s*(?P<n3>\d+)\s*bps?))\s*$")


def rate_move(label):
    """Dec 12 (owner): a central-bank decision outcome as (direction, size): Polymarket "25 bps increase" = Kalshi
    "Hike 25bps" / "Hike 1-25bps"; "50+ bps increase" = "Hike more than 25bps"; "No change" = "Maintain current rate".
    Dec 30 (owner): Polymarket rounds a move to the nearest 25 bps but Kalshi's "1-25" / "more than 25" buckets are exact
    ranges (a 35 bps hike is Poly "25 bps increase" but Kalshi "more than 25"), so those are kept apart; holds still pair."""
    t = (label or "").strip()
    if _HOLD.match(t):
        return (0, 0)
    m = _MOVE.match(t)
    if not m:
        return None
    d = (m.group("d1") or m.group("d2")).lower()
    sign = 1 if d in ("increase", "hike") else -1
    if m.group("n1"):
        return (sign, "50+" if m.group("p1") else int(m.group("n1")))
    if m.group("n2"):
        return (sign, ("1-%s" % m.group("n2")) if m.group("rng") else int(m.group("n2")))
    return (sign, ">%s" % m.group("n3"))


def _count(label):
    """Dec 12: an exact count of rate moves in an outcome name, else None."""
    for rx in _COUNT:
        m = rx.match(label or "")
        if m:
            return int(m.group(1))
    return None


_INCL = re.compile(r"(?i)^\s*(?:(\d+)\s*\+|(?:at least|\u2265)\s*(\d+)|(\d+)\s*or (?:more|above|higher))\s*$")
_STRICT = re.compile(r"(?i)^\s*(?:above|over|more than|greater than|>)\s*(\d+)\s*$")


def whole_bound(label):
    """Dec 20 (owner): ('incl', N) for "39+" / "at least 39" / "39 or more"; ('strict', N) for "Above 39" / "Over 39";
    None for anything else (money, %, decimals, arrows). On a whole-number score "39+" means 39 or higher, but Kalshi's
    "Above 39" means 40 or higher: pairing them made a fake 20-31c Avengers: Doomsday Rotten Tomatoes gap (Dec 17-19;
    Poly 40+ was 41.5c vs Kalshi Above 39 at 43c, the real twin)."""
    t = label or ""
    m = _INCL.match(t)
    if m:
        return "incl", int(next(g for g in m.groups() if g))
    m = _STRICT.match(t)
    return ("strict", int(m.group(1))) if m else None


def plain(label):
    return re.sub(r"\s+", " ", label or "").strip().lower()


def unequal(label):
    """Dec 31 (owner): "P \u2260 NP" is the opposite of "P = NP". words() drops the sign, so the two looked the same."""
    return bool(re.search(r"\u2260|!=|=\u0338|\bnot equal\b|\bunequal\b", label or "", re.I))


def one_each(om):
    """Dec 31 (owner): two answers can't be the same contract ("LeBron James" and "James Talarico" both got Kalshi's Talarico).
    The closest name keeps it, the others get no price from that site. No clear winner: nobody keeps it."""
    by = {}
    for l, k in om.items():
        if k is not None:
            by.setdefault(k, []).append(l)
    out = dict(om)
    for k, ls in by.items():
        if len(ls) < 2:
            continue
        kw = key_words(k)
        fit = {l: (plain(l) == plain(k), bool(kw) and key_words(l) == kw and numbers(l) == numbers(k),
                   label_date(l) is not None and bool(re.search(r"\b20\d\d\b", l)),
                   SequenceMatcher(None, plain(l), plain(k)).ratio() if label_date(l) is None else 0) for l in ls}
        top = sorted(ls, key=lambda l: fit[l], reverse=True)
        for l in ls:
            if l != top[0] or fit[top[0]] == fit[top[1]]:
                out[l] = None
    return out


def map_outcome(label, outs, ends=None, a_end=0):
    """Which outcome on the other site is the same as this Alpha outcome?"""
    if label_date(label) is None or re.search(r"\b20\d\d\b", label):      # Dec 31 (owner): the same name, letter for letter, always wins
        hits = [k for k in outs if plain(k) == plain(label)]        # (a date without a year can mean two different years)
        if len(hits) == 1:
            return hits[0]
    wb = whole_bound(label)
    if wb:                                             # Dec 20: "N+" = "Above N-1"; never pair "N+" with "Above N"
        kind, num = wb
        want = ("strict", num - 1) if kind == "incl" else ("incl", num + 1)
        for k in outs:
            if whole_bound(k) == want:
                return k
        outs = {k: v for k, v in outs.items() if not (whole_bound(k) and whole_bound(k)[0] != kind
                                                      and whole_bound(k)[1] == num)} if isinstance(outs, dict) else \
               [k for k in outs if not (whole_bound(k) and whole_bound(k)[0] != kind and whole_bound(k)[1] == num)]
    if label.lower() in ("draw", "tie"):
        for k in outs:
            if k.lower() in ("draw", "tie") or "draw" in words(k) or "tie" in words(k):
                return k
        return None
    if label.lower() == "yes":
        real = [k for k in outs if k.lower() != "no"]
        return real[0] if len(real) == 1 else by_deadline(real, ends, a_end)
    k = by_date_label(label, outs, ends, a_end)
    if k:
        return k
    rm = rate_move(label)                              # Dec 12 (owner): "25 bps increase" = "Hike 25bps"
    if rm is not None:
        hits = [k for k in outs if rate_move(k) == rm]
        if len(hits) == 1:
            return hits[0]
    cn = _count(label)                                 # Dec 12 (owner): Alpha "1 (25 bps)" = Kalshi "Exactly 1 cut"
    if cn is not None:
        hits = [k for k in outs if _count(k) == cn]
        if len(hits) == 1:
            return hits[0]
    if numbers(label) and not key_words(label):        # Nov 28: a bare price level ("Above $10.00") had no words left to
        for k in outs:                                 # compare, so it never lined up: same number + same direction = same
            if numbers(k) == numbers(label) and not key_words(k) and direction(k) == direction(label):
                return k
    lw = key_words(label)
    cl = re.sub(r"[^a-z0-9]", "", "".join(words(label)))
    if len(cl) >= 4 and not numbers(label):            # Dec 6: run-together names ("JPMorgan" = "J.P. Morgan Chase")
        hits = [k for k in outs if re.sub(r"[^a-z0-9]", "", "".join(words(k))).startswith(cl) and unequal(k) == unequal(label)]
        if len(hits) == 1:
            return hits[0]
    for k in outs:                                     # Dec 5: the exact same name always wins
        if lw and key_words(k) == lw and numbers(k) == numbers(label) and negated(k) == negated(label) and unequal(k) == unequal(label):
            return k
    best, bs = None, (0.0, 0.0, 0)
    for k in outs:
        kw = words(k)
        if k.lower() in ("yes", "no") or "draw" in kw or "tie" in kw:
            continue
        if first_name_clash(label, k):
            continue                                   # Dec 5: Karina Milei is not Javier Milei
        if numbers(label) and numbers(k) != numbers(label):
            continue                                   # Above 4% is not Above $150
        if unequal(k) != unequal(label):
            continue                                   # Dec 31: "P \u2260 NP" is not "P = NP"
        if negated(k) != negated(label):
            continue                                   # Nov 19: "No one" is not "Someone"
        if direction(k) and direction(label) and direction(k) != direction(label):
            continue                                   # Dec 5: "<925T" is not "Above 925T" (OpenRouter was inverted)
        s = (covers(label, key_words(k)), covers(k, lw), -len(kw))   # best match, then (Dec 5) the other way round
                                                       # (JPMorgan -> J.P. Morgan, not Morgan Stanley), then shortest label
        if s > bs:
            best, bs = k, s
    return best if bs[0] >= 0.5 else None


# ---------- fine print: resolution sources + cancel/void rules (Nov 10) ----------
# Each source: (name shown on the site, family, pattern). Same name on both sites = match;
# different news outlets = similar; any other difference = differ (pair kept out of the gap math).
import re as _re
SOURCES = [
    ("AP", "news", r"associated press|\bap\b"), ("Fox News", "news", r"fox news"), ("NBC", "news", r"\bnbc\b"),
    ("CNN", "news", r"\bcnn\b"), ("ABC News", "news", r"abc news"), ("CBS", "news", r"\bcbs\b"),
    ("Reuters", "news", r"reuters"), ("Bloomberg", "news", r"bloomberg"), ("Decision Desk", "news", r"decision desk"),
    ("BLS", "gov", r"bureau of labor statistics|\bbls\b"), ("BEA", "gov", r"bureau of economic analysis|\bbea\b"),
    ("Federal Reserve", "gov", r"federal reserve|\bfomc\b"), ("US Treasury", "gov", r"treasury"),
    ("Census Bureau", "gov", r"census bureau"), ("Congress", "gov", r"congress\.gov|clerk of the house|senate\.gov|library of congress|resolution source: (?:the )?us senate|resolution source:[^.]*united states congress|office of the senate (?:republican|democratic|majority|minority) leader"),
    ("Federal Register", "gov", r"federal register"), ("NOAA / NWS", "gov", r"\bnoaa\b|national weather service|national oceanic and atmospheric|aviationweather|aviation weather center|\bnws\b"),
    ("Binance", "crypto", r"binance"), ("Coinbase", "crypto", r"coinbase"), ("CoinGecko", "crypto", r"coingecko"),
    ("CoinMarketCap", "crypto", r"coinmarketcap"), ("Kraken", "crypto", r"kraken"), ("Chainlink", "crypto", r"chainlink"),
    ("Pyth", "crypto", r"\bpyth\b"), ("Yahoo Finance", "data", r"yahoo finance"),
    ("Nasdaq Private Market", "data", r"nasdaq private market"), ("Challenger", "data", r"challenger, gray"),
    ("Box Office Mojo", "data", r"box office mojo"), ("The Numbers", "data", r"the-numbers|the numbers\b"),
    ("Billboard", "data", r"billboard"), ("Spotify", "data", r"spotify"), ("Google Trends", "data", r"google trends|resolution source: google\b"),
    ("Christie's", "data", r"christie"), ("Sotheby's", "data", r"sotheby"), ("Wikipedia", "data", r"wikipedia"),
    # Nov 14 (from fine_watch.json, the wording both sites actually use):
    ("ESPN", "sports", r"\bespn\b"), ("DAZN", "sports", r"\bdazn\b"), ("Tapology", "sports", r"tapology"),
    ("CF Benchmarks", "crypto", r"cf benchmarks|\bbrti\b"),
    ("Rotten Tomatoes", "data", r"rotten tomatoes"), ("Recording Academy", "data", r"recording academy"),
    ("Academy (AMPAS)", "data", r"academy of motion picture|\bampas\b"), ("CMA Awards", "data", r"cma awards|country music association"),
    ("IMF PortWatch", "data", r"portwatch"), ("French Constitutional Council", "gov", r"conseil constitutionnel|constitutional council"),
    ("World Health Organization", "gov", r"world health organization|resolution source: who\b"),
    # Nov 16 grade check (unrecognised wording in fine_watch.json; Library of Congress folded into Congress, same source):
    ("Formula 1", "sports", r"formula 1\b|\bf1\b"), ("NHL", "sports", r"\bnhl\b"), ("NFL", "sports", r"\bnfl\b"),
    ("Netflix", "data", r"(?:reported by|resolution source:) netflix"), ("Knesset", "gov", r"knesset|resolution source:[^.]*government of israel"),
    ("Democratic Party", "gov", r"official democratic party|resolution source: democratic party|democratic national committee"),
    ("Republican Party", "gov", r"official republican party|resolution source: republican party|republican national committee|official gop sources"),
    ("OpenAI", "data", r"resolution source: openai|(?:official|public) (?:information|announcements?) from openai"),
    ("Anthropic", "data", r"resolution source: anthropic|official (?:information|announcements?) from anthropic"),
    ("SpaceX", "data", r"resolution source: spacex|official (?:information|announcements?) from spacex|resolution source:[^.]*\bspacex"),
    ("LMArena", "data", r"lm ?arena|resolution source for (?:this market|these markets) is the arena"),
    ("Trading Economics", "data", r"trading economics"), ("Election authority", "election", r"board of elections|board of election commissioners|electoral commission|elections? commission\b|clerk of the crown|c[aá]mara nacional electoral|national electoral chamber|central electoral board|comiss[aã]o nacional de elei[cç][oõ]es|election management commission|electoral committee|electoral administration|junta electoral|department of elections"),
    ("BBC", "news", r"\bbbc\b"), ("Prime Minister's Office", "gov", r"prime minister's office|resolution source: prime minister of"),
    ("Office of the Presidency", "election", r"office of the presidency"),
    ("SEC EDGAR", "gov", r"\bedgar\b|securities and exchange commission"),
    ("Smithsonian GVP", "data", r"smithsonian|global volcanism"), ("CME Group", "data", r"\bcme\b"),
    ("Central bank", "gov", r"announced by the central bank|bank of israel|bank of england|bank of japan|bank of canada|european central bank|reserve bank of|bank of korea|swiss national bank|bank of brazil|central bank of brazil|bank of russia|bank of mexico|banco de m[eé]xico"),
    # Nov 20 grade check (unrecognised wording in fine_watch.json; election bodies get their own family):
    ("Luminate", "data", r"luminate"),
    ("Tesla", "data", r"resolution source: tesla|official (?:information|announcements?) from tesla|statements and materials from tesla"),
    ("National Archives", "gov", r"national archives"), ("USGS", "gov", r"\busgs\b|geological survey"),
    ("AAA", "data", r"published by aaa|gasprices\.aaa"), ("NBER", "data", r"\bnber\b|national bureau of economic research"),
    ("White House", "gov", r"resolution source: (?:the )?white house|resolution source: donald trump|public statements from donald trump|official information from the trump administration|resolution source: (?:the )?executive branch"), ("New York Times", "news", r"new york times|nytimes"),
    ("Hits Daily Double", "data", r"hits ?daily ?double"), ("Miss Universe Org", "data", r"miss universe organization"),
    ("Governing league", "sports", r"resolution source: the governing league"),
    ("Exchange listing", "data", r"official company filings|exchange.s official listing page|resolution source:[^.]*\bnyse\b"),
    # Nov 23 grade check (unrecognised wording in fine_watch.json):
    ("Golden Globes", "data", r"golden globes"), ("Rockstar Games", "data", r"rockstar games|take-two"),
    ("Riksdag", "gov", r"riksdag"), ("xAI", "data", r"resolution source: xai|official (?:information|announcements?) from xai"),
    ("ISM", "data", r"institute for supply management|\bism\b"),
    ("Marvel", "data", r"resolution source: marvel|official (?:information|announcements?) from marvel"),
    ("TIME", "news", r"time magazine|resolution source: time\b|time's official|time's (?:person|ceo|athlete) of the year"), ("FAA", "gov", r"federal aviation administration|\bfaa\b"),
    ("CDC", "gov", r"\bcdc\b|centers for disease control"), ("FDA", "gov", r"\bfda\b|food and drug administration"),
    ("Supreme Court", "gov", r"resolution source:[^.]*supreme court|official announcements from (?:justice )?(?:alito|thomas|roberts|sotomayor|kagan|gorsuch|kavanaugh|barrett|jackson)\b"), ("Brazil STF", "gov", r"supremo tribunal federal"),
    ("Merriam-Webster", "data", r"merriam-webster"), ("TMZ", "news", r"\btmz\b"),
    ("Credible reporting", "news", r"consensus of credible (?:reporting|sources)"),
    # Nov 26 grade check (unrecognised wording in fine_watch.json):
    ("Ornn", "data", r"\bornn\b"), ("Oxford Wellbeing Centre", "data", r"wellbeing research centre"),
    ("Gemini", "data", r"resolution source:[^.]*\bgemini\b"), ("Apple Podcasts", "data", r"apple podcasts"),
    ("NSIDC", "data", r"national snow (?:&|and) ice data center|\bnsidc\b"),
    ("Department of War", "gov", r"department of war"),
    ("Spain Congress / BOE", "gov", r"congress of deputies|king of spain|bolet[ií]n oficial del estado"),
    ("Greek Presidency", "gov", r"president of the hellenic republic"),
    ("NZ Governor-General", "gov", r"governor-general of new zealand|department of the prime minister and cabinet"),
    ("Swedish Social Democrats", "gov", r"swedish social democratic party"),
    ("State election office", "election", r"resolution source:[^.]*\b(?:[a-z]+ )+secretary of state|board of state canvassers|election division|lieutenant governor.s office"),
    # Nov 30 grade check (unrecognised wording in fine_watch.json; Statistics Canada held back: Polymarket names Trading Economics):
    ("The Weather Company", "data", r"the weather company"), ("Critics Choice Awards", "data", r"critics choice"),
    ("Humanity's Last Exam", "data", r"last exam leaderboard|agi\.safe\.ai|lastexam\.ai|resolution source: humanity's last exam"), ("XTracker", "data", r"xtracker"),
    ("Roll Call", "news", r"resolution source(?: for this market)?(?: is|:) roll call|rollcall\.com"),
    ("RealClearPolling", "data", r"realclear ?polling|realclearpolitics"), ("Silver Bulletin", "data", r"silver bulletin"),
    ("VoteHub", "data", r"votehub"), ("Company earnings materials", "data", r"official company earnings materials"),
    ("arXiv / IACR", "data", r"\barxiv\b|\biacr\b|eprint archive"),
    # Dec 3 grade check (unrecognised wording in fine_watch.json):
    ("OpenRouter", "data", r"openrouter"), ("Financial Times", "news", r"financial times|\bft\.com"),
    ("OMB / OPM", "gov", r"office of management and budget|office of personnel management"),
    ("Nuclear Regulatory Commission", "gov", r"nuclear regulatory commission"),
    ("S&P Global", "data", r"s&p global"), ("Satoshi Index", "crypto", r"satoshi index"),
    ("Green Party (England & Wales)", "gov", r"green party of england"),
    ("Stablecoin issuers", "crypto", r"resolution source:[^.]*\b(?:tether|usdc|circle)\b"),
    # Dec 8 (grade check Dec 7, owner approved): Epoch AI benchmarks; EU named as the resolution source
    ("Epoch AI", "data", r"epoch ai\b|epoch\.ai|epochai\.org"),
    ("European Union", "gov", r"resolution source:[^.]*\b(?:eu|european union|european commission)\b"),
    # Dec 10 grade check (owner approved): home-value indexes, Swiss votes, UK councils, Moonshot AI
    ("Parcl Labs", "data", r"parcl labs"), ("Zillow", "data", r"\bzillow\b"),
    ("Swiss Federal Chancellery", "election", r"swiss federal chancellery|swiss federal statistical office"),
    ("Local council", "election", r"resolution source:[^.]*\b(?:city|borough|county|district) council\b|city of [a-z]+ council"),
    ("Moonshot AI", "data", r"moonshot ai\b"),
    # Dec 14 grade check (owner approved): housing/stats/Nobel/UN/parliaments
    ("Freddie Mac", "data", r"freddie mac"), ("INEGI", "gov", r"\binegi\b|mexican national institute of stat"),
    ("Forbes", "news", r"resolution source:[^.]*\bforbes\b|according to forbes"),
    ("Nobel Committee", "data", r"nobel committee|nobel prize organization|nobelprize\.org"),
    ("United Nations", "gov", r"resolution source: (?:the )?(?:un|united nations)\b"),
    ("National parliament", "gov", r"parliament of finland|finnish government|\briigikogu\b|government of estonia|berlin house of representatives|\bnitijela\b|resolution source: (?:the )?national assembly"),
    # Dec 17 grade check (owner approved): Hong Kong weather, Taiwan government
    ("Hong Kong Observatory", "gov", r"hong kong observatory"),
    ("Taiwan Presidential Office", "gov", r"president of the republic of china|executive yuan"),
    # Dec 20 grade check (owner approved): Bitcoin dominance, Canadian jobs, trade press
    ("TradingView", "data", r"tradingview"), ("Statistics Canada", "gov", r"statistics canada"),
    ("Variety / THR", "news", r"resolution source:[^.]*\b(?:variety|hollywood reporter)\b"),
    # Dec 27 grade check (owner approved): Cloudflare outages, Nasdaq prices
    ("Cloudflare Radar", "data", r"cloudflare radar"), ("Nasdaq", "data", r"resolution source[^.]*\bnasdaq\b(?! private)"),
]
CANCEL = r"50[-/ ]?50|fifty[- ]fifty|refund|\bvoid|cancel|postpone|annul|abandon|last (?:traded|fair)(?: market)? price"   # Dec 14: Kalshi death clause; Dec 17: "last fair market price"
RANK = {"match": 0, "similar": 1, "unknown": 2, "differ": 3}


def sources_in(text):
    t = (text or "").lower()
    return {name: fam for name, fam, pat in SOURCES if _re.search(pat, t)}


# Nov 15: Danger Zone settlement line (who decides the result, clear-cut or a judgement call)
SETTLE_VAGUE = _re.compile(r"credible report|consensus of|widely reported|sole discretion|(?:its|the|our) discretion|"
                   r"in (?:its|our|the) (?:sole )?judg|reasonabl[ey] (?:determine|interpret)|spirit of", _re.I)
SETTLE_SRC = _re.compile(r"(?:primary )?resolution source (?:for this market )?(?:will be|is|shall be)\s+(?:the |an? )?([^.\n]{3,90})", _re.I)
SETTLE_KAL = _re.compile(r"Resolution source: (.+?)\.\s*$")


def _settle_row(text):
    """Cut-off rules (ending in "…") that name no source might name one further on: no grade rather than a wrong C."""
    r = settle_info(text)
    return None if r["g"] == "none" and text.rstrip().endswith(("…", "...")) else r   # Nov 17: Alpha cuts with "..."


def settle_info(text):
    """Nov 15 (owner): who decides the result, and is it clear-cut? -> {"g": clear|mixed|judgement|none, "src": "..."}"""
    t = text or ""
    names = [x.strip() for x in (SETTLE_KAL.search(t).group(1).split(",") if SETTLE_KAL.search(t) else []) if x.strip()]
    if not names:                           # Kalshi lists its own; otherwise the sources we recognise in the rules
        names = [k for k in sources_in(t) if k != "Credible reporting"]
    if not names:                           # else the name after "resolution source ... will be", if it looks like a name
        m = SETTLE_SRC.search(t)
        if m:
            x = _re.sub(r"(?i)^(official (information|data|results?|announcements?) (from|of|by) (the )?)", "", m.group(1))
            x = _re.split(r",| and | or |;|\(| however| but| found at| at http| which", x)[0].strip().rstrip("…")
            if x[:1].isupper() and not _re.match(r"(?i)(a )?consensus|credible", x):
                names = [x]
    vague = bool(SETTLE_VAGUE.search(t))
    g = ("mixed" if vague else "clear") if names else ("judgement" if vague else "none")
    src = ", ".join(names[:2])
    return {"g": g, "src": src[:48] + ("…" if len(src) > 48 else "")}


import collections as _col
FINE_WATCH = {"unknown": _col.Counter(), "seen": set()}
_CUE = _re.compile(r"[^.]*\b(resolution source|resolve[sd]? (?:according to|based on|using|per)|according to|"
                   r"as reported by|reported by|settle[sd]? (?:on|using|based on)|primary source|official (?:data|results?|source|website))\b[^.]*\.", _re.I)


def _watch(text):
    """Nov 12: remember rules sentences that point at a source we don't recognise (reviewed weekly)."""
    text = _re.sub(r"\bU\.S\.", "US", text or "")       # Nov 16: "Resolution source: U.S. ..." was cut at "U."
    h = hash(text)
    if not text or h in FINE_WATCH["seen"]:
        return
    FINE_WATCH["seen"].add(h)
    for m in _CUE.finditer(text):
        sent = " ".join(m.group(0).split())[:160]
        if not sources_in(sent):
            FINE_WATCH["unknown"][sent.lower()] += 1


def fine_print(ra, rb):
    """Compare two sites' rules text: {'src': match|similar|unknown|differ, 'srcs': [...], 'void': same|check|none}."""
    a, b = sources_in(ra), sources_in(rb)
    if not a:
        _watch(ra)
    if not b:
        _watch(rb)
    both = sorted(set(a) & set(b))
    if not a or not b:
        src = "unknown"                                  # one site doesn't name a source in its rules text
    elif both:
        src = "match"
    elif (set(a.values()) | set(b.values()) <= {"news"} or set(a.values()) | set(b.values()) <= {"sports"}   # Nov 16: two sports
          or set(a.values()) | set(b.values()) <= {"news", "election"}   # Nov 20: news call vs official election body
          or set(a) | set(b) <= {"Congress", "White House", "Federal Register", "National Archives"}   # Dec 3: same US law, official records
          or set(a) | set(b) <= {"INEGI", "Trading Economics"}   # Dec 17: Trading Economics republishes INEGI's figure
          or set(a) | set(b) <= {"Statistics Canada", "Trading Economics"}   # Dec 27: and Statistics Canada's rate
          or set(a) | set(b) <= {"Company earnings materials", "SEC EDGAR"}   # Dec 20: the earnings release is filed on EDGAR
          or "Credible reporting" in a or "Credible reporting" in b):                                   # sources = similar
        src = "similar"                                  # different news outlets calling the same result; "a consensus of
                                                         # credible reporting" (Polymarket's stock wording) never counts as a different source
    else:
        src = "differ"
    ca, cb = bool(_re.search(CANCEL, (ra or "").lower())), bool(_re.search(CANCEL, (rb or "").lower()))
    void = "same" if ca and cb else "check" if ca != cb else "none"
    out = {"src": src, "srcs": both or sorted(set(a) | set(b)), "void": void}
    if rules_twin(ra, rb) >= 0.9:                        # Nov 14: the two sites publish the same rules word for word,
        out.update(src="match", twin=True)               # so source, deadline and cancel rules are the same by definition
        out["void"] = "none" if void == "check" else void
    return out


_LEAD = {"will", "does", "do", "is", "are", "has", "have", "can", "did", "would", "could"}
_NOSUBJ = {"the", "a", "an", "who", "which", "what", "when", "how", "next", "any", "us", "u.s.", "fed", "nfl", "nba", "nhl",
           "mlb", "ufc", "epl", "cfb", "cbb", "ipo"}      # Dec 9: "Anthropic IPO ..." is about Anthropic, not "IPO"


def subject(title):
    """Dec 5: the name a question is about, when it opens with one: "AOC announces ..." -> {"aoc"},
    "Will J.B. Pritzker announce ..." -> {"pritzker"}, "SSI public model ..." -> {"ssi"}. Lower-case or generic openers
    ("the", "who", "2028 ...") give an empty set."""
    toks = re.findall(r"[A-Za-z0-9][A-Za-z0-9.'\u2019&-]*", title or "")
    while toks and toks[0].lower() in _LEAD:
        toks = toks[1:]
    out = []
    for t in toks[:3]:
        if not t[0].isupper() or t.lower() in _NOSUBJ:
            break
        out.append(t)
    return {w for t in out for w in key_words(t) if len(w) >= 3}


def name_clash(t1, t2):
    """Dec 5: both questions open with a name and neither name appears anywhere in the other title (AOC vs Pritzker)."""
    s1, s2 = subject(t1), subject(t2)
    if not s1 or not s2:
        return False
    w1, w2 = words(t1), words(t2)
    miss1 = not any(same_word(w, x) for w in s1 for x in w2)
    miss2 = not any(same_word(w, x) for w in s2 for x in w1)
    return miss1 and miss2


HOW_MANY = re.compile(r"(?i)\bhow (?:many|much)\b|\bnumbers?\b")


def score(a, e, alt_ok=False):
    """(score 0-100, flags, outcome map) for Alpha market a vs other-site event e.
    alt_ok (Alpha rows only): when the leading level isn't listed there, score on a level both list."""
    if period_clash(a["title"], e["title"]):
        return 0, [], {}                                        # Nov 12: different month / year / quarter
    if bool(STAGE.search(a["title"])) != bool(STAGE.search(e["title"])):
        return 0, [], {}                                        # Dec 12: "first round winner" / "advance to the runoff" is not
                                                                # the election winner (Chicago 2027 was paired both ways)
    if any(re.search(r"(?i)\bhow (?:many|much)\b", x) and not HOW_MANY.search(y) for x, y in ((a["title"], e["title"]), (e["title"], a["title"]))):
        return 0, [], {}                                        # Dec 31: "Trump on $250 bill" is not "How many bills will Trump sign"
    sd = sides(a["title"])
    text = key_words(e["title"] + " " + e["text"])
    if sd:
        real = [k for k in e["outcomes"] if k.lower() not in ("draw", "tie")]
        if len(real) > 3:
            return 0, [], {}                           # a field of many (a championship), not a head-to-head
        c = [covers(x, text) for x in sd]
        if min(c) < 0.5:
            return 0, [], {}
        name = 50 * (c[0] + c[1]) / 2
    else:
        if name_clash(a["title"], e["title"]):
            return 0, [], {}                                    # Dec 6: checked on the main titles too (SSI vs Tesla got in
                                                                # through Kalshi's per-market question text)
        aw, an, best_j = set(key_words(a["title"])), title_numbers(a["title"]), 0.0
        for t in [e["title"], e.get("alt") or ""] + list((e.get("qs") or {}).values())[:8]:
            ew, en = set(key_words(t)), title_numbers(t)
            if not aw or not ew or (an and en and an != en):
                continue                                        # different line or threshold
            both = {w for w in aw if any(same_word(w, x) for x in ew)}
            diff = (aw ^ ew) & SCOPE
            if diff == {"us"} and (aw ^ ew) == {"us"} and not ((aw | ew) & GLOBAL_CHARTS):
                diff = set()                                    # Nov 28: the ONLY difference is that one names the US (Kalshi
                                                                # often drops it); "Xi visit US" vs "Xi visit Taiwan" stays apart
            if diff:
                continue                                        # one says "US", the other doesn't
            if {w for w in aw ^ ew if re.fullmatch(r"(?:gb|rtx|[abh])\d{2,4}|np|bqp", w)}:
                continue                                        # Dec 2: chip models must match (B300 is not B200)
            if name_clash(a["title"], t):
                continue                                        # Dec 5: AOC is not J.B. Pritzker; SSI is not Tesla
            j = len(both) / (len(aw) + len(ew) - len(both))
            if j >= 0.6 and len(both) >= min(2, len(aw)):
                best_j = max(best_j, j)
        if not best_j:
            return 0, [], {}
        name = 50 * best_j
    if (PROPS & set(words(e["title"]))) and not (PROPS & set(words(a["title"]))):
        return 0, [], {}                                        # totals/spreads are a different market
    if (PROPS & set(words(a["title"]))) and not (PROPS & set(words(e["title"]))) and sides(a["title"]):
        return 0, [], {}                                        # Dec 16: and the other way (Alpha O/U is not Kalshi "Overtime")
    an, en = title_numbers(a["title"]), title_numbers(e["title"])
    if sd and an and en and an != en:
        return 0, [], {}                                        # different line or threshold
    omap = one_each({l: map_outcome(l, e["outcomes"], e.get("ends"), a["end"]) for l in a["outcomes"]})
    lead = lead_of(a["outcomes"])
    if lead.lower() == "yes" and omap.get(lead) is None and not sd:
        k = name_answer(a["title"], e)                          # Nov 29 (owner): "SpaceX largest IPO..." Yes = "SpaceX" on
        if k:                                                   # "Largest IPO by market cap in 2026?"
            omap[lead] = k
    s = name + (20 if omap.get(lead) is not None else 0)
    mo, a_ref = omap.get(lead), a["end"]
    if mo is None and alt_ok:                                   # Nov 28: lead price level not listed there (Alpha $8.40 vs
        alt = [l for l in a["outcomes"] if omap.get(l) is not None]     # Kalshi 50c steps): score on a shared level
        if alt:
            al = max(alt, key=lambda l: a["outcomes"][l] or 0)
            mo = omap[al]
            a_ref = label_date(al, a["end"]) or a["end"]         # Dec 12: a shared DEADLINE is compared on its own date
            s += 15                                             # (RSA-2048: Alpha's last date isn't listed on Kalshi)
    e_end = (label_date(mo) if mo else None) or (e.get("ends") or {}).get(mo) or e["end"]
    hours = abs(a_ref - e_end) / 3600 if a_ref and e_end else 9999
    if same_month(a["title"], e["title"]):
        hours = 0                                               # Nov 28: same named month = same period
    away = max(0.0, (a["end"] - n.timestamp()) / 3600)          # hours until the Alpha market ends
    s += 20 if hours <= max(12, away * 0.03) else 10 if hours <= max(36, away * 0.06) else 0
    mapped = sum(v is not None for v in omap.values())
    need = len(omap)
    if "alphaarcade" in (a.get("url") or "") and omap and all(re.match(r"[\u2191\u2193]", l) for l in omap):
        need = min(len(omap), len(e["outcomes"]))              # Dec 13: an Alpha price ladder (up/down levels) often lists more
                                                                # levels than Polymarket; each level is its own contract, so count
                                                                # the levels the shorter ladder has (Anthropic valuation: 10 of 10)
    s += 10 if mapped >= 0.6 * need else 0                    # most outcomes line up (fields of candidates differ a bit)
    flags = []
    if hours > max(12, away * 0.03):
        flags.append("end dates differ by %s" % ("%dh" % hours if hours < 72 else "%d days" % (hours / 24)))
    if any(l.lower() == "draw" for l in a["outcomes"]) and not omap.get("Draw") and not omap.get("draw"):
        flags.append("draw handled differently")
    ra, re_ = a["rules"].lower(), e["rules"].lower()
    game = sporty(e) or bool(sides(a["title"]))               # Nov 14: a sports check only; "regulation" in a bill's rules is not overtime
    if game and (("regulation" in ra) != ("regulation" in re_) or ("overtime" in ra) != ("overtime" in re_)):
        flags.append("check overtime / extra-time rules")
    fp = fine_print(a["rules"], e["rules"])
    if fp["src"] == "differ":
        flags.append("resolution sources differ (%s)" % ", ".join(fp["srcs"][:4]))
    s = min(100, round(s))
    for trap, why in STAGE_TRAPS:
        if bool(trap(a["title"])) != bool(trap(e["title"])):
            flags.append(why)
            s = min(s, 89)                             # Dec 20 (owner): "OpenAI IPO by" vs Kalshi "When will OpenAI
                                                       # officially announce an IPO?" sat as a SAME 100 top gap for 4 days
                                                       # (16-32c): an announcement comes first, so Kalshi is always higher.
                                                       # Capped at SIMILAR: badge shown, never in the gap math
    for why in rule_traps(a, e):                       # Dec 20 rules check (owner approved): traps in the rules text / ticker
        flags.append(why)
        s = min(s, 89)
    if hours != 9999 and hours > 3 * 365 * 24:        # Dec 20 (owner): ends 3+ years apart = a different contest ("next Israeli
        return 0, flags, {}                            # PM" after the 2026 vote vs after the NEXT election, 2129 days; UK PM in 2026)
    return s, flags, omap


ANNOUNCE = re.compile(r"(?i)\bannounc")
_NOMINATED = re.compile(r"(?i)\bnominat")
_CONFIRMED = re.compile(r"(?i)\bconfirm")
# Dec 20 (owner): automatic wording check. Each trap is a step that comes BEFORE the event (announced, nominated) or a
# different finish line; a pair where only one title names that step is two different questions.
STAGE_TRAPS = [
    (ANNOUNCE.search, "one site settles on an announcement, the other on the event itself"),
    (lambda t: _NOMINATED.search(t) and not _CONFIRMED.search(t), "one site settles on a nomination, the other on a confirmation"),
]
# Dec 20 rules check (owner approved): same titles, but the RULES differ. Huang (Kalshi "must actually leave ... rather than
# merely announcing"), Rubio (Kalshi ticker KXRUBIOANNOUNCEOUT), Avengers ("officially announced" vs "not in wide release"),
# shutdown (Kalshi KXGOVTSHUTLENGTH is a length ladder), Iran deal (Kalshi alone needs sanctions relief), Cabinet (Kalshi
# alone excludes death).
RULE_ANNOUNCE = re.compile(r"(?i)resolves? on the announcement|or announces? (?:that )?(?:he|she|they|it) will|is officially announced|"
                           r"regardless of (?:the effective date|whether|when the specified person|when the announced)|"
                           r"even if the announced change takes effect")   # Dec 31 (owner OK): Hegseth, Ken Martin
RULE_ACTUAL = re.compile(r"(?i)must actually (?:leave|occur|happen)|rather than merely announc|ceases? to be\b|in wide release|"
                         r"ceases? to hold\b|announcements? of a future departure do(?:es)? not qualify")   # Dec 28 (owner OK): Lisa Cook
RULE_SANCTION = re.compile(r"(?i)\bsanction")
RULE_DEATH = re.compile(r"(?i)(?:result of|due to) death is not|death (?:does|will) not count")
# Jan 2, 2027 (owner OK): Kalshi may settle a death in office at the last fair price (Clarence Thomas, Gofman, Cho Jung-tai)
RULE_FAIRDEATH = re.compile(r"(?i)\bdeath\b[^\n]{0,160}?last fair price")   # no [^.]: "(i.e., ...)" has dots
# Dec 23 (owner approved): "will X leave by" pairs where only one site needs the exit to take effect within N months of the
# announcement (Polymarket: "effective within 18 months"). Eisenkot, Huang, Waltz and Gofman all failed the full read on it.
RULE_WITHIN = re.compile(r"(?i)\b(?:effective|takes? effect)\b[^.]{0,40}?\bwithin (\d+|[a-z]+) months?\b")
# Dec 25 (owner approved): "US takes a stake" - Kalshi pays on an announced plan ("announced it is taking"), Polymarket
# needs a completed deal or binding agreement. Kathmandu mayor - merger tie-break alphabetical vs listed order.
RULE_INTENT = re.compile(r"(?i)announced (?:that )?it is taking|announced it will take")
RULE_BINDING = re.compile(r"(?i)binding (?:acquisition )?agreement|completed (?:qualifying )?acquisition")
RULE_MERGE_ABC = re.compile(r"(?i)merge[^.]{0,250}?alphabetical")
RULE_MERGE_ORD = re.compile(r"(?i)merge[^.]{0,250}?in the order")
# Dec 27 (owner approved): Balearic PP - Kalshi counts a joint list only if the party is named first, Polymarket any joint list
RULE_JOINT_FIRST = re.compile(r"(?i)joint list[^.]{0,160}named first")
RULE_JOINT_ANY = re.compile(r"(?i)joint candidate list")
# Dec 26 (owner approved): "Who will Trump pardon": Kalshi counts only grants "in 2027 (ET)", Polymarket from market creation,
# so a late-2026 grant settles them differently (only while that year hasn't started). 2028 president: Kalshi pays on the
# next person inaugurated, Polymarket/Alpha on the AP/Fox/NBC race call.
RULE_INYEAR = re.compile(r"(?i)\bin (20\d\d) \(ET\)")
RULE_FROMOPEN = re.compile(r"(?i)between market creation and [A-Z][a-z]+ \d{1,2}, (20\d\d)")
RULE_INAUG = re.compile(r"(?i)next person inaugurated")
RULE_CALL = re.compile(r"(?i)call the race")
# Dec 28 (owner OK): visits - Kalshi says a stop where the person stays aboard is not a visit (Lai Ching-te, Pahlavi)
RULE_STAYABOARD = re.compile(r"(?i)remains? (?:in|aboard) (?:an|the) (?:airplane|aircraft)|remaining aboard")
# Dec 30 (owner OK): impeachment votes - Polymarket fixes party at taking office, Kalshi uses the roll-call listing
RULE_PARTY_FIXED = re.compile(r"(?i)later change in party affiliation|when they took office")
RULE_PARTY_ROLL = re.compile(r"(?i)listed as (?:republicans?|democrats?) in the clerk")
# Dec 31 (owner OK): Bitcoin $100k - Alpha pays on a closing price, Polymarket on a 1-minute candle high
RULE_CLOSE = re.compile(r"(?i)\bclosing price\b")
RULE_WICK = re.compile(r"(?i)\bcandle\b[^.]{0,120}?\bhigh\b|\"high\" price")
# Jan 1, 2027 (owner OK): AI self-improvement - Kalshi counts any executive or research leader speaking, Polymarket only an
# official representative in an official capacity
RULE_ANYLEADER = re.compile(r"(?i)\b(?:executive|research leader)\b[^.]{0,40}speaking")
RULE_OFFICIALCAP = re.compile(r"(?i)in an official capacity")
RULES_CUT = 1990                                       # Alpha's feed cuts rules at 2,000 characters: a limit missing there may just be cut off


def rule_traps(a, e):
    """Reasons (flags) the two rules texts can settle differently; each caps the pair at SIMILAR."""
    ra, rb, out = a.get("rules") or "", e.get("rules") or "", []
    if (RULE_ANNOUNCE.search(ra) and RULE_ACTUAL.search(rb) and not RULE_ANNOUNCE.search(rb)) or \
       (RULE_ANNOUNCE.search(rb) and RULE_ACTUAL.search(ra) and not RULE_ANNOUNCE.search(ra)):
        out.append("rules: one site pays on an announcement, the other on the event itself")
    tick = e["url"].rsplit("/", 1)[-1].lower() if "kalshi.com" in (e.get("url") or "") else ""
    if "fomcdissent" in tick and re.search(r"(?i)fed funds rate decision", ra + rb):   # Dec 31 (owner OK): Kalshi counts balance-sheet dissents
        out.append("Kalshi also counts dissents on the balance sheet, the other site only on the rate")
    if "announce" in tick and not ANNOUNCE.search(a["title"]) and not RULE_ANNOUNCE.search(ra):
        out.append("Kalshi settles on an announcement")
    if "length" in tick and not re.search(r"(?i)how long|length|days", a["title"]):
        out.append("Kalshi market is about how long it lasts")
    lack = e if RULE_SANCTION.search(ra) else a        # Dec 27 (owner OK): no flag when the side without the word is Alpha's cut-off feed
    if bool(RULE_SANCTION.search(ra)) != bool(RULE_SANCTION.search(rb)) and not (
            "alphaarcade.com" in (lack.get("url") or "") and len(lack.get("rules") or "") >= RULES_CUT):
        out.append("one site requires sanctions relief")
    if bool(RULE_DEATH.search(ra)) != bool(RULE_DEATH.search(rb)):
        out.append("one site excludes leaving through death")
    fa_, fb_ = RULE_FAIRDEATH.search(ra), RULE_FAIRDEATH.search(rb)
    if bool(fa_) != bool(fb_) and not re.search(r"(?i)\bdeath\b|\bdies\b", rb if fa_ else ra):
        out.append("one site may settle a death in office at the last fair price")
    wa, wb = RULE_WITHIN.search(ra), RULE_WITHIN.search(rb)
    if (wa or wb) and ra and rb:
        if wa and wb:
            clash = wa.group(1).lower() != wb.group(1).lower()
        else:
            side = e if wa else a                      # Dec 27 (owner OK): the cut-off allowance is for Alpha's feed only;
            clash = "alphaarcade.com" not in (side.get("url") or "") or len(rb if wa else ra) < RULES_CUT   # Cho Jung-tai (Kalshi) slipped through
        if clash:
            out.append("only one site needs the exit to take effect within %s months" % (wa or wb).group(1))
    if (RULE_INTENT.search(ra) and RULE_BINDING.search(rb)) or (RULE_INTENT.search(rb) and RULE_BINDING.search(ra)):
        out.append("one site pays on an announced plan, the other needs a binding deal")
    if (RULE_MERGE_ABC.search(ra) and RULE_MERGE_ORD.search(rb)) or (RULE_MERGE_ABC.search(rb) and RULE_MERGE_ORD.search(ra)):
        out.append("merger tie-break differs (alphabetical vs listed order)")
    if (RULE_JOINT_FIRST.search(ra) and RULE_JOINT_ANY.search(rb) and not RULE_JOINT_FIRST.search(rb)) or \
       (RULE_JOINT_FIRST.search(rb) and RULE_JOINT_ANY.search(ra) and not RULE_JOINT_FIRST.search(ra)):
        out.append("joint lists counted differently")
    ya, yb, fa, fb = RULE_INYEAR.search(ra), RULE_INYEAR.search(rb), RULE_FROMOPEN.search(ra), RULE_FROMOPEN.search(rb)
    y = (ya if ya and fb and ya.group(1) == fb.group(1) else None) or (yb if yb and fa and yb.group(1) == fa.group(1) else None)
    if y and datetime.now(timezone.utc).year < int(y.group(1)):
        out.append("one site counts only from Jan 1, the other from market creation")
    if (RULE_INAUG.search(ra) and RULE_CALL.search(rb)) or (RULE_INAUG.search(rb) and RULE_CALL.search(ra)):
        out.append("one site pays on inauguration, the other on the media call")
    if "visit" in ra.lower() and "visit" in rb.lower() and bool(RULE_STAYABOARD.search(ra)) != bool(RULE_STAYABOARD.search(rb)):
        out.append("only one site excludes stops where the person stays aboard")
    if (RULE_PARTY_FIXED.search(ra) and RULE_PARTY_ROLL.search(rb)) or (RULE_PARTY_FIXED.search(rb) and RULE_PARTY_ROLL.search(ra)):
        out.append("party membership counted at different times")
    if (RULE_CLOSE.search(ra) and RULE_WICK.search(rb) and not RULE_CLOSE.search(rb)) or \
       (RULE_CLOSE.search(rb) and RULE_WICK.search(ra) and not RULE_CLOSE.search(ra)):
        out.append("one site pays on a closing price, the other on an intraday high")
    if (RULE_ANYLEADER.search(ra) and RULE_OFFICIALCAP.search(rb) and not RULE_ANYLEADER.search(rb)) or \
       (RULE_ANYLEADER.search(rb) and RULE_OFFICIALCAP.search(ra) and not RULE_ANYLEADER.search(ra)):
        out.append("one site counts any executive or research leader speaking, the other only an official announcement")
    return out


def name_answer(a_title, e):
    """Nov 29: the answer on the other site named in Alpha's yes/no title: the words Alpha's title has that the other
    title doesn't ("spacex") must be exactly one listed answer's name. None if no answer, or more than one, fits."""
    extra = set(key_words(a_title)) - set(key_words(e["title"]))
    if not extra:
        return None
    hits = [k for k in e["outcomes"] if k.lower() not in ("yes", "no") and key_words(k)
            and all(any(same_word(w, x) for x in extra) for w in key_words(k))]
    return hits[0] if len(hits) == 1 else None


NAMEQ = re.compile(r"(?i)^\s*(who\b|next\b|which person\b)")


def shared_names(a, e):
    """Nov 29: how many of Alpha's named answers (people, parties) are also answers on the other site."""
    names = [l for l in a["outcomes"] if l.lower() not in ("yes", "no", "other") and key_words(l) and not numbers(l)]
    return sum(1 for l in names if any(covers(l, key_words(k)) >= 1.0 for k in e["outcomes"]))


def build_index(events):
    """word prefix -> events containing it (fast first pass)."""
    idx = {}
    for i, e in enumerate(events):
        for w in set(key_words(e["title"] + " " + e["text"])):
            idx.setdefault(w[:4], set()).add(i)
    return idx


def candidates(a, events, idx):
    ws = set(key_words(a["title"]))
    for w in list(ws):
        ws.update(ALIAS.get(w, []))
    hits = {}
    for w in ws:
        for i in idx.get(w[:4], ()):
            hits[i] = hits.get(i, 0) + 1
    need = 2 if len(ws) >= 2 else 1
    return [events[i] for i, c in hits.items() if c >= need]


def same_question(t1, t2):
    """True when two titles ask the same thing word for word (ignoring filler words) with the same numbers."""
    k1, k2 = set(key_words(t1)), set(key_words(t2))
    return len(k1) >= 2 and k1 == k2 and numbers(t1) == numbers(t2)


def twin_question(a, e):
    """Nov 29: the same question, either word for word (2+ key words) or, for a short title like "10.0 or above
    earthquake before 2027?", the same key words AND the same rules text (Alpha copied Polymarket's rules)."""
    if same_question(a["title"], e["title"]):
        return True
    k1, k2 = set(key_words(a["title"])), set(key_words(e["title"]))
    return bool(k1) and k1 == k2 and numbers(a["title"]) == numbers(e["title"]) and rules_twin(a.get("rules"), e.get("rules")) >= 0.95


def rules_twin(r1, r2):
    """0-1: how alike the opening of two rule texts is (Alpha Arcade often copies Polymarket's rules)."""
    c = lambda t: " ".join(words(t))[:260]
    return round(SequenceMatcher(None, c(r1), c(r2)).ratio(), 2) if r1 and r2 else 0.0


def same_keys(t1, t2):
    """Dec 12: every key word of each title has a match in the other (order and filler words ignored). Numbers must
    agree when both titles have them ("Oscars 2027: Best Picture Winner" = "Oscar Winner: Best Picture")."""
    k1, k2 = key_words(t1), key_words(t2)
    if len(k1) < 2 or len(k2) < 2:
        return False
    n1, n2 = numbers(t1), numbers(t2)
    if n1 and n2 and n1 != n2:
        return False
    return all(any(same_word(w, x) for x in k2) for w in k1) and all(any(same_word(w, x) for x in k1) for w in k2)


def ladder_overlap(a, e):
    """Dec 12: how many of Alpha's deadline options fall within 2 days of one of the other site's deadlines."""
    ad = [d for d in (label_date(l, a["end"]) for l in list(a["outcomes"])[:20]) if d]
    if len(ad) < 2:
        return 0
    ed = [d for d in [label_date(k) for k in list(e["outcomes"])[:40]] + list((e.get("ends") or {}).values()) if d]
    return sum(any(abs(x - y) <= 2 * 86400 for y in ed) for x in ad)


LOOSE_DAYS = 135         # identical question: listed end dates may differ by up to this many days and still be scored


def best_match(a, events, idx, loose=False):
    best = (0, [], {}, None)
    away = max(0.0, a["end"] - n.timestamp())
    for e in candidates(a, events, idx):
        ends = [x for x in [e["end"]] + list((e.get("ends") or {}).values()) +
                [label_date(k) for k in list(e["outcomes"])[:40]] if x]
        gap_s = min(abs(a["end"] - x) for x in ends) if a["end"] and ends else 0
        if gap_s > max(4 * 86400, away * 0.15) and not (
                loose and gap_s <= LOOSE_DAYS * 86400 and twin_question(a, e)) and not (
                loose and NAMEQ.match(a["title"] or "") and shared_names(a, e) >= 3) and not (   # Nov 29: "who will be next X"
                loose and ladder_overlap(a, e) >= 2) and not (   # Dec 12: two deadlines in common (RSA-2048: Alpha ends 2028, Kalshi 2035)
                gap_s <= 16 * 86400 and same_month(a["title"], e["title"])) and not (   # Nov 28: monthly contracts settle days later
                gap_s <= 400 * 86400 and same_keys(a["title"], e["title"]) and shared_names(a, e) >= 3):   # Dec 12: Oscars,
                                                       # Nigeria: same title, same field; one site lists a later settle date
            continue                                   # Nov 14: for Alpha rows, word-for-word the same question still gets scored
        s, fl, om = score(a, e, alt_ok=loose)
        if s > best[0]:
            best = (s, fl, om, e)
    return best


def why(a, e):
    """Log helper (Nov 14): 'score / days apart / DATE-GATE' for one Alpha market against one event."""
    ends = [x for x in [e["end"]] + list((e.get("ends") or {}).values()) +
            [label_date(k) for k in list(e["outcomes"])[:40]] if x]
    away = max(0.0, a["end"] - n.timestamp())
    d = min(abs(a["end"] - x) for x in ends) if a["end"] and ends else 0
    gate = d > max(4 * 86400, away * 0.15)
    return "%d/%dd%s/twin %.2f" % (score(a, e)[0], d / 86400, "/DATE-GATE" if gate else "", rules_twin(a.get("rules"), e.get("rules")))


SPORTY = ("sport", "esports", "soccer", "football", "basketball", "baseball", "hockey", "nfl", "nba", "mls",
          "nhl", "mlb", "ufc", "mma", "tennis", "f1", "golf", "league", "cricket", "boxing", "games")
PK_MIN_POLY_VOLUME = 5000       # same floor make_gaps.py uses for Polymarket


def sporty(e):
    # Jan 1: short league names as whole words only ("Military Conflict" contains "nfl")
    return any(any((re.search(r"(?<![a-z])" + t + r"(?![a-z])", (c or "").lower()) if len(t) <= 3 else t in (c or "").lower())
                   for t in SPORTY) for c in e.get("categories") or []) \
        or bool(sides(e["title"]))


REVIEW = []      # Dec 12 (owner): near-miss / SIMILAR pairs with both rules texts, written to match_review.json every run


def review(kind, a_title, a_url, a_rules, e, s, fl, om, prices=None, fp=None):
    """Dec 12: keep a pair someone should read before it can count (score 50-89, or SIMILAR)."""
    REVIEW.append({"kind": kind, "score": s, "flags": fl, "fine": fp or {}, "title": a_title, "url": a_url,
                   "other": e["title"], "other_url": e["url"], "map": {k: v for k, v in list((om or {}).items())[:6]},
                   "prices": prices or {}, "rules": (a_rules or "")[:600], "other_rules": (e.get("rules") or "")[:600]})


STAGE = re.compile(r"(?i)\bfirst round\b|\brunoff\b|\badvance\b|\bsecond round\b")
FILLER_WIN = {"winner", "winners", "win", "wins", "next", "who"}
ELECTION = re.compile(r"(?i)\b(election|primary|nominee|nomination|mayoral|caucus)\b")
TITLE_OF_YEAR = re.compile(r"(?i)\b(person|ceo|athlete|entertainer)s? of the year\b")
NOTE_ELECTION = "results: one site may settle on a media call, the other on the official count"
NOTE_SEATS = "ties on seats are broken differently"
NOTE_JOINT = "joint winners are counted slightly differently"
NOTE_TIE = "ties: Polymarket pays the first name alphabetically, Kalshi pays a separate 'Tie' market"   # Dec 20 (rules read)
NOTE_MEET = "both need an in-person meeting where they interact; edge cases are worded differently (read both rules)"
NOTE_IMPEACH = "both settle on the House passing articles of impeachment; Kalshi also needs him still in office at the vote"
MEET = re.compile(r"(?i)\bmeets?\b")
_NOT_NAME = {"Will", "When", "Who", "The", "In", "By", "Before", "With", "And", "During", "His", "Term", "Ends", "Again", "Be"}


def title_names(t):
    """Dec 13: the capitalised names in a title (Trump, Putin, Kim Jong Un), filler words left out."""
    return {w for w in re.findall(r"[A-Z\u00c0-\u024f][\w\u00c0-\u024f'.-]+", t) if w not in _NOT_NAME}


def keys_no_filler(t):
    return [w for w in key_words(t) if w not in FILLER_WIN]


def same_keys_loose(t1, t2):
    """Dec 12: same_keys, ignoring "winner / next / who" ("2027 Chicago Mayoral Election" = "Chicago mayoral election
    winner? (2027)")."""
    k1, k2 = keys_no_filler(t1), keys_no_filler(t2)
    if len(k1) < 2 or len(k2) < 2:
        return False
    n1, n2 = numbers(t1), numbers(t2)
    if n1 and n2 and n1 != n2:
        return False
    return all(any(same_word(w, x) for x in k2) for w in k1) and all(any(same_word(w, x) for x in k1) for w in k2)


def family_note(p, e, fl, fp):
    """Dec 12 (owner): families of pairs whose rules were read on Dec 12 and match apart from one known difference.
    Returns the note to show (the pair then counts as SAME, grade B), or None. Each needs: same title words, a source
    that isn't different, and the end date as the only flag (or no flag)."""
    if fp.get("src") == "differ" or (fl and not all("end dates differ" in x for x in fl)):
        return None
    pt, et, pr, er = p["title"], e["title"], (p.get("rules") or ""), (e.get("rules") or "")
    if award_twin(p, e, fl or ["end dates differ"], fp):
        return NOTE_TIE
    if TITLE_OF_YEAR.search(pt) and TITLE_OF_YEAR.search(et) and same_keys_loose(pt, et) and numbers(pt) and numbers(pt) == numbers(et):
        return NOTE_JOINT                                       # FT Person of the Year, TIME CEO of the Year
    if MEET.search(pt) and MEET.search(et) and title_names(pt) == title_names(et) and len(title_names(pt)) >= 2 \
            and re.search(r"(?i)in person|physically present", pr + " " + er) and not re.search(r"(?i)together", pt + " " + et):
        return NOTE_MEET                                        # Dec 13 (rules read): Trump-Putin, Putin-Zelenskyy, Trump-Kim, Bolsonaro
    if re.search(r"(?i)\bimpeach", pt) and re.search(r"(?i)\bimpeach", et) and title_names(pt) & title_names(et) \
            and not re.search(r"(?i)remov|convict", pt + " " + et) and "house of representatives" in (pr + " " + er).lower():
        return NOTE_IMPEACH                                     # Dec 13 (rules read): Trump impeached before his term ends
    if re.search(r"(?i)\bballot\b|turnout|vote share|share of the vote|margin|how many|seats won|by how much", pt + " " + et):
        return None                                             # Dec 12: winner questions only (not ballot access, counts, margins)
    if ELECTION.search(pt) and ELECTION.search(et) and same_keys_loose(pt, et):
        if re.search(r"(?i)inaugurat|sworn in|takes office", pr + " " + er):
            return None                                         # one side settles on who takes office (2028 president, Kentucky)
        if re.search(r"(?i)most seats|greatest number of seats", pr + " " + er):
            return NOTE_SEATS                                   # Estonia, Goa
        return NOTE_ELECTION                                    # Nigeria, Serbia, Chicago, Kathmandu, KY / MS nominees, SC / NV primaries
    return None


AWARD = re.compile(r"(?i)\b(oscars?|academy awards?|golden globes?|grammys?|critics choice|emmys?|baftas?|"
                   r"sag awards?|screen actors guild|tony awards?|tonys)\b")
CEREMONY = re.compile(r"(?i)\b(\d{1,3})(?:st|nd|rd|th)\s+(?:annual\s+)?(academy awards?|golden globe|critics choice|grammy|"
                      r"primetime emmy|emmy|british academy|bafta|screen actors guild|sag award|tony award)")


def award_twin(p, e, fl, fp):
    """Dec 12 (owner): an award category listed on both sites. Rules read for all 26 pairs on Dec 12: same ceremony, same
    category, same official source; Polymarket pays one winner in a tie (alphabetical), Kalshi pays every winner.
    True only when the titles have the same key words, the same ceremony number is in both rules texts, the source
    matches and the end date is the only flag."""
    if not (AWARD.search(p["title"]) and AWARD.search(e["title"]) and same_keys(p["title"], e["title"])):
        return False
    if fp.get("src") != "match" or not fl or not all("end dates differ" in x for x in fl):
        return False
    c1 = {(m.group(1), m.group(2).lower()[:6]) for m in CEREMONY.finditer(p["rules"] or "")}
    c2 = {(m.group(1), m.group(2).lower()[:6]) for m in CEREMONY.finditer(e["rules"] or "")}
    return bool(c1) and c1 == c2


def poly_kalshi(poly, kalshi, used):
    """Polymarket <-> Kalshi pairs with no Alpha market in between (non-sports only)."""
    ks = [e for e in kalshi if not sporty(e)]
    idx = build_index(ks)
    best = {}                                          # kalshi url -> best row, so each Kalshi event is used once
    for p in poly:
        if p["url"] in used or sporty(p) or p["volume"] < PK_MIN_POLY_VOLUME:
            continue
        outs = p["outcomes"]
        if len(outs) == 1:
            outs = {"Yes": next(iter(outs.values()))}  # one-question event: compare it as Yes
        pe = p.get("ends") or {}
        own = pe.get(lead_of(outs)) if len(p["outcomes"]) > 1 else next(iter(pe.values()), None)
        a = {"id": p["url"], "title": p["title"], "end": own or p["end"], "outcomes": outs, "rules": p["rules"]}
        s, fl, om, e = best_match(a, ks, idx)
        if (not e or s < 90) and len(p["outcomes"]) > 1:
            # Nov 14: deadline ladder where Kalshi lists fewer deadlines: try each deadline by itself, soonest first
            full = outs
            for lbl in sorted([l for l in full if full[l] is not None and pe.get(l) and label_date(l)], key=lambda l: pe[l])[:3]:
                a1 = dict(a, end=pe[lbl], outcomes={lbl: full[lbl]})
                s1, fl1, om1, e1 = best_match(a1, ks, idx)
                if e1 and s1 > s and om1.get(lbl) is not None:
                    s, fl, om, e, a, outs = s1, fl1, om1, e1, a1, a1["outcomes"]
        if e and 50 <= s < 70:
            review("poly-kalshi near miss", p["title"], p["url"], p["rules"], e, s, fl, om)
        if not e or s < 70:
            continue
        lead = lead_of(outs)
        fp = fine_print(p["rules"], e["rules"])
        note = family_note(p, e, fl, fp) if s < 90 else None   # Dec 12 (owner): award / election / of-the-year families,
        if note:                                       # rules read: SAME, grade B, the one known difference shown on the gap
            s, fl = 90, []
            fp = dict(fp, note=note)
        label = "SAME" if s >= 90 else "SIMILAR"
        if label == "SIMILAR":
            review("poly-kalshi similar", p["title"], p["url"], p["rules"], e, s, fl, om,
                   {"polymarket": outs.get(lead), "kalshi": e["outcomes"].get(om.get(lead))}, fp)
        k = {"url": e["url"], "title": e["title"], "score": s, "flags": fl, "label": label, "fine": fp,
             "volume": round(e["volume"]), "volume24h": round(e["volume24h"]), "matched_outcome": om.get(lead),
             "outcomes": {l: e["outcomes"][x] for l, x in om.items() if x is not None},
             "book": {l: (e.get("book") or {}).get(x) for l, x in om.items() if x is not None},
             "spread": {l: (e.get("spr") or {}).get(x) for l, x in om.items() if x is not None},
             "fr": site_fee(e, om.get(lead))}
        row = {"title": p["title"], "close": datetime.fromtimestamp(a["end"] or e["end"], timezone.utc).strftime(f),
               "sites": {"polymarket": {"url": p["url"], "title": p["title"], "score": s, "flags": fl, "label": label, "fine": fp,
                                        "volume": round(p["volume"]), "volume24h": round(p["volume24h"]),
                                        "matched_outcome": lead, "outcomes": outs,
                                        "spread": (p.get("spr") or {}) if len(p["outcomes"]) > 1 else
                                                  {"Yes": next(iter((p.get("spr") or {}).values()), None)},
                                        "book": {lead: (p.get("book") or {}).get(lead if len(p["outcomes"]) > 1 else next(iter(p["outcomes"])))},
                                        "fr": site_fee(p, lead if len(p["outcomes"]) > 1 else next(iter(p["outcomes"])))},
                         "kalshi": k},
               "flags": fl, "score": s, "categories": (p.get("categories") or []) + (e.get("categories") or []),
               "outcome": lead, "prices": {"polymarket": outs[lead], "kalshi": k["outcomes"].get(lead)},
               "label": label, "pair": "polymarket-kalshi"}
        ps = [v for v in row["prices"].values() if v is not None]
        row["gap"] = round(max(ps) - min(ps), 1) if len(ps) > 1 and label == "SAME" else None
        if e["url"] not in best or s > best[e["url"]]["score"]:
            best[e["url"]] = row
    return list(best.values())


# ---------------- movers ----------------
MOVE_MIN = {"polymarket": 5, "kalshi": 5, "alpha": 3}   # points (cents) moved in 24h. Jan 1 (owner): 3 for Alpha, to show more of it
MOVE_VOL = {"polymarket": 25000, "kalshi": 15000, "alpha": 100}  # 24h volume: $ / contracts / $
LADDER = re.compile(r"(?i)^\s*[↑↓▲▼⬆⬇]?\s*(above|below|over|under|between|at least|at most|more than|less than|fewer than|"
                    r"[$<>≥≤]\s*\d|\d[\d,.]*\s*(%|[kmb]\b|\+|$))")
# Nov 12: price-target markets ("What price will Bitcoin hit…", "Bitcoin above $X on…") swing all day without news
PRICE_TITLE = re.compile(r"(?i)\bwhat price will\b|\bprice (?:of|on|at)\b.*\b(?:on|at|by|end of)\b|"
                         r"\b(?:bitcoin|btc|ethereum|eth|solana|sol|xrp|doge|dogecoin|bnb|cardano|ada|algorand|algo|"
                         r"gold|silver|oil|wti|brent|s&p|nasdaq|dow|tesla|nvidia)\b.*\b(?:above|below|hit|reach|range|price)\b")
# Nov 13: "by how much" markets (margin of victory, vote-share ranges) swing between thin ranges without news
MARGIN_TITLE = re.compile(r"(?i)\bmargin\b|\bby how much\b|\bvote share\b|\bshare of the vote\b|\bpercentage of the vote\b")
MARGIN_LABEL = re.compile(r"(?i)\d+(?:\.\d+)?\s*\+?\s*(?:pts?|points?)\b|\b\d+(?:\.\d+)?\s*(?:to|-|–)\s*\d+(?:\.\d+)?\s*%")
MENTION = re.compile(r"(?i)\b(say|says|mention|mentions|tweet|tweets|post)\b|view count|top \d+ (song|album)")
MOVE_TOP, MOVE_ALPHA, MOVE_MAX_CRYPTO = 30, 4, 5   # Nov 10: 30 for the full Movers page (homepage shows 3)
NAMES = {"alpha": "Alpha Arcade", "polymarket": "Polymarket", "kalshi": "Kalshi"}


def why_link(title):
    q = " ".join(key_words(title)[:6]) or title
    return "https://news.google.com/search?" + urllib.parse.urlencode({"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"})


def alpha_trades(alpha):
    """Nov 13: remember when each Alpha Arcade market last traded (alpha_trades.json, keyed by URL).
    Traded = 24h volume above 0, or total volume went up since last run. A market seen for the first time
    with no trading today counts as last traded 24 h ago. make_gaps.py ignores Alpha prices with no trade in 48 h."""
    try:
        st = json.load(open("alpha_trades.json"))
    except Exception:
        st = {}
    now, out = n.timestamp(), {}
    for a in alpha:
        u, v = a["url"], a["volume"]
        old = st.get(u) or {}
        # Dec 1: a total that was read as 0 (Alpha's multi-answer markets, see load_alpha) is a new baseline, not a trade
        traded = a["volume24h"] > 0 or (old and old.get("vol", 0) > 0 and v > old["vol"] + 0.5)
        last = now if traded else old.get("last", now - 24 * 3600)
        out[u] = {"last": round(last), "vol": round(v, 2)}
    json.dump(out, open("alpha_trades.json", "w"), separators=(",", ":"))
    stale = sum(now - x["last"] > 48 * 3600 for x in out.values())
    print("Alpha trades: %d markets, %d with no trade in 48h (their prices are left out of the Gap Scanner)" % (len(out), stale))


def alpha_changes(alpha):
    """Alpha has no 24h change in its data: keep hourly snapshots and compare with ~24h ago."""
    try:
        hist = json.load(open("alpha_hist.json"))
    except Exception:
        hist = []
    now = n.timestamp()
    snap = {a["id"]: {k: v for k, v in a["outcomes"].items() if v is not None} for a in alpha}
    hist = [h for h in hist if now - h["t"] <= 26 * 3600] + [{"t": now, "p": snap}]
    json.dump(hist, open("alpha_hist.json", "w"), separators=(",", ":"))
    old = [h for h in hist if now - h["t"] >= 20 * 3600]
    if not old:
        print("Movers: Alpha history is %.1fh old, needs 20h before Alpha moves show" % ((now - hist[0]["t"]) / 3600))
        return {}
    base = old[-1]["p"]                                  # the snapshot closest to 24h ago
    return {i: {k: round(v - base[i][k], 1) for k, v in o.items() if k in base.get(i, {})} for i, o in snap.items()}


def mover_cross(out, src, alpha, sites):
    """Nov 12: for each mover, find the SAME market on the other two sites with the Gap Scanner's matcher
    (score >= 90 only, never a weak match) and record that site's price for the same outcome in r["also"]."""
    pools = {"alpha": [dict(a, text=a.get("text") or "") for a in alpha if not sporty(a)],
             "polymarket": [e for e in sites.get("polymarket", []) if not sporty(e)],
             "kalshi": [e for e in sites.get("kalshi", []) if not sporty(e)]}
    idxs = {s: build_index(p) for s, p in pools.items()}
    found = 0
    for r in out:
        e, k = src[(r["site"], r["url"])]
        outs = e["outcomes"] if len(e["outcomes"]) > 1 else {"Yes": next(iter(e["outcomes"].values()))}
        key = k if k in outs else ("Yes" if "Yes" in outs else None)
        if key is None:
            continue
        a = {"id": e["url"], "title": e["title"], "end": e["end"], "outcomes": outs, "rules": e.get("rules") or ""}
        r["also"] = {}
        for other, pool in pools.items():
            if other == r["site"] or not pool:
                continue
            s, fl, om, m = best_match(a, pool, idxs[other])
            if not m or s < 90 or om.get(key) is None:
                continue
            p = m["outcomes"].get(om[key])
            if p is not None and not (other == "alpha" and p == 50):
                r["also"][other] = p
                r.setdefault("also_url", {})[other] = m["url"]
        found += bool(r["also"])
    print("Movers: %d of %d matched on another site (SAME, score 90+)" % (found, len(out)))


def movers(alpha, sites):
    rows = []
    soon = n.timestamp() + 3 * 86400                     # skip markets ending within 3 days (daily/weekly ranges)
    achg = alpha_changes(alpha)
    for a in alpha:
        if sporty(a) or a["end"] < soon or a["volume24h"] < MOVE_VOL["alpha"]:
            continue
        for k, c in (achg.get(a["id"]) or {}).items():
            p = a["outcomes"][k]
            if p is None or p == 50 or round(p - c, 1) == 50:
                continue                                 # Dec 27 (owner): 50.0c is Alpha's placeholder when nobody is quoting, not a move
            rows.append(("alpha", a, k, a["outcomes"][k], c, a["volume24h"]))
    for site in ("polymarket", "kalshi"):
        for e in sites[site]:
            if sporty(e) or (e["end"] and e["end"] < soon):
                continue
            for k, c in (e.get("chg") or {}).items():
                v = (e.get("v24") or {}).get(k, 0)
                if v >= MOVE_VOL[site]:
                    rows.append((site, e, k, e["outcomes"].get(k), c, v))
    best, src = {}, {}
    for site, e, k, p, c, v in rows:
        if p is None or not (5 <= p <= 95) or abs(c) < MOVE_MIN[site]:
            continue
        if LADDER.match(k or "") or PRICE_TITLE.search(e["title"]) or MARGIN_TITLE.search(e["title"]) or \
                MARGIN_LABEL.search(k or "") or MENTION.search(e["title"]) or \
                any("mention" in (x or "").lower() for x in e.get("categories") or []):
            continue                                     # price brackets and word-mention markets swing for no news
        if k == e["title"] or len(k) > 45 or k.lower() == "yes":
            k = "Yes"                                    # one-question market: the label is the question
        key = (site, e["url"])
        if key not in best or abs(c) > abs(best[key]["change"]):
            src[key] = (e, k)
            best[key] = {"title": e["title"], "outcome": k, "site": site, "name": NAMES[site], "price": p,
                         "change": c, "prev": round(p - c, 1), "vol24": round(v), "url": e["url"],
                         "why": why_link(e["title"]), "category": (e.get("categories") or ["Other"])[0] or "Other",
                         "crypto": any("crypto" in (x or "").lower() or "financ" in (x or "").lower()
                                       for x in e.get("categories") or [])}
    import math
    allr = sorted(best.values(), key=lambda r: -abs(r["change"]) * math.log10(max(r["vol24"], 10)))
    out, crypto = [r for r in allr if r["site"] == "alpha"][:MOVE_ALPHA], 0
    for r in allr:
        if len(out) >= MOVE_TOP:
            break
        if r in out or (r["crypto"] and crypto >= MOVE_MAX_CRYPTO):
            continue
        crypto += r["crypto"]
        out.append(r)
    out.sort(key=lambda r: -abs(r["change"]) * math.log10(max(r["vol24"], 10)))
    try:
        mover_cross(out, src, alpha, sites)
    except Exception as err:
        print("Movers cross-site lookup failed:", err)
    json.dump({"updated": n.strftime(f), "note": "Biggest 24-hour price moves with real trading behind them. No sports. "
               "\"Why?\" opens a news search, not our analysis.", "movers": out}, open("movers.json", "w"), indent=1)
    cnt = {s_: sum(r["site"] == s_ for r in allr) for s_ in NAMES}
    print("Movers: %d shown | candidates Poly %d, Kalshi %d, Alpha %d" % (len(out), cnt["polymarket"], cnt["kalshi"], cnt["alpha"]))
    for r in out:
        print("  %+5.1f | %-11s | %s | %s | now %s | 24h vol %s" % (r["change"], r["name"], r["title"][:44], r["outcome"][:16], r["price"], r["vol24"]))


# ---------------- calendar links ----------------
CAL_SETTLE_DAYS = 14     # Nov 12: a calendar market must settle within 14 days of the event (was 45);
CAL_SETTLE_POLITICS = 30 # elections settle at certification, weeks after the vote
def calendar_links(alpha, sites):
    """For each catalysts.json event with "find" word-sets, pick each site's own market for it
    (title holds every word of a set; earlier sets win, then the market settling closest to the event date).
    Skips word-mention and combo markets. Writes cal_links.json.
    Nov 12, stricter: the market must settle within CAL_SETTLE_DAYS (politics: CAL_SETTLE_POLITICS) of the event (it has to be about this event,
    not just the same topic), and any month/year in its title must match the event's (e.g. 'CPI (Oct)')."""
    try:
        cats = json.load(open("catalysts.json"))["events"]
    except Exception as err:
        print("Calendar links: no catalysts.json -", err)
        return
    pools = {"alpha": alpha, "polymarket": sites.get("polymarket", []), "kalshi": sites.get("kalshi", [])}
    rx = lambda w: re.compile(r"(?<![a-z0-9])" + re.escape(w.lower()))
    skip = re.compile(r"\b(say|said|mention|mentions|combo|parlay|postpone[ds]?|postponement|cancel(?:s|ed|led|lation)?|"
                      r"delay(?:s|ed)?|reschedul(?:e|ed|ing))\b")   # word-mention, combo and "will it be postponed" side bets
                                                                   # aren't the event itself (postponed/cancelled added Nov 12)
    clock = re.compile(r"\b\d{1,2}(:\d\d)?\s*(am|pm)\b")   # Nov 12: "Silver at 2:30pm ET · FOMC minutes" is a price bet, not the event
    out = {}
    for c in cats:
        finds = c.get("find") or []
        try:
            when = datetime.strptime(c["date"], f).replace(tzinfo=timezone.utc).timestamp()
        except (KeyError, ValueError):
            continue
        if not finds or not (n.timestamp() - 2 * 86400 <= when <= n.timestamp() + 60 * 86400):
            continue
        days = CAL_SETTLE_POLITICS if c.get("cat") == "politics" else CAL_SETTLE_DAYS
        if isinstance(c.get("settle_days"), int) and 0 < c["settle_days"] <= 90:
            days = c["settle_days"]   # Dec 1 (owner OK): per-event window for year-end markets that close weeks later
        stop = when + days * 86400
        if c.get("end"):                                    # multi-day events (summits): count from the last day
            try:
                stop = datetime.strptime(c["end"], "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() + days * 86400
            except ValueError:
                pass
        ev_d = datetime.fromtimestamp(when, timezone.utc)
        ev_m = {ev_d.month} | periods(" ".join(re.findall(r"\(([^)]*)\)", c["name"])))[0]   # release month + the month it covers
        ev_y = {str(ev_d.year)} | ({str(ev_d.year - 1)} if ev_d.month == 1 else set())
        sets = [[rx(w) for w in s] for s in finds]
        nots = [rx(w) for w in c.get("not") or []]          # words that rule a market out for this event
        links = {}
        for site, evs in pools.items():
            hits = []
            for e in evs:
                t = (e.get("title", "") + " " + e.get("alt", "")).lower()
                if skip.search(t) or clock.search(t) or any(r.search(t) for r in nots):
                    continue
                si = next((i for i, s in enumerate(sets) if all(r.search(t) for r in s)), None)
                if si is None:
                    continue
                end = e.get("end") or 0
                if not end or end < when - 86400 or end > stop:
                    continue                                # Nov 12: must settle with the event, not weeks later
                pm, py, _ = periods(e.get("title", ""))
                if (pm and not (pm & ev_m)) or (py and not (py & ev_y)):
                    continue                                # Nov 12: names a different month or year
                priced = {k: v for k, v in (e.get("outcomes") or {}).items() if v is not None}
                if not priced:
                    continue
                hits.append((si, abs(end - when) // 86400, -(e.get("volume") or 0), e, priced))
            hits.sort(key=lambda h: h[:3])                 # earlier word-set first, then closest date, then volume
            hits = [h[1:] for h in hits]
            if hits:
                _, _, e, priced = hits[0]
                oc = min(priced, key=lambda k: (abs(priced[k] - 50), -priced[k]))   # the outcome most in play
                links[site] = {"title": e["title"], "outcome": oc, "price": priced[oc], "url": e["url"],
                               "end": datetime.fromtimestamp(e["end"], timezone.utc).strftime(f),
                               "volume": round(e.get("volume") or 0)}
            print("  CAL %-10s | %-34s | %s" % (site, c["name"][:34],
                  "; ".join("%s [%s %s, ends %s]" % (h[2]["title"][:50], min(h[3], key=lambda k: abs(h[3][k] - 50))[:22],
                            h[3][min(h[3], key=lambda k: abs(h[3][k] - 50))], datetime.fromtimestamp(h[2]["end"], timezone.utc).strftime("%b %d"))
                            for h in hits[:3]) or "-"))
        if links:
            out[c["date"] + "|" + c["name"]] = links
    json.dump({"updated": n.strftime(f), "links": out}, open("cal_links.json", "w"), indent=1)
    print("Calendar links: %d events linked" % len(out))


def year_dates(alpha, sites, out="year_odds.json"):
    """Jan 2, 2027 (owner): live odds for the 2027 big dates page. Reads year_dates.json, finds each event's own market on every site and writes
    year_odds.json, which make_gaps.py puts into calendar.json. Kept inside this run: nothing new for the workflow to save."""
    norm = lambda o: re.sub(r"(?<=\d)billion", "b", re.sub(r"[^a-z0-9.]+", "", unicodedata.normalize("NFKD", str(o)).encode("ascii", "ignore").decode().lower())).replace(".", "")     # "$147.5 billion" = "$147.5B"
    fed = lambda o: "Hold" if re.search(r"(?i)no change|maintain|hold|unchanged", o) else "Hike" if re.search(r"(?i)hike|increase", o) else "Cut" if re.search(r"(?i)cut|decrease", o) else None
    res = {}
    for ev in json.load(open("year_dates.json", encoding="utf-8"))["events"]:
        m = ev.get("m")
        if not m:
            continue
        when = datetime.strptime(ev["date"], f).replace(tzinfo=timezone.utc).timestamp()
        got = {}
        for site, L in (("polymarket", sites.get("polymarket") or []), ("kalshi", sites.get("kalshi") or []), ("alpha", alpha or [])):
            if m.get("only") and site not in m["only"]:
                continue
            best = None
            for e in L:
                t, end = (e.get("title") or "").lower(), e.get("end") or 0
                if not any(all(w in t for w in s) for s in m["title"]) or any(w in t for w in m.get("not") or []) or not when - 2 * 86400 <= end <= when + m.get("end", 30) * 86400:
                    continue
                ps = {o: p for o, p in (e.get("outcomes") or {}).items() if p is not None and ((e.get("spr") or {}).get(o) or 0) <= 10}
                if ps and (best is None or (e.get("volume") or 0) > (best[0].get("volume") or 0)):
                    best = (e, ps)
            if best:
                got[site] = best
        if not got:
            continue
        lead = got.get("polymarket") or got.get("kalshi") or got.get("alpha")
        if m.get("fed"):                                    # the favored move: 25 bps and bigger ones added up
            tot = {s: {} for s in got}
            for s, (e, ps) in got.items():
                for o, p in ps.items():
                    if fed(o):
                        tot[s][fed(o)] = tot[s].get(fed(o), 0) + p
            names = sorted(next(iter(tot.values())), key=lambda k: -next(iter(tot.values()))[k])[:1]
            rows = [{"o": k, "p": {s: round(min(v[k], 99.9), 1) for s, v in tot.items() if k in v}} for k in names]
        else:
            if m.get("pick"):
                names = [m["pick"]]
            elif m.get("mid"):                              # a ladder ("Above $150B"): the rung closest to 50
                names = [min(lead[1], key=lambda o: abs(lead[1][o] - 50))]
            else:
                names = [o for o in sorted(lead[1], key=lambda o: -lead[1][o]) if norm(o) != "other"][:m.get("top", 1)]
            rows = []
            for o in names:
                p = {}
                for s, (e, ps) in got.items():
                    hit = next((k for k in ps if norm(k) == norm(o)), None)
                    if hit is None and m.get("pick") and len(ps) == 1 and norm(next(iter(ps))) == "yes" and m.get("yes") and m["yes"] in (e.get("title") or "").lower():
                        hit = next(iter(ps))                # a plain yes/no market for that one date
                    if hit is not None:
                        p[s] = round(ps[hit], 1)
                if p:
                    rows.append({"o": m.get("say") or o, "p": p})
        if rows:
            res[ev["k"]] = {"label": m.get("label"), "rows": rows, "url": {s: e["url"] for s, (e, ps) in got.items() if any(s in r["p"] for r in rows)}, "at": n.strftime(f)}
    json.dump(res, open(out, "w"), ensure_ascii=False)
    print("2027 dates: %d events priced: %s" % (len(res), ", ".join("%s %s" % (k, "/".join("%s %s" % (r["o"], list(r["p"].values())) for r in v["rows"])) for k, v in res.items())))


EXP_LO, EXP_HI, EXP_SPREAD, EXP_DAYS, EXP_PER_EVENT = 80, 98.5, 4, 180, 2   # Nov 15: 30 -> 180 days, 85 -> 80 cents (owner: Expiry Hub)
EXP_MIN_VOL = {"polymarket": 20000, "kalshi": 5000, "alpha": 50}
EXP_SKIP = ("weather", "climate")      # daily temperature and rain brackets: hundreds of rows, little interest


def site_fee(e, label):
    """Nov 15: the fee the site itself publishes for this outcome as (rate, exponent), or None if it doesn't say."""
    return (e.get("fr") or {}).get(label) or e.get("fr_all")


def exp_fee_rate(site, e):
    """Taker fee rate r (fee per $1 contract = r * p * (1 - p)); same numbers as make_gaps.fee_rate."""
    if site == "kalshi":
        return 0.07
    if site == "alpha":
        return (e.get("fee") / 1e6) if e.get("fee") else 0.07
    cats = " ".join(e.get("categories") or []).lower()
    if "geopolitic" in cats:
        return 0.0
    if "crypto" in cats:
        return 0.07
    return 0.04 if any(k in cats for k in ("politic", "election", "tech", "finance", "business")) else 0.05


def exp_sane(rows, now):
    """Nov 15: last check before anything reaches The Danger Zone. Recompute every number from scratch and drop
    any row that doesn't add up: closed already, price outside 80-98.5, a fee that can't be right, or a return /
    per-year figure that doesn't match the price and fee. Logs what it dropped (the watchdog reads the count)."""
    good, bad = [], {}
    for x in rows:
        p = x["ask"] / 100
        why = None
        if not (EXP_LO <= x["ask"] <= EXP_HI):
            why = "price out of range"
        elif not (0 <= x["fee"] <= 100 * 0.10 * p * (1 - p) + 0.01):   # no site charges over 10% of p(1-p)
            why = "fee out of range"
        elif not (0.25 * 86400 <= datetime.strptime(x["close"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() - now
                  <= (EXP_DAYS + 1) * 86400):
            why = "closes outside the window"
        elif abs((100 - x["ask"] - x["fee"]) / (x["ask"] + x["fee"]) * 100 - x["ret"]) > 0.02:
            why = "return doesn't add up"
        elif x["days"] >= 3 and abs(x["ret"] * 365 / x["days"] - x["apr"]) > max(2, 0.01 * x["apr"]):
            why = "per-year doesn't add up"
        elif x["side"] not in ("Yes", "No") or not x.get("url"):
            why = "missing side or link"
        if why:
            bad[why] = bad.get(why, 0) + 1
        else:
            good.append(x)
    if bad:
        print("Expiry returns: sanity check dropped %s" % bad)
    return good, bad


def expiry_returns(alpha, sites):
    """Nov 14: Expiry Returns (expiry.json). Contracts you can buy today at 80-98.5 cents (85 until Nov 15) that settle within 180 days (30 until Nov 15):
    what you make after the fee IF it resolves that way (it pays $1), and the same figure per year (simple, not
    compounded). Uses the real ASK for Yes and 100 minus the real BID for No, never the midpoint; bid and ask must
    be within 4 cents. Alpha Arcade has no bid/ask in our feed, so its rows use the last price, are marked "est",
    and need a trade in the last 5 days (owner, Nov 14: 5 days until Alpha Arcade has more volume; the Gap Scanner
    keeps its own 48 h rule). No sports."""
    now = n.timestamp()
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        tr = json.load(open("alpha_trades.json"))
        live = {u for u, x in tr.items() if now - x.get("last", 0) <= 5 * 86400}
    except Exception:
        live = None
    rows = []

    def add(site, e, label, side, ask, end, est):
        """fee per contract = rate * (p(1-p))^exponent; the site's own published rate when it gives one."""
        days = (end - now) / 86400
        if not (EXP_LO <= ask <= EXP_HI) or not (0.25 <= days <= EXP_DAYS):
            return None
        own = site_fee(e, label) if site != "alpha" else None
        r, ex = own or (exp_fee_rate(site, e), 1)
        fee = 100 * r * ((ask / 100) * (1 - ask / 100)) ** ex
        cost = ask + fee
        ret = (100 - cost) / cost * 100
        if ret < 0.3:
            return None
        return {"site": site, "title": e["title"], "outcome": label, "side": side, "ask": round(ask, 1),
                "fee": round(fee, 2), "ret": round(ret, 2), "apr": round(ret * 365 / days), "close": iso(end),
                "days": round(days, 2), "volume": round(e.get("volume") or 0), "url": e["url"], "est": est,
                "cat": next((c for c in e.get("categories") or [] if c), ""),
                "fs": "site" if own or site == "alpha" else "est", "fr": round(r, 4),
                "id": (e.get("book") or {}).get(label) if site != "alpha" else (e.get("apps") or {}).get(label),
                "q": (e.get("qs") or {}).get(label) or "",
                "st": _settle_row(e.get("rules") or "")}   # Alpha: needs the full rules from the Courier (300-char cut removed Nov 15)   # Nov 15 (owner): the site's full question for this contract, shown in plain words   # Nov 15: Kalshi ticker / Polymarket Yes token, for the track record   # where the fee came from (watchdog counts the estimates)

    for site in ("polymarket", "kalshi"):
        for e in sites.get(site) or []:
            if (e.get("volume") or 0) < EXP_MIN_VOL[site] or sporty(e) \
                    or any(k in " ".join(e.get("categories") or []).lower() for k in EXP_SKIP):
                continue
            got = []
            for label, (bid, ask) in (e.get("ba") or {}).items():
                if ask - bid > EXP_SPREAD or bid <= 0:
                    continue
                end = (e.get("ends") or {}).get(label) or e["end"]
                for side, px in (("Yes", ask), ("No", 100 - bid)):
                    row = add(site, e, label, side, px, end, False)
                    if row:
                        got.append(row)
            rows += sorted(got, key=lambda x: -x["ret"])[:EXP_PER_EVENT]
    for a in alpha:
        if a["volume"] < EXP_MIN_VOL["alpha"] or sporty(a) or (live is not None and a["url"] not in live):
            continue
        got = []
        for label, p in a["outcomes"].items():
            if p is None:
                continue
            end = (label_date(label, a["end"]) if len(a["outcomes"]) > 1 else None) or a["end"]
            for side, px in (("Yes", p), ("No", 100 - p)):
                row = add("alpha", a, label, side, px, end, True)
                if row:
                    got.append(row)
        rows += sorted(got, key=lambda x: -x["ret"])[:EXP_PER_EVENT]
    rows, bad = exp_sane(rows, now)
    total, keep = len(rows), []
    for lo, hi in ((0, 3), (3, 7), (7, 31), (31, 91), (91, EXP_DAYS + 1)):   # the busiest 150 in each window, so every filter on the page has rows
        keep += sorted([x for x in rows if lo <= x["days"] < hi], key=lambda x: (x["site"] != "alpha", -x["volume"]))[:150]
    rows = sorted(keep, key=lambda x: x["days"])
    fees = {}
    for x in rows:                                     # which fee rates were used: the watchdog alerts owner when a new one shows up
        k = x["site"] + (" est" if x["fs"] == "est" else "")
        fees.setdefault(k, {})
        fees[k][str(x["fr"])] = fees[k].get(str(x["fr"]), 0) + 1
    json.dump({"updated": iso(now), "total": total, "dropped": bad, "fees": fees, "rows": rows},
              open("expiry.json", "w"), separators=(",", ":"))
    from collections import Counter
    print("Expiry returns: %d contracts at %s-%s cents settling within %d days %s"
          % (len(rows), EXP_LO, EXP_HI, EXP_DAYS, dict(Counter(x["site"] for x in rows))))


def main():
    alpha = load_alpha()
    sites = {}
    for name, fn in (("polymarket", load_poly), ("kalshi", load_kalshi)):
        try:
            sites[name] = fn()
        except Exception as err:
            print("Matcher:", name, "failed:", err)
            sites[name] = []
    try:
        if sites["polymarket"]:
            alpha_first(alpha, sites["polymarket"])
    except Exception as err:
        print("Alpha-first lookup failed:", err)
    print("Matcher: %d Alpha Arcade markets | %d Polymarket events | %d Kalshi events"
          % (len(alpha), len(sites["polymarket"]), len(sites["kalshi"])))
    try:                                           # Nov 28 (owner): Intel Hub GPU PRICES tab (market-implied, not Ornn data)
        import gpu
        gsites = sites
        kg = [e for e in sites.get("kalshi") or [] if gpu.gpu_of(e.get("title") or "") and gpu._AVG.search(e.get("title") or "")]
        if len(kg) < 3:                            # Dec 10: Kalshi's monthly GPU events vanished from the open list on Dec 7;
            seen, add, notes = {(e.get("url"), e.get("title")) for e in sites.get("kalshi") or []}, [], []
            for sr in ("KXH100MS", "KXH200MS", "KXB200MS", "KXA100MS", "KXRTX5090MS"):   # ask for each series by name
                try:
                    got = load_kalshi("&series_ticker=" + sr, fees={})
                except Exception as err:
                    got = []
                    notes.append("%s error %s" % (sr, str(err)[:40]))
                    continue
                new = [e for e in got if (e.get("url"), e.get("title")) not in seen]
                add += new
                notes.append("%s %d open%s" % (sr, len(got), (": " + " | ".join(e["title"][:40] for e in got[:2])) if got else ""))
            print("GPU Kalshi lookup (%d monthly GPU events in the main list): %s" % (len(kg), "; ".join(notes)))
            if add:
                gsites = dict(sites, kalshi=(sites.get("kalshi") or []) + add)
        gpu.build(alpha, gsites)
    except Exception as err:
        print("GPU prices failed:", err)
    try:
        try:
            alpha_trades(alpha)
        except Exception as err:
            print("Alpha trade tracker failed:", err)
        movers(alpha, sites)
    except Exception as err:
        print("Movers failed:", err)
    try:
        import war_odds                                # Dec 25 (owner): strike odds for the heat map
        if sites.get("polymarket"):
            war_odds.build(sites, n.timestamp())
    except Exception as err:
        print("War odds failed:", err)
    try:                                               # Jan 1, 2027 (owner): prices for the early-signal log (early.py, read by warroom.py in this same update)
        import early
        early.snapshot(alpha, sites, n.timestamp())
    except Exception as err:
        print("Early signals snapshot failed:", err)
    try:                                               # Jan 2, 2027 (owner): odds for the 2027 big dates page
        year_dates(alpha, sites)
    except Exception as err:
        print("2027 dates failed:", err)
    try:
        calendar_links(alpha, sites)
    except Exception as err:
        print("Calendar links failed:", err)
    try:
        expiry_returns(alpha, sites)
    except Exception as err:
        print("Expiry returns failed:", err)
    idxs = {k: build_index(v) for k, v in sites.items()}
    try:
        fix = json.load(open("match_fixes.json"))      # {"block": [["alpha id", "other url"], ...]}
    except Exception:
        fix = {}
    blocked = {tuple(x) for x in fix.get("block", [])}

    out, near, twins = [], [], []
    for a in alpha:
        row = {"title": a["title"], "close": datetime.fromtimestamp(a["end"], timezone.utc).strftime(f),
               "sites": {"alpha": {"url": a["url"], "outcomes": a["outcomes"], "volume": round(a["volume"]),
                                   "volume24h": round(a["volume24h"]), "fee": a["fee"],
                                   "apps": a.get("apps") or {}}},     # Nov 21: app id per outcome (Gap Scanner reads the real book)
               "flags": [], "score": 100, "categories": a["categories"]}
        lead = lead_of(a["outcomes"])
        row["outcome"] = lead
        row["prices"] = {"alpha": a["outcomes"][lead]}
        oms = {}                                       # Nov 28: site -> (outcome map, event), for the shared-level fallback
        for name, evs in sites.items():
            s, fl, om, e = best_match(a, evs, idxs[name], loose=True)
            if name == "polymarket" and e and s >= 70 and any("end dates differ" in x for x in fl) \
                    and twin_question(a, e) and rules_twin(a["rules"], e["rules"]) >= 0.9:
                mo = om.get(lead)                      # Nov 14: same question AND the same rules text = the same contract;
                e_end = (label_date(mo) if mo else None) or (e.get("ends") or {}).get(mo) or e["end"]
                if e_end:                              # only the listed end date differs, so line this row up on Polymarket's date
                    a = dict(a, end=e_end)
                    s, fl, om = score(a, e, alt_ok=True)
                    twins.append("%s (twin %.2f -> %d)" % (a["title"][:40], rules_twin(a["rules"], e["rules"]), s))
            if name == "kalshi" and (not e or s < 70) and a["volume"] >= 1000 and not sporty(a):
                if not e:                              # nothing scored: show the Kalshi title sharing the most words
                    aw = set(key_words(a["title"]))
                    c = candidates(a, evs, idxs[name])
                    e = max(c, key=lambda x: len(aw & set(key_words(x["title"]))), default=None)
                    s, om = 0, {}
                near.append((a["title"], s, e["title"] if e else "-", (om or {}).get(lead_of(a["outcomes"]))))
                e = None if s < 70 else e
            if e and 50 <= s < 90 and not sporty(a):
                review("alpha-" + name + (" similar" if s >= 70 else " near miss"), a["title"], a["url"], a["rules"], e, s, fl, om,
                       {"alpha": a["outcomes"].get(lead), name: e["outcomes"].get(om.get(lead))})
            if not e or s < 70 or (a["id"], e["url"]) in blocked:
                continue
            row["sites"][name] = {"url": e["url"], "title": e["title"], "score": s, "flags": fl,
                                  "label": "SAME" if s >= 90 else "SIMILAR", "fine": fine_print(a["rules"], e["rules"]),
                                  "volume": round(e["volume"]), "volume24h": round(e["volume24h"])}
            row["sites"][name]["matched_outcome"] = om.get(lead)
            oms[name] = (om, e)
            row["sites"][name]["fr"] = site_fee(e, om.get(lead))
            # this site's price for every Alpha outcome it lines up with
            row["sites"][name]["outcomes"] = {l: e["outcomes"][k] for l, k in om.items() if k is not None}
            row["sites"][name]["book"] = {l: (e.get("book") or {}).get(k) for l, k in om.items() if k is not None}
            row["sites"][name]["spread"] = {l: (e.get("spr") or {}).get(k) for l, k in om.items() if k is not None}
            row["prices"][name] = e["outcomes"][om[lead]] if om.get(lead) is not None else None
            row["score"] = min(row["score"], s)
            row["flags"] += [x for x in fl if x not in row["flags"]]
        if oms and all(row["prices"].get(nm) is None for nm in oms):
            shared = [l for l in a["outcomes"] if any(om.get(l) is not None for om, _ in oms.values())]
            if shared:                                 # Nov 28: lead level not listed anywhere else: compare on the
                alt = max(shared, key=lambda l: (sum(om.get(l) is not None for om, _ in oms.values()),
                                                 a["outcomes"][l] or 0))     # level most sites share
                row["outcome"], row["prices"] = alt, {"alpha": a["outcomes"][alt]}
                for nm, (om, e) in oms.items():
                    mo = om.get(alt)
                    row["sites"][nm]["matched_outcome"] = mo
                    row["sites"][nm]["fr"] = site_fee(e, mo)
                    row["prices"][nm] = e["outcomes"][mo] if mo is not None else None
        if len(row["sites"]) < 2:
            continue
        row["label"] = "SAME" if row["score"] >= 90 else "SIMILAR"
        ps = [v for v in row["prices"].values() if v is not None]
        row["gap"] = round(max(ps) - min(ps), 1) if len(ps) > 1 and row["label"] == "SAME" else None
        out.append(row)

    print("Matcher: %d Alpha markets share Polymarket's rules word for word (end date taken from Polymarket): %s"
          % (len(twins), " | ".join(twins)))
    print("Matcher: %d busy non-sports Alpha markets with no Kalshi match (best try shown):" % len(near))
    for t, sc, kt, mo in near[:20]:
        print("  NEAR %3d | %s | K: %s -> %s" % (sc, t[:44], kt[:48], mo))
    try:                                           # Nov 14: for the busiest Alpha markets with no Kalshi match,
        kw = {}                                        # list what Kalshi DOES have on the rarest word in the title
        for ev in sites["kalshi"]:
            for w in set(key_words(ev["title"] + " " + (ev.get("alt") or ""))):
                kw.setdefault(w, []).append(ev["title"])
        miss = sorted([r for r in out if "kalshi" not in r["sites"]], key=lambda r: -r["sites"]["alpha"]["volume"])
        solo = sorted([a for a in alpha if a["url"] not in {r["sites"]["alpha"]["url"] for r in out} and not sporty(a)],
                      key=lambda a: -a["volume"])
        for t in [r["title"] for r in miss[:30]] + [a["title"] for a in solo[:15]]:
            ws = sorted([w for w in set(key_words(t)) if w in kw and w not in SCOPE], key=lambda w: len(kw[w]))
            if not ws:
                print("  KALSHI-HAS nothing | %s" % t[:50])
                continue
            w = ws[0]
            a0 = next(x for x in alpha if x["title"] == t)
            aw = set(key_words(t))
            top = sorted([ev for ev in sites["kalshi"] if w in key_words(ev["title"] + " " + (ev.get("alt") or ""))],
                         key=lambda ev: -len(aw & set(key_words(ev["title"]))))[:4]
            print("  KALSHI-HAS '%s' x%d | %s | %s" % (w, len(kw[w]), t[:44],
                                                    " || ".join("%s [%s]" % (ev["title"][:52], why(a0, ev)) for ev in top)))
    except Exception as err:
        print("Kalshi subject check failed:", err)
    used = {r["sites"]["polymarket"]["url"] for r in out if "polymarket" in r["sites"]
            and r["sites"]["polymarket"]["label"] == "SAME"}   # Nov 14: a SIMILAR Alpha row must not hide a SAME Polymarket-Kalshi pair
    pk = poly_kalshi(sites["polymarket"], sites["kalshi"], used)
    print("Matcher: %d Polymarket-Kalshi pairs (%d SAME)" % (len(pk), sum(r["label"] == "SAME" for r in pk)))
    for r in sorted(pk, key=lambda r: -r["score"])[:25]:
        x = r["sites"]["kalshi"]
        print("  PK %-7s %3d | %s | %s | P %s K %s | K: %s -> %s" % (
            r["label"], r["score"], r["title"][:44], r["outcome"][:18], r["prices"]["polymarket"],
            r["prices"]["kalshi"], x["title"][:44], x["matched_outcome"]))
    out += pk

    out.sort(key=lambda r: (r["label"] != "SAME", -(r["gap"] or 0)))
    try:                                           # Dec 12 (owner): the scheduled scan keeps its own review list
        seen_r, rv = set(), []
        for r in sorted(REVIEW, key=lambda r: -r["score"]):
            key = (r["url"], r["other_url"])
            if key not in seen_r:
                seen_r.add(key)
                rv.append(r)
        json.dump({"updated": n.strftime(f), "note": "Pairs to read before they count: SIMILAR (score 70-89) and near misses "
                   "(50-69). Rules texts trimmed to 600 characters.", "pairs": rv[:150]},
                  open("match_review.json", "w"), indent=1, ensure_ascii=False)
        print("Match review: %d pairs to read -> match_review.json" % len(rv))
    except Exception as err:
        print("Match review failed:", err)
    differ = []
    try:                                           # Dec 22 (owner): pairs our rules check found DIFFERENT leave every feature at once
        import rules_check
        out, differ = rules_check.clean(out)
        for r in differ:
            print("  Rules differ, not compared: %s (%s)" % (r["title"][:60], " vs ".join(r["rules_sites"])))
    except Exception as err:
        print("Rules check filter failed:", err)
    json.dump({"updated": n.strftime(f), "note": NOTE, "matches": out, "rules_differ": differ,
               "counts": {"alpha": len(alpha), "polymarket": len(sites["polymarket"]), "kalshi": len(sites["kalshi"]),
                          "matched": len(out), "poly_kalshi": len(pk)}},
              open("matches.json", "w"), indent=1)        # counts: read by watchdog.py (Nov 12)
    try:                                           # Dec 23 (owner): full official rules for the pairs we compare, for the rules check
        import rules_text
        rules_text.build(out, alpha, sites)
    except Exception as err:
        print("Rules text failed:", err)
    try:                                           # Dec 23 (owner): Intel Hub MOVIES (market prices only)
        import movies
        movies.build(alpha, sites, get=get)
    except Exception as err:
        print("Movies failed:", err)
    same = sum(r["label"] == "SAME" for r in out)
    print("Matcher: %d matched (%d SAME, %d SIMILAR)" % (len(out), same, len(out) - same))
    try:
        import collections
        c = collections.Counter(x.get("fine", {}).get("src") for r in out + pk for nm, x in r["sites"].items() if nm != "alpha")
        print("FINE sources:", dict(c))
        for r in (out + pk)[:400]:
            for nm, x in r["sites"].items():
                fp = x.get("fine")
                if fp and fp["src"] in ("differ", "similar") and x.get("label") == "SAME":
                    print("  FINE %-7s %-10s | %s | %s" % (fp["src"], nm, r["title"][:50], ", ".join(fp["srcs"][:5])))
        drops = [{"title": r["title"][:80], "site": nm, "srcs": x["fine"]["srcs"][:5]}
                 for r in out + pk for nm, x in r["sites"].items()
                 if (x.get("fine") or {}).get("src") == "differ"][:60]
        json.dump({"updated": n.strftime(f), "counts": dict(c), "differ": drops,
                   "unknown_wording": FINE_WATCH["unknown"].most_common(60)},
                  open("fine_watch.json", "w"), indent=1)
        print("FINE watch: %d unrecognised source phrases, %d 'differ' pairs -> fine_watch.json"
              % (len(FINE_WATCH["unknown"]), len(drops)))
    except Exception as err:
        print("FINE log failed:", err)
    for r in out[:30]:
        p = r["prices"]
        print("  %-7s %3d | %s | %s | A %s P %s K %s | gap %s | A vol $%s %s" % (
            r["label"], r["score"], r["title"][:48], r["outcome"][:22], p.get("alpha"),
            p.get("polymarket", "-"), p.get("kalshi", "-"), r["gap"], r["sites"].get("alpha", {}).get("volume", "-"),
            "; ".join(r["flags"])))
        for site in ("polymarket", "kalshi"):          # what it matched, so we can check it
            x = r["sites"].get(site)
            if x:
                print("        %s %d: %s -> %s" % (site[0].upper(), x["score"], x["title"][:60], x["matched_outcome"]))


if __name__ == "__main__":
    main()
