"""War Room (Nov 24, 2026, owner): connect the dots between independent signals per hotspot and score them 0-100.

Signals per hotspot (each scored against its own normal, learned in warroom_hist.json):
  flights  - military aircraft near the region (adsb.lol, open data); notable types count extra
  news     - GDELT 2.0: conflict stories about the region in the last 24 h vs its 4-week daily average
  trends   - Google Trends daily searches in the region's countries that are about conflict (multi-language)
  radar    - our Conflict Radar headlines (desk.json) about the region
  markets  - the biggest 24 h price move on the region's prediction markets (movers.json + Alpha history)
  ships    - IMF PortWatch transit calls through the region's chokepoints vs their 30-day normal (a drop = stress)
  jam      - Jan 1, 2027: GPS jamming, the share of planes reporting a poor position; learning for its first 14 days (airspace counts: off since then)
Heat = 25% "how much is going on" (level, compared across hotspots) + 75% "how unusual is it" (vs its own normal).
Nov 27 (owner): escalation must be earned. ELEVATED needs 2+ signals clearly above normal, HOT needs 3+; a level has to
show on 2 updates in a row before the label goes up, and comes down one step at a time. Peace/talks news does not count.
Also writes the Chokepoint Watch (PortWatch, incl. the 7-day average the Alpha Hormuz market settles on) and
the USDC-on-Algorand tracker (issued supply as defined in the Alpha market's own rules).
Writes warroom.json (page) + warroom_hist.json (baselines). Runs inside "Update markets"; does the slow feeds
(GDELT, PortWatch, USDC) at most once an hour. Never fails the job: every feed is optional."""
import json, math, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

NOW = time.time()
UA = {"User-Agent": "AlphaIntelDesk/1.0 (+https://alphainteldesk.com)", "Accept": "application/json"}
OUT, HIST = "warroom.json", "warroom_hist.json"


def get(url, timeout=30, raw=False, tries=2, wait=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                b = r.read()
                return b if raw else json.loads(b.decode("utf-8", "replace"))
        except Exception as e:
            err = e
            time.sleep(wait)
    print("  WR feed failed:", url[:90], str(err)[:80])
    return None


def load(p, d):
    try:
        return json.load(open(p))
    except Exception:
        return d


prev = load(OUT, {})
hist = load(HIST, {"v": 1, "obs": {}})
# Dec 27: working notes the page never reads (GDELT counts, fire readings...) live in the history file, so warroom.json stays small for visitors
prev = dict(hist.get("state") or {}, **prev)
SLOW = NOW - (prev.get("slow_at") or 0) > 55 * 60 or "--all" in sys.argv

# ---------------------------------------------------------------- hotspots
# boxes = (lat_min, lat_max, lon_min, lon_max) watched for military aircraft
# geos = Google Trends countries; terms = words that tie a story / search / market to the hotspot
# Dec 27 (owner): the list lives in war_areas.py: the nine core areas plus every other trouble spot we watch. All go through the same
# signals and rules; an area is shown on the site only while Alpha Arcade, Polymarket or Kalshi has an open market about it.
import war_areas
HOTSPOTS = [dict(h) for h in war_areas.CORE + war_areas.NEW]
CORE_IDS = {h["id"] for h in war_areas.CORE}
NEW_IDS = {h["id"] for h in HOTSPOTS} - CORE_IDS
GDELT_CONFLICT = ("(military OR strike OR missile OR attack OR troops OR drone OR warship OR invasion OR airstrike "
                  "OR cyberattack OR \"cyber attack\" OR hackers OR ransomware)"   # Nov 25 (owner): cyber incidents count too
                  " -\"peace talks\" -\"peace deal\" -\"peace plan\" -\"peace agreement\" -negotiations")   # Nov 27: talks are not escalation
# conflict words in the languages of the watched countries (Trends titles come in local scripts)
CONFLICT_WORDS = [
    "war", "attack", "missile", "strike", "airstrike", "drone", "bomb", "explosion", "army", "military", "troops",
    "invasion", "sirens", "rocket", "nuclear", "navy", "warship", "mine", "killed", "shelling", "evacuation",
    "מלחמה", "טיל", "טילים", "אזעקה", "צבע אדום", "פיגוע", "תקיפה", "צה\"ל", "חיזבאללה", "חמאס",          # Hebrew
    "حرب", "صاروخ", "صواريخ", "غارة", "قصف", "هجوم", "انفجار", "مسيرة", "الحوثي", "جيش",                  # Arabic
    "جنگ", "موشک", "حمله", "انفجار", "پهپاد", "مین", "سپاه", "آژیر",                                      # Persian
    "война", "войны", "ракета", "ракеты", "обстрел", "атака", "дрон", "взрыв", "тревога", "мобилизация",   # Russian
    "війна", "ракета", "обстріл", "атака", "дрон", "вибух", "тривога", "загиблий", "мобілізація",          # Ukrainian
    "戰爭", "飛彈", "导弹", "解放軍", "解放军", "軍演", "军演", "共軍", "空襲",                               # Chinese
    "전쟁", "미사일", "북한", "도발", "공습",                                                                 # Korean
    "ミサイル", "戦争", "北朝鮮", "空襲",                                                                     # Japanese
    "जंग", "युद्ध", "मिसाइल", "हमला", "ड्रोन", "سرحد",                                                          # Hindi / Urdu
    "guerra", "ataque", "misil", "bombardeo", "militar", "ejército", "invasión",                           # Spanish
    "wojna", "atak", "rakieta", "dron",                                                                    # Polish
    # Nov 25 (owner): cyber incidents and hacks add to the heat like any other conflict signal
    "cyberattack", "cyberattacks", "cyber attack", "cyber attacks", "cyber-attack", "cyber-attacks", "cyberwar",
    "hacker", "hackers", "hacked", "hacking", "ransomware", "malware", "ddos", "breach", "breached", "cyber", "cyber espionage",
    "סייבר", "האקרים", "سيبراني", "قراصنة", "سایبری", "هکر", "هکرها", "кибератака", "кибератаки", "хакеры",
    "хакер", "кібератака", "хакери", "网络攻击", "網路攻擊", "黑客", "駭客", "해킹", "사이버공격", "サイバー攻撃",
    "ハッカー", "साइबर", "ciberataque", "hackeo", "cyberatak",
]
NOTABLE = {  # aircraft types that matter to analysts (weight 3), ICAO type codes
    "K35R": "tanker", "K35E": "tanker", "KC10": "tanker", "KC46": "tanker", "K46": "tanker", "A332": "tanker", "MRTT": "tanker",
    "R135": "spy plane", "E3TF": "AWACS", "E3CF": "AWACS", "E737": "AWACS", "E6": "command plane", "E4": "command plane",
    "P8": "sub hunter", "Q4": "drone", "RQ4": "drone", "MQ9": "drone", "Q9": "drone", "U2": "spy plane",
    "B52": "bomber", "B1": "bomber", "B2": "bomber", "C17": "airlifter", "C5M": "airlifter", "A400": "airlifter",
}


# Nov 24 (owner): the War Room must keep learning. warroom_config.json adds words, filters and hotspots without
# touching this code: {"hotspots": {"gulf": {"add_terms": "...", "exclude": "...", "oil": 1}}, "new_hotspots": [...],
#  "add_conflict_words": [...], "ignore": "words that never count anywhere", "weights": {"news": 1.5}, "floor": {...}}
CFG = load("warroom_config.json", {})
OIL_LINK = {"gulf": 1, "redsea": 1, "levant": 0.6, "ukraine": 0.5, "caribbean": 0.5}   # how much oil prices speak for a region
HOTSPOTS += CFG.get("new_hotspots") or []
for h in HOTSPOTS:
    x = (CFG.get("hotspots") or {}).get(h["id"]) or {}
    if x.get("add_terms"):
        h["terms"] += ", " + x["add_terms"]
    h["exclude"] = x.get("exclude") or h.get("exclude") or ""
    h["oil"] = x.get("oil", h.get("oil", OIL_LINK.get(h["id"], 0)))
    h.setdefault("choke", []); h.setdefault("geos", []); h.setdefault("boxes", [])
CONFLICT_WORDS += CFG.get("add_conflict_words") or []
# Dec 2 (owner): sports filter. A Thailand v Cambodia football story ("War Elephants", "attack", "strike") lit the
# Thailand & Cambodia dot. A trending search counts nowhere if the search or its linked articles read as sport.
# warroom_config.json "sports_words" adds more.
SPORTS_WORDS = ("football, soccer, fc, vs, striker, goalkeeper, midfielder, defender, kick-off, kickoff, fixture, fixtures, "
                "lineup, lineups, match report, semi-final, semifinal, quarter-final, quarterfinal, world cup, asean championship, "
                "aff championship, mitsubishi electric cup, sea games, war elephants, premier league, champions league, la liga, "
                "serie a, bundesliga, uefa, fifa, nba, nfl, nhl, mlb, cricket, rugby, tennis, ufc, boxing, olympics, "
                "penalty shootout, hat-trick, hat trick, scoreline")
SPORTS_WORDS += "".join(", " + w for w in (CFG.get("sports_words") or "").split(",") if w.strip())
# Nov 24 (owner): dots appear wherever signals converge, not only on the 8 watched hotspots. Places outside them
# (lat, lon, words); warroom_config.json "places" adds more. Iran, Israel, Ukraine etc. stay with their hotspots.
PLACES = [                                               # Dec 27: the rest became full areas (war_areas.py). These three sit inside the Gulf and Ukraine maps
    ("Iraq", 33, 43.5, "iraq, iraqi, baghdad, erbil, kurdistan"),
    ("Belarus", 53.5, 28, "belarus, belarusian, minsk, lukashenko"),
    ("Moldova", 47, 28.8, "moldova, moldovan, transnistria"),
] + [tuple(x) for x in CFG.get("places") or []]
# Dec 8 (owner, heat-map text audit): searches that contain a war word but aren't conflict. Found Dec 4-8: "звёздные войны"
# (Star Wars, Russia), "bono de guerra" (Venezuela's government cash payment), "太平洋戦争" (the Pacific War, trending for
# the Pearl Harbor anniversary), "مسيرة الاتحاد" (UAE National Day "Union March"; مسيرة also means drone), "بيرلا حرب"
# (a person: Harb = war), "lebanon debate". Films/TV/games, history and anniversaries, parades and national days,
# government payments. Never counts anywhere (searches, headlines, emerging dots, markets). Config "ignore" adds more.
NOISE_WORDS = ("star wars, звёздные войны, звездные войны, зоряні війни, guerra de las galaxias, war thunder, warzone, call of duty, "
               "battlefield 6, world of tanks, warhammer, game of thrones, war machine movie, movie, film, trailer, netflix, box office, "
               "película, pelicula, serie, telenovela, season, episode, album, song, concert, фильм, сериал, премьера, مسلسل, فيلم, "
               "סרט, סדרה, 映画, ドラマ, アニメ, 영화, 드라마, 電影, 电影, "
               "anniversary, aniversario, годовщина, річниця, ذكرى, 周年, pearl harbor, 真珠湾, 太平洋戦争, world war ii, world war 2, "
               "wwii, ww2, second world war, вторая мировая, друга світова, 1941, d-day, remembrance, veterans day, "
               "national day, union march, مسيرة الاتحاد, اليوم الوطني, عيد الاتحاد, parade, desfile, парад, "
               "bono de guerra, bono, perla harb, بيرلا حرب, debate")
IGNORE = NOISE_WORDS + "".join(", " + w for w in (CFG.get("ignore") or "").split(",") if w.strip())


def is_sport(text):
    return matches(text, SPORTS_WORDS)
WEIGHTS = dict({"flights": 1, "news": 1, "trends": 1, "radar": 1, "markets": 1, "ships": 1, "oil": 1, "airspace": 1}, **(CFG.get("weights") or {}))


def matches(text, terms):
    """terms = comma-separated words or phrases, matched as whole words."""
    low = " " + (text or "").lower() + " "
    return any(re.search(r"(?<![a-z])" + re.escape(w.strip()) + r"(?![a-z])", low) for w in terms.split(",") if w.strip())


def hit(text, h):
    """Text is about hotspot h: one of its terms, none of its exclude words, nothing on the global ignore list."""
    return matches(text, h["terms"]) and not matches(text, h["exclude"]) and not matches(text, IGNORE)


# Nov 27 (owner): peace / talks words. A headline or search with these and no hard violence word does not count as conflict.
PEACE_WORDS = ["ceasefire", "cease-fire", "truce", "peace", "talks", "negotiation", "negotiations", "negotiators", "summit", "deal",
               "agreement", "diplomacy", "diplomatic", "envoy", "sanctions", "перемирие", "переговоры", "мир", "перемир'я", "переговори",
               "هدنة", "مفاوضات", "اتفاق", "آتش‌بس", "مذاکره", "הפסקת אש", "משא ומתן", "停火", "和谈", "和談", "휴전", "停戦", "alto el fuego", "negociaciones"]
HARD_WORDS = ["killed", "dead", "strike", "strikes", "airstrike", "missile", "missiles", "attack", "attacks", "shelling", "explosion",
              "bombing", "drone", "drones", "invasion", "troops", "casualties", "убиты", "удар", "обстрел", "загиблі", "удар", "قتلى", "غارة", "قصف"]


def peace_only(text):
    """True when the text is about talks / ceasefires / deals and has no hard violence word."""
    low = " " + (text or "").lower() + " "
    has = lambda ws: any((re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", low) if w.isascii() else w in low) for w in ws)
    return has(PEACE_WORDS) and not has(HARD_WORDS)


CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")


def is_conflict(text):
    """Latin words: whole words. Chinese/Japanese/Korean: substring (no spaces). Other scripts (Hebrew, Arabic,
    Persian, Cyrillic, Devanagari): whole tokens, or a token starting with the word when the word is 4+ letters
    (so Persian "مین" (mine) no longer matches inside the name "امین")."""
    low = (text or "").lower()
    toks = re.findall(r"[^\s\-\u2013\u2014.,:;!?()\"'\u00ab\u00bb]+", low)
    for w in CONFLICT_WORDS:
        if w.isascii():
            if re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", low):
                return True
        elif CJK.search(w):
            if w in low:
                return True
        elif any(t == w or (len(w) >= 4 and t.startswith(w)) for t in toks):
            return True
    return False


def remember(key, value, keep_days=35):
    s = hist["obs"].setdefault(key, [])
    s.append([round(NOW), value])
    if (key[6:] if key.startswith("score:") else key.split(":")[0]) in NEW_IDS:
        # Dec 27: the added areas keep every reading for a day, then one per 3 hours for 3 weeks (same medians, a file 6x smaller)
        out_, last = [], 0
        for x in s:
            if NOW - x[0] < 86400 or (NOW - x[0] < 21 * 86400 and x[0] - last >= 3 * 3600 - 600):
                out_.append(x); last = x[0]
        hist["obs"][key] = out_
        return
    hist["obs"][key] = [x for x in s if NOW - x[0] < keep_days * 86400][-1500:]


def normal(key, min_points=12):
    """Median of the stored readings older than 2 h (the 'normal' level). None until there's enough history."""
    xs = sorted(v for t, v in hist["obs"].get(key, []) if NOW - t > 7200)
    if len(xs) < min_points:
        return None
    return xs[len(xs) // 2]


def normal_tod(key, min_points=12, window_h=1.5):
    """Dec 1 (owner): 'normal' for this time of day (readings within +-1.5 h of now's clock hour, any day).
    Gulf flights run ~11 at 2 AM ET and ~0 at 4 PM ET, so one all-day median made nights look alarming.
    Falls back to the all-day median until there are enough same-time readings."""
    hr = (NOW % 86400) / 3600
    xs = sorted(v for t, v in hist["obs"].get(key, []) if NOW - t > 7200
                and min(abs((t % 86400) / 3600 - hr), 24 - abs((t % 86400) / 3600 - hr)) <= window_h)
    return xs[len(xs) // 2] if len(xs) >= min_points else normal(key, min_points)


def recent_avg(key, cur, mins=70):
    """Dec 1 (owner): average of this run and the runs in the last ~70 min, so one plane passing can't swing the bar."""
    xs = [v for t, v in hist["obs"].get(key, []) if NOW - t <= mins * 60] + [cur]
    return sum(xs) / len(xs)


def unusual(cur, base, floor=1.0):
    """0..1: how far above normal. 1x -> 0, 3x -> 1 (log scale). floor keeps tiny baselines from exploding."""
    if base is None:
        return None
    r = (cur + floor) / (base + floor)
    return max(0.0, min(1.0, math.log2(r) / math.log2(3))) if r > 1 else 0.0


# Dec 27 (owner): "only can go on the map if at least one of the 3 have a market associated with it". Polymarket and Kalshi: war_odds.json
# (written by match_markets.py just before this). Alpha Arcade: its live list. If the list is missing, whatever was shown stays shown.
_am = (load("war_odds.json", {}) or {}).get("areas")
_al = [m for m in (load("alpha_live.json", {}) or {}).get("markets") or [] if not m.get("hidden")]
for h in HOTSPOTS:
    h["mk"] = bool((_am or {}).get(h["id"])) or any(war_areas.about(m.get("title"), h) for m in _al)
    if not _am:
        h["mk"] = h["mk"] or any(x.get("id") == h["id"] for x in prev.get("hotspots") or []) or h["id"] in CORE_IDS
print("WR areas with an open market: %d of %d. No market, off the map: %s" % (sum(h["mk"] for h in HOTSPOTS), len(HOTSPOTS), [h["id"] for h in HOTSPOTS if not h["mk"]]))

# ---------------------------------------------------------------- 1. military flights (every run, ~1 s)
ac, seen, per_feed = [], set(), {}
# Dec 1 (owner): airplanes.live added as a third free feed. Dec 2: removed, it answers 403 Forbidden to GitHub's
# servers on every run (never worked once) and cost ~6 s a run. adsb.lol covers the same open ADS-B data.
# Jan 2, 2027 (owner): adsb.fi dropped, its terms are for personal, non-commercial use. adsb.lol sees nearly the same planes and is open (ODbL).
for u in ("https://api.adsb.lol/v2/mil",):
    d = get(u, 25, tries=1)
    got = [a for a in (d or {}).get("ac") or [] if a.get("lat") is not None]
    per_feed[u.split("/")[2]] = len(got) if d else "fail"
    for a in got:
        if a.get("hex") in seen:
            continue
        seen.add(a.get("hex")); ac.append(a)
print("WR flights:", len(ac), "military aircraft with a position", per_feed)
flights = {}
for h in HOTSPOTS:
    near = [a for a in ac if any(b[0] <= a["lat"] <= b[1] and b[2] <= a["lon"] <= b[3] for b in h["boxes"])]
    note = [(NOTABLE[a.get("t")], a.get("t")) for a in near if a.get("t") in NOTABLE]
    w = len(near) + 2 * len(note)
    kinds = {}
    for k, _ in note:
        kinds[k] = kinds.get(k, 0) + 1
    flights[h["id"]] = {"n": len(near), "notable": kinds, "w": w}
    try:                                                 # Dec 27 (owner): their positions, rounded and without identities, for the regional maps
        import war_pts
        war_pts.planes(h["id"], [[round(a["lat"], 1), round(a["lon"], 1), NOTABLE.get(a.get("t")) or "military plane"] for a in near if a.get("alt_baro") != "ground"][:40])
    except Exception as err:
        print("  Plane positions failed:", err)

# ---------------------------------------------------------------- 1a. planes on station (Dec 19, 2026, owner)
# Tankers, spy planes, AWACS and big drones that STAY near an area (seen inside its boxes on 3+ updates spanning 40+ min
# within 2 h) are flying an orbit: refuelling tracks, surveillance racetracks, the set-up for a strike package. One pass
# is just transit. Kept per aircraft for 3 h (no identities published, only counts and types).
STATION = {"tanker", "spy plane", "AWACS", "drone", "command plane", "sub hunter"}
lo_ = hist.setdefault("loiter", {})
for a in ac:
    kind = NOTABLE.get(a.get("t"))
    if kind not in STATION:
        continue
    for h in HOTSPOTS:
        if any(b[0] <= a["lat"] <= b[1] and b[2] <= a["lon"] <= b[3] for b in h["boxes"]):
            lo_.setdefault(a.get("hex") or "?", []).append([round(NOW), h["id"], kind])
            break
hist["loiter"] = lo_ = {k: [p for p in v if NOW - p[0] < 3 * 3600] for k, v in lo_.items() if any(NOW - p[0] < 3 * 3600 for p in v)}
station = {h["id"]: {} for h in HOTSPOTS}
for k, v in lo_.items():
    by = {}
    for t, area, kind in v:
        if NOW - t <= 2 * 3600:
            by.setdefault(area, []).append((t, kind))
    for area, pts in by.items():
        ts_ = sorted({t for t, _ in pts})
        if area in station and len(ts_) >= 3 and ts_[-1] - ts_[0] >= 40 * 60 and NOW - ts_[-1] <= 45 * 60:
            kind = pts[-1][1]
            station[area][kind] = station[area].get(kind, 0) + 1
print("WR planes on station:", {k: v for k, v in station.items() if v})

# ---------------------------------------------------------------- 1a2. landings (Dec 31, 2026, owner)
# Tankers, airlifters, bombers and other notable types that come DOWN in an area: on the ground after being seen in the air
# within 3 h, or on final approach (below 2,500 ft, descending, under 250 kt). Tankers landing in Tel Aviv before strikes
# show up here before the news. Each plane counts once per 6 h; kept per aircraft for 3 h (no identities published,
# only counts, types and rounded positions). Scored below against each area's own normal; only adds heat.
LAND_KINDS = {"tanker", "airlifter", "bomber", "AWACS", "spy plane", "command plane", "sub hunter"}


def _down(a):
    alt, rate = a.get("alt_baro"), a.get("baro_rate", a.get("geom_rate"))
    if alt == "ground":
        return "ground"
    try:
        if float(alt) <= 2500 and rate is not None and float(rate) <= -300 and float(a.get("gs") or 999) < 250:
            return "final"
    except (TypeError, ValueError):
        pass
    return None


la_ = hist.setdefault("land", {"seen": {}, "ev": []})
for a in ac:
    kind, k = NOTABLE.get(a.get("t")), a.get("hex")
    if kind not in LAND_KINDS or not k:
        continue
    area = next((h["id"] for h in HOTSPOTS if any(b[0] <= a["lat"] <= b[1] and b[2] <= a["lon"] <= b[3] for b in h["boxes"])), None)
    if not area:
        continue
    st = _down(a)
    if st is None:
        la_["seen"][k] = round(NOW)                      # in the air over a watched area
        continue
    flew = k in la_["seen"] and NOW - la_["seen"][k] <= 3 * 3600
    if (st == "final" or flew) and not any(e[1] == k and NOW - e[0] < 6 * 3600 for e in la_["ev"]):
        la_["ev"].append([round(NOW), k, area, kind, round(a["lat"], 1), round(a["lon"], 1)])
la_["seen"] = {k: t for k, t in la_["seen"].items() if NOW - t <= 3 * 3600}
la_["ev"] = [e for e in la_["ev"] if NOW - e[0] <= 24 * 3600]
landed = {h["id"]: [e for e in la_["ev"] if e[2] == h["id"] and NOW - e[0] <= 6 * 3600] for h in HOTSPOTS}
try:                                                     # landed planes as dots on the regional maps too
    import war_pts
    for i_, evs_ in landed.items():
        if evs_:
            war_pts.planes(i_, [x for x in war_pts._planes.get(i_) or [] if "landed" not in x[2]][:40] + [[e[4], e[5], e[3] + ", landed in the last 6 h"] for e in evs_])
except Exception as err:
    print("  Landing positions failed:", err)
print("WR landings (6 h):", {k: len(v) for k, v in landed.items() if v})

# ---------------------------------------------------------------- 1b. airspace (Dec 12, 2026, owner)
# ALL planes (airliners too) broadcasting inside a country's outline, vs what's normal there at this time of day.
# Airliners leave a sky before strikes (Iran closed its airspace in June 2025; Polymarket runs "Iran full airspace
# closure by...?"). An emptying sky = stress, like ships staying away from a chokepoint. adsb.lol point queries
# (250 nm max per circle). Feed-health check: planes around Frankfurt, far from any hotspot. If those drop too, the feed
# is broken, not the sky, and nothing is recorded (a check next door would vanish in a regional closure). Learning mode: shown, not scored, for its first 14 days.
SKY = {
    "gulf": {"name": "Iran", "circles": [(36.5, 47.5, 250), (36.5, 55.5, 250), (31.5, 49.5, 250), (31, 57.5, 250), (27, 55, 250), (32.5, 60, 250), (27, 61.5, 150)],
             "poly": [(39.7, 44.8), (39.4, 47.9), (38.4, 48.9), (37.4, 49.1), (36.8, 51.5), (36.9, 54.0), (37.5, 55.4), (38.1, 57.3), (37.3, 59.4),
                      (36.6, 61.2), (34.4, 60.5), (31.4, 61.8), (29.9, 60.9), (27.2, 63.3), (25.3, 61.6), (25.6, 57.3), (27.1, 56.2),
                      (26.5, 54.5), (27.8, 51.5), (29.5, 50.3), (30.0, 48.6), (31.0, 47.7), (32.4, 47.4), (33.6, 45.9), (34.8, 45.5),
                      (35.8, 46.0), (36.9, 45.0), (38.3, 44.3)]},
    "levant": {"name": "Israel", "circles": [(31.6, 34.9, 150)],
               "poly": [(33.3, 35.1), (33.3, 35.6), (32.7, 35.6), (32.4, 35.55), (31.5, 35.45), (29.5, 34.95), (31.2, 34.25), (31.6, 34.45), (32.0, 34.65), (32.9, 34.95)]},
}


def inside(la, lo, poly):
    """Point-in-polygon (ray casting), poly = [(lat, lon), ...]."""
    ok, j = False, len(poly) - 1
    for k in range(len(poly)):
        (a1, o1), (a2, o2) = poly[k], poly[j]
        if (o1 > lo) != (o2 > lo) and la < (a2 - a1) * (lo - o1) / (o2 - o1) + a1:
            ok = not ok
        j = k
    return ok


# Jan 1, 2027 (owner: stay under adsb.lol's 500 requests a day): the airspace count is OFF. Almost no receivers hear Iran (0.3 planes on average, of any kind)
# or Israel (3), so it never could score, and it cost 9 of our 10 requests per update. Its place goes to GPS jamming.
sky = {}


def jam_count(ac_):
    """(planes that report NACp, planes whose NACp is poor). Airborne, own ADS-B position only: MLAT and ground traffic say nothing about GPS."""
    n_ = bad_ = 0
    for p in ac_:
        if p.get("alt_baro") == "ground" or not str(p.get("type") or "").startswith("adsb") or p.get("nac_p") is None or (p.get("version") or 0) < 1:
            continue
        n_ += 1
        bad_ += p["nac_p"] < 8
    return n_, bad_


# ---------------------------------------------------------------- 1c. GPS jamming (Jan 1, 2027, owner)
# Every airliner broadcasts how accurate its own position is (NACp). Jammers and spoofers make that drop, so planes work as jamming sensors (same idea as
# gpsjam.org). Share of planes in the circle with NACp below 8, over the last 24 h of hourly looks, one plane taken off for a faulty set; 20+ planes needed.
# One circle per area, once an hour: 9 x 24 = 216 requests a day + about 77 for military planes. Shown, not scored, for the first 14 days.
JAM = {"baltics": (56.0, 22.5, 250), "ukraine": (47.0, 27.5, 250), "levant": (32.5, 34.5, 200), "turkey": (39.5, 35.0, 250), "caucasus": (41.0, 45.0, 220),
       "gulf": (25.5, 54.0, 250), "korea": (37.3, 126.8, 150), "taiwan": (24.0, 120.5, 200), "southasia": (31.5, 74.0, 220)}
jam_st = hist.setdefault("jam", {})
if SLOW:
    for i, (la, lo, r) in JAM.items():
        d = get("https://api.adsb.lol/v2/point/%s/%s/%s" % (la, lo, r), 20, tries=1)
        if isinstance(d, dict):
            n_, bad_ = jam_count(d.get("ac") or [])
            jam_st.setdefault(i, []).append([round(NOW), n_, bad_])
for i in list(jam_st):
    jam_st[i] = [x for x in jam_st[i] if NOW - x[0] < 24 * 3600]
jam = {}
for i, L in jam_st.items():
    n_, bad_ = sum(x[1] for x in L), sum(x[2] for x in L)
    if n_ >= 20:
        jam[i] = {"pct": round(100 * max(0, bad_ - 1) / n_, 1), "n": n_, "looks": len(L)}
print("WR GPS jamming (% of planes with poor GPS, 24 h):", {i: (v["pct"], v["n"]) for i, v in jam.items()}, "looks", {i: [x[1:] for x in L[-1:]] for i, L in jam_st.items()})

# ---------------------------------------------------------------- 2. news surge (GDELT, hourly)
news = prev.get("news_raw") or {}
# Nov 29 (owner): GDELT's raw 15-minute files first (gdelt_files.py: no search API, so no 429s), with local "on the
# ground" reports per area. The search-API query below stays as a backup for areas the files can't read yet.
gd_state, gd_local, gd_ok = prev.get("gd_state") or {}, {}, set()
try:
    import gdelt_files
    gd_state, gd_read, gd_local = gdelt_files.run(gd_state, HOTSPOTS, NOW, get)
    for _i, _r in gd_read.items():
        news[_i] = _r
        gd_ok.add(_i)
except Exception as _e:
    print("  GDELT files failed:", str(_e)[:120])
# GDELT limits shared servers hard, so each run refreshes ONE hotspot (the stalest); its data is daily anyway.
todo = sorted([h for h in HOTSPOTS if h["id"] not in gd_ok],
              key=lambda h: (news.get(h["id"]) or {}).get("at", 0))[:1 if "--all" not in sys.argv else 8]
def news_normal(days):
    """Nov 27 (owner): GDELT sometimes loses most of a day's stories. Days below 30% of a typical busy day (75th
    percentile) are treated as broken and left out, so they can't drag 'normal' down and make every region look 3x."""
    xs = sorted(days)
    if not xs:
        return 0, 0
    p75 = xs[min(len(xs) - 1, int(len(xs) * .75))]
    good = [x for x in xs if x >= 0.3 * p75]
    if len(good) < 5:
        good = xs
    return good[len(good) // 2], len(xs) - len(good)


for _k, _v in list(news.items()):                         # older readings: re-figure 'normal' from their stored days
    if _v.get("v") != 2 and len(_v.get("series") or []) >= 8:
        _v["normal"], _v["gaps"] = news_normal(_v["series"][:-2]); _v["v"] = 2
for h in todo:
    if (news.get(h["id"]) or {}).get("at", 0) > NOW - 40 * 60:
        continue
    q = h["gdelt"] + " " + GDELT_CONFLICT + " sourcelang:english"
    d = get("https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode(
        {"query": q, "mode": "timelinevolraw", "format": "json", "timespan": "30d"}), 45, tries=2, wait=25)
    try:
        pts = [p["value"] for p in d["timeline"][0]["data"]]
    except Exception:
        continue
    if len(pts) < 8:
        continue
    frac = max(0.25, (NOW % 86400) / 86400)               # last full day, or today so far scaled to a full day
    last = max(pts[-2], pts[-1] / frac)
    base, gaps = news_normal(pts[:-2])                    # Nov 27: median of the 4 weeks before, GDELT's broken days left out
    news[h["id"]] = {"day": round(last), "normal": base, "series": pts[-14:], "at": NOW, "v": 2, "gaps": gaps}
    if "--all" in sys.argv:
        time.sleep(12)
news = {k: v for k, v in news.items() if NOW - v.get("at", NOW) < 2 * 86400}     # drop stale readings
print("WR news:", {k: (v["day"], v["normal"]) for k, v in news.items()})

# ---------------------------------------------------------------- 3. Google Trends (hourly)
trends = prev.get("trends_raw") or {}
if SLOW:
    import xml.etree.ElementTree as ET
    geos = sorted({g for h in HOTSPOTS for g in h["geos"]} | {"US", "GB"})
    per = {}
    for g in geos:
        b = get("https://trends.google.com/trending/rss?geo=" + g, 20, raw=True, tries=1)
        if not b:
            continue
        try:
            root = ET.fromstring(b)
        except Exception:
            continue
        items = []
        for it in root.iter("item"):
            t = (it.findtext("title") or "").strip()
            news_t = " ".join((n.text or "") for n in it.iter() if n.tag.endswith("news_item_title"))
            items.append((t, news_t))
        per[g] = items
        time.sleep(0.4)
    trends = {}
    for h in HOTSPOTS:
        hits = []
        for g in h["geos"]:
            for t, nt in per.get(g, []):
                if is_sport(t + " " + nt):                   # Dec 2: sports searches never count
                    continue
                # Dec 1 (owner): the search ITSELF must be about conflict or name the area (a football club or TV show
                # whose linked articles happen to mention the war no longer counts)
                if not matches(t, IGNORE) and not matches(t, h["exclude"]) and not peace_only(t) and (is_conflict(t) or (hit(t, h) and is_conflict(nt))):
                    hits.append({"geo": g, "q": t})
        for g in ("US", "GB"):                           # the world's biggest audiences searching about the region
            for t, nt in per.get(g, []):
                if hit(t, h) and is_conflict(t + " " + nt) and not peace_only(t) and not is_sport(t + " " + nt):   # Dec 1: the search must name the area ("crime" alone no longer counts)
                    hits.append({"geo": g, "q": t})
        trends[h["id"]] = hits[:6]
    print("WR trends:", {k: len(v) for k, v in trends.items()})

# ---------------------------------------------------------------- 4. Conflict Radar headlines (every run)
radar_items = (load("desk.json", {}) or {}).get("conflict") or []
radar = {h["id"]: [c for c in radar_items if hit(c.get("title"), h) and not peace_only(c.get("title"))
                   and not is_sport(c.get("title"))] for h in HOTSPOTS}   # Nov 27: talks/deals don't count; Dec 8: nor sport

# ---------------------------------------------------------------- 5. markets (every run)
movers = (load("movers.json", {}) or {}).get("movers") or []
alpha = (load("alpha_live.json", {}) or {}).get("markets") or []
matches_ = (load("matches.json", {}) or {}).get("matches") or []
ahist = load("alpha_hist.json", [])
# Dec 5 (owner, heat-map review): an Alpha price that changed with no trades is a quote, not a move. 11 days of data:
# Levant's market signal was mostly "Next Israeli government formed by...?" at $0 volume. Traded = all-time volume up
# $5+ over 24 h, from most_traded.py's true-volume tracker (alpha_tot); without it, Alpha's own 24 h figure.
_atot = (load("most_traded.json", {}) or {}).get("alpha_tot") or {}


def alpha_traded(m):
    pts = _atot.get(str(m.get("slug") or ""))
    if pts:
        old = [p for p in pts if p[0] <= NOW - 86400]
        return pts[-1][1] - (old[-1][1] if old else pts[0][1]) >= 5
    return float(m.get("twentyFourHrVolume") or 0) >= 5


# Dec 5: election / government-formation markets track politics, not escalation; they stay out of the heat-map signal
# (still listed on the page). Levant's ELEVATED readings leaned on "Next Israeli government formed by...?".
# Dec 8 (owner, heat-map review with 14 days of data): a market move only heats a region when it points toward conflict.
# Before, any big move counted: "Russia military action against EU country" falling 30c, or a ceasefire market rising,
# made Ukraine and the Gulf look hotter (about half of their market readings Dec 5-8 were calming moves).
PEACE = re.compile(r"(?i)\b(cease-?fire|truce|peace|deal|agreement|accord|talks|summit|normali[sz]\w*|return\w* to normal|re-?open\w*|"
                   r"end(?:s|ed)? (?:of|to) (?:the )?(?:\w+ )?(?:war|blockade|conflict|fighting|hostilities|siege|occupation|invasion)|"
                   r"(?:war|conflict|fighting|hostilities)\b[^?]{0,25}\bends?|lift\w*|withdraw\w*|release\w*|recogni[sz]\w*|continues?|"
                   r"agree\w*|disarm\w*|"
                   # Dec 19 (owner, recalibration): a prisoner exchange or a diplomatic meeting rising is a step toward calm.
                   # 11 Dec 13-19 Ukraine "toward conflict" readings were "Russia x Ukraine prisoner exchange" up 36-38c.
                   r"prisoners?|exchange\w*|swap\w*|diplomat\w*|meet\w*|negotiat\w*|de-?escalat\w*|humanitarian)\b")
NO_DIRECTION = re.compile(r"(?i)\bvisit\w*\b")          # a leader's trip: no escalation direction


def escalation(r):
    """Cents a market moved TOWARD conflict (0 if it moved toward calm or has no direction)."""
    t = (r.get("title") or "").split(" · ")[0]
    if NO_DIRECTION.search(t):
        return 0.0
    mv = r.get("move") or 0
    return max(0.0, -mv if PEACE.search(t) else mv)


# Dec 12 (owner, formula review): + leader-out / government-type markets. "Netanyahu out by...?" +18 to +40c and "What kind
# of government will Israel form?" were the Levant's top "moves toward conflict" Dec 8-12.
NOT_CONFLICT = re.compile(r"(?i)\b(elections?|elected|government formed|form(?:s|ing)? (?:a|the|next) government|coalition|"
                          r"out (?:by|as|of office)|resign\w*|step(?:s)? down|leave office|ousted|impeach\w*|kind of government|"
                          r"nominee|primary|knesset|polls?|vote share|seats|"
                          r"leader\b[^?]{0,20}\bend of|next leader|who will lead|head of state)\b")   # Dec 19: "Venezuela leader end of 2026?"


def alpha_prices(m):
    out = {}
    for o in m.get("options") or []:
        p = o.get("yesProb")
        if isinstance(p, (int, float)):
            out[o.get("title") or "Yes"] = round(p / 10000, 1)
    return out


def alpha_shown(m):
    """Dec 30: (title, price) for the area's list. A market with several answers shows its busiest priced answer, named the way the
    Polymarket rows are ("Question by...? · December 31, 2027"). Before, "by...?" could show one date's price without saying which."""
    ops = m.get("options") or []
    got = [o for o in ops if isinstance(o.get("yesProb"), (int, float))]
    if not got:
        return m["title"], None
    o = max(got, key=lambda o: float(o.get("volume") or 0))
    lab = str(o.get("label") or "").strip()
    return m["title"] + (" · " + lab if len(ops) > 1 and lab and lab != "Yes" else ""), round(o["yesProb"] / 10000, 1)


def alpha_move(mid):
    """Biggest 24 h move (cents) across a market's options, from alpha_hist.json snapshots."""
    if not isinstance(ahist, list) or not ahist:
        return 0, None
    old = min(ahist, key=lambda s: abs(NOW - 86400 - s.get("t", 0)))
    new = ahist[-1]
    a, b = (old.get("p") or {}).get(mid) or {}, (new.get("p") or {}).get(mid) or {}
    best, lab = 0, None
    for k, v in b.items():
        if k in a and isinstance(v, (int, float)) and isinstance(a[k], (int, float)) and abs(v - a[k]) > abs(best):
            best, lab = v - a[k], k
    return round(best, 1), lab


mk = {}
for h in HOTSPOTS:
    rows = []
    for m in alpha:
        if m.get("hidden") or not hit(m.get("title"), h) or (h["id"] in NEW_IDS and not war_areas.about(m.get("title"), h)):
            continue
        mv, lab = alpha_move(m.get("id"))
        if not alpha_traded(m):
            mv = 0                                             # Dec 5: no trades, no move
        name, cents = alpha_shown(m)
        rows.append({"site": "alpha", "title": name, "vol": round(max(float(m.get("volume") or 0), sum(float(o.get("volume") or 0) for o in m.get("options") or []))),
                     "url": "https://www.alphaarcade.com/market/" + (m.get("slug") or ""),
                     "price": cents, "move": mv, "move_opt": lab})
    rows.sort(key=lambda r: -r["vol"])
    other = []
    for x in movers:
        if hit(x.get("title"), h) and x.get("site") in ("polymarket", "kalshi") and (h["id"] in CORE_IDS or war_areas.about(x.get("title"), h)):
            other.append({"site": x["site"], "title": x["title"] + ("" if x.get("outcome") in (None, "Yes") else " · " + x["outcome"]),
                          "price": x.get("price"), "move": round(x.get("change") or 0, 1), "url": x.get("url"), "vol": x.get("vol24") or 0})
    other.sort(key=lambda r: -abs(r["move"]))
    allm = [r for r in rows + other if not NOT_CONFLICT.search(r.get("title") or "")]   # Dec 5: politics markets listed, not scored
    big = max(allm, key=escalation, default=None)                  # Dec 8: the biggest move TOWARD conflict
    calm = max([r for r in allm if not NO_DIRECTION.search(r.get("title") or "")],
               key=lambda r: abs(r.get("move") or 0) - escalation(r), default=None)
    calm = calm if calm and abs(calm.get("move") or 0) >= 3 and escalation(calm) == 0 else None
    have = {r["url"] for r in other[:3]}                   # Dec 27: no big mover? show the busiest open markets about the area
    other = other[:3] + [r for r in (_am or {}).get(h["id"]) or [] if r["url"] not in have]
    mk[h["id"]] = {"alpha": rows[:4], "other": other[:3], "big": big if big and escalation(big) >= 3 else None, "calm": calm}

# ---------------------------------------------------------------- 6. chokepoints (IMF PortWatch, hourly)
choke = prev.get("chokepoints") or {}
# Dec 22 (owner: shipping sat on Dec 13): the IMF publishes once a week (usually Tuesday, days through Sunday) and its server
# often answers "too many requests". Now: ONE request for all four sea lanes (was four), retries inside the run, and a new try
# every ~20 min run (not hourly) when the last try failed or a new batch is due. "ship_feed" records it for the watchdog.
PORTS = ("Strait of Hormuz", "Bab el-Mandeb Strait", "Suez Canal", "Panama Canal")
ship_feed = dict(prev.get("ship_feed") or {})


def portwatch(tries=2, wait=15):          # short: the whole heat-map step is cut off at 300 s
    """Newest ~100 days for the four chokepoints -> ({name: [{"d", "n", "tk"}, ...]}, error or None)."""
    q = {"where": "portname IN (%s)" % ",".join("'%s'" % x for x in PORTS), "outFields": "date,portid,portname,n_total,n_tanker",
         "orderByFields": "date DESC", "resultRecordCount": 100 * len(PORTS), "f": "json"}
    url = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query?"
    day = lambda v: v[:10].replace("/", "-") if isinstance(v, str) else time.strftime("%Y-%m-%d", time.gmtime(v / 1000))
    err = "no answer"
    for i in range(tries):
        if i:
            time.sleep(wait)
        d = get(url + urllib.parse.urlencode(q), 20, tries=1, wait=0)
        try:
            if d and d.get("features"):
                by = {}
                for f in d["features"]:
                    x = f["attributes"]
                    if x.get("n_total") is not None:
                        by.setdefault(x["portname"], []).append({"d": day(x["date"]), "n": x["n_total"], "tk": x.get("n_tanker")})
                return {k: sorted(v, key=lambda r: r["d"]) for k, v in by.items()}, None
            e = (d or {}).get("error") or {}
            err = "%s %s" % (e.get("code", ""), e.get("message", "no answer")) if d else "no answer"
        except Exception as x:
            err = "could not read the answer: %s" % x
        print("  WR PortWatch try %d: %s" % (i + 1, str(err)[:120]))
    return {}, str(err).strip()[:120]


def ship_age():
    """Days since the last day of the OLDEST of the four lanes (99 = nothing yet)."""
    ds = [(choke.get(k) or {}).get("latest") for k in PORTS]
    if not all(ds):
        return 99
    return (datetime.fromtimestamp(NOW, timezone.utc).date() - datetime.strptime(min(ds), "%Y-%m-%d").date()).days


if SLOW or ship_feed.get("error") or ship_age() >= 8:
    got, bad = portwatch()
    missing = [k for k in PORTS if not got.get(k)]
    if got and missing:
        bad = "no rows for " + ", ".join(missing)
    for nm, rows in got.items():
        if nm not in PORTS or rows[-1]["d"] < ((choke.get(nm) or {}).get("latest") or ""):
            continue                                  # never step back to an older day
        ma7 = [round(sum(r["n"] for r in rows[max(0, i - 6):i + 1]) / len(rows[max(0, i - 6):i + 1]), 1) for i in range(len(rows))]
        n30 = sorted(r["n"] for r in rows[-37:-7]) or [rows[-1]["n"]]
        n90 = sorted(r["n"] for r in rows[-97:-7]) or n30
        tk = [r["tk"] for r in rows[-7:] if r.get("tk") is not None]          # Nov 28: oil tankers (7-day average)
        choke[nm] = {"latest": rows[-1]["d"], "day": rows[-1]["n"], "ma7": ma7[-1], "normal30": n30[len(n30) // 2],
                     "normal90": n90[len(n90) // 2], "tk7": round(sum(tk) / len(tk), 1) if tk else None,
                     "series": [[r["d"], r["n"], m, r.get("tk")] for r, m in zip(rows[-60:], ma7[-60:])]}
    ship_feed = {"tried": NOW, "ok_at": NOW if not bad else ship_feed.get("ok_at"), "error": bad}
    print("WR PortWatch:", "ok" if not bad else "FAILED (%s), next run tries again" % bad, "| oldest lane is %d days old" % ship_age())
    # Dec 10 (owner): backup for Hormuz. straits.live republishes PortWatch's daily Hormuz transits (free, no key; cite IMF).
    # If it has a newer day than we got from PortWatch (PortWatch slow or down), add that day and redo the 7-day average.
    try:
        sl = get("https://straits.live/status", 30) or {}
        dt = sl.get("dailyTransits") or {}
        hz = choke.get("Strait of Hormuz")
        sd, sn = str(dt.get("date") or ""), dt.get("nTotal")
        if hz and re.match(r"\d{4}-\d{2}-\d{2}$", sd) and isinstance(sn, (int, float)) and sd > hz["latest"]:
            ser = [x for x in hz["series"] if x[0] != sd] + [[sd, sn, None, dt.get("nTanker")]]
            last = [x[1] for x in ser[-7:]]
            ser[-1][2] = round(sum(last) / len(last), 1)
            hz.update({"latest": sd, "day": sn, "ma7": ser[-1][2], "series": ser[-60:], "via": "straits.live"})
            print("WR Hormuz backup (straits.live): added", sd, sn, "-> 7-day", ser[-1][2])
        else:
            print("WR Hormuz backup (straits.live): latest %s, ours %s - nothing to add" % (sd or "?", (hz or {}).get("latest")))
    except Exception as e:
        print("  WR straits.live failed:", str(e)[:120])
    print("WR chokepoints:", {k: (v["latest"], v["ma7"]) for k, v in choke.items()})

# ---------------------------------------------------------------- 6b. live ships (aisstream.io, hourly, needs AISSTREAM_KEY)
# Counts the ships inside each chokepoint box during a ~70 s listen: a live "how busy is it right now" reading,
# days ahead of PortWatch. Coverage depends on shore receivers, so it's compared only with its own history.
LIVE_BOXES = {"Strait of Hormuz": [[25.85, 55.9], [26.95, 57.1]], "Persian Gulf (waiting area)": [[24.0, 48.5], [29.8, 55.8]],
              "Bab el-Mandeb Strait": [[12.35, 43.05], [13.05, 43.65]], "Suez Canal": [[29.85, 32.2], [31.35, 32.65]],
              "Panama Canal": [[8.85, -79.98], [9.42, -79.48]]}
live = prev.get("live_ships") or {}
# Dec 23 (Cato): aisstream went silent at 3:49 AM ET and every box was saved as 0. Drop those false zeros (safe to run every time).
_sk = ["ships:" + n for n in LIVE_BOXES]
_ok = {t for k in _sk for t, v in hist["obs"].get(k, []) if v or t < 1798015799}
for k in _sk:
    if k in hist["obs"]:
        hist["obs"][k] = [x for x in hist["obs"][k] if x[0] in _ok]
if not any(v.get("now") for v in live.values()):
    live = {}
KEY = os.environ.get("AISSTREAM_KEY")
if SLOW and KEY:
    try:
        import asyncio, websockets

        async def listen(secs=70):
            seen, got = {k: {} for k in LIVE_BOXES}, 0
            names = list(LIVE_BOXES)
            async with websockets.connect("wss://stream.aisstream.io/v0/stream", open_timeout=45) as ws:
                await ws.send(json.dumps({"APIKey": KEY, "BoundingBoxes": [LIVE_BOXES[n] for n in names],
                                          "FilterMessageTypes": ["PositionReport"]}))
                end = time.time() + secs
                while time.time() < end:
                    try:
                        msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=max(1, end - time.time())))
                    except asyncio.TimeoutError:
                        break
                    if msg.get("error"):                 # e.g. a rejected key: used to be skipped without a word
                        raise RuntimeError("aisstream says: %s" % msg["error"])
                    got += 1
                    md = msg.get("MetaData") or {}
                    pr = (msg.get("Message") or {}).get("PositionReport") or {}
                    la, lo = md.get("latitude", pr.get("Latitude")), md.get("longitude", pr.get("Longitude"))
                    if la is None or lo is None:
                        continue
                    for n in names:
                        (a1, o1), (a2, o2) = LIVE_BOXES[n]
                        if a1 <= la <= a2 and o1 <= lo <= o2:
                            seen[n][md.get("MMSI")] = pr.get("Sog") or 0
            return seen, got

        try:
            seen, got = asyncio.run(listen())
        except Exception as e1:                          # Dec 2: handshake timed out on 15 of 17 hourly tries, retry once
            print("  WR live ships: first try failed (%s), retrying" % str(e1)[:60])
            time.sleep(5)
            seen, got = asyncio.run(listen())
        if not any(seen.values()):                       # Dec 23 (Cato): 0 in every box = the feed is silent, not empty seas
            print("WR live ships: no data (%d messages received)" % got)
        else:
            for n, ships in seen.items():
                moving = sum(1 for v in ships.values() if (v or 0) >= 3)
                remember("ships:" + n, len(ships), keep_days=60)
                live[n] = {"now": len(ships), "moving": moving, "normal": normal("ships:" + n, min_points=24), "at": NOW}
            print("WR live ships:", {k: (v["now"], v["moving"], v["normal"]) for k, v in live.items()})
    except Exception as e:
        print("  WR live ships failed:", str(e)[:120])

# Dec 3 (owner): live Hormuz from hormuz.now (free, CC BY 4.0, credit + link). PortWatch (what the markets settle on) runs
# ~4-7 days late; hormuz.now publishes its own live AIS count next to PortWatch's for each day, so the overlap tells us how
# its counts compare. Days PortWatch hasn't published yet are filled with live counts x that ratio = an ESTIMATE.
hzn = prev.get("hormuz_now") or {}
if SLOW or (choke.get("Strait of Hormuz") or {}).get("latest") != hzn.get("pw_latest"):   # Dec 22: also right after a new IMF batch
    try:
        dj, sj = get("https://hormuz.now/api/daily.json", 30), get("https://hormuz.now/status.json", 30)
        days = [d for d in (dj or {}).get("days") or [] if d.get("date")]
        if not days or not sj:
            raise ValueError("no data")
        today = datetime.fromtimestamp(NOW, timezone.utc).strftime("%Y-%m-%d")
        ov = [d for d in days if d.get("hasPortwatch") and (d.get("total") or 0) > 0][-30:]
        lt, pw = sum(d["total"] for d in ov), sum(d.get("portwatch") or 0 for d in ov)
        scale = min(2.0, max(0.2, pw / lt)) if lt >= 20 else None
        pser = {x[0]: x[1] for x in ((choke.get("Strait of Hormuz") or {}).get("series") or [])}
        pw_latest = max(pser) if pser else max((d["date"] for d in days if d.get("hasPortwatch")), default=None)
        est = [[d["date"], round(d["total"] * scale, 1), d["total"], d.get("tankers") or 0] for d in days
               if pw_latest and d["date"] > pw_latest and d["date"] < today and scale]          # whole days only
        comb = [(dt, v) for dt, v in sorted(pser.items())] + [(e[0], e[1]) for e in est]
        last7 = [v for _, v in comb[-7:]]
        fl = sj.get("fleet") or {}
        wh = [x for x in (hzn.get("wait_hist") or []) if x[0] != today][-60:] + [[today, fl.get("waitingGulf"), fl.get("waitingOman")]]
        hzn = {"at": NOW, "pw_latest": pw_latest, "scale": round(scale, 2) if scale else None, "est": est,
               "ma7_est": round(sum(last7) / len(last7), 1) if len(last7) == 7 and est else None,
               "live_avg7": round(sj.get("avg7d"), 1) if sj.get("avg7d") is not None else None,
               "last24": {k: (sj.get("last24h") or {}).get(k) for k in ("total", "in", "out", "tankers")},
               "waiting": {"gulf": fl.get("waitingGulf"), "oman": fl.get("waitingOman")}, "wait_hist": wh,
               "baseline": (sj.get("baseline") or {}).get("daily"), "health": (sj.get("feed") or {}).get("health")}
        print("WR hormuz.now:", {k: hzn[k] for k in ("pw_latest", "scale", "ma7_est", "live_avg7", "last24", "waiting")}, "est days:", est)
    except Exception as e:
        print("  WR hormuz.now failed:", str(e)[:120])

# Alpha's Hormuz market: settles on the PortWatch 7-day average reaching the target
hormuz_mkts = []
for m in alpha:
    if "hormuz" in m["title"].lower() and not m.get("hidden"):
        tgt = re.search(r"equal to or above (\d+)", m.get("rules") or "")
        hormuz_mkts.append({"title": m["title"], "url": "https://www.alphaarcade.com/market/" + m["slug"], "vol": round(m.get("volume") or 0),
                            "target": int(tgt.group(1)) if tgt else None, "options": alpha_prices(m)})
hormuz_mkts.sort(key=lambda r: -r["vol"])
# Nov 28 (owner): shipping markets on all three sites for the SHIPPING TRAFFIC tab (cross-site rows from matches.json)
ship_mkts = []
try:
    _SH = re.compile(r"hormuz|suez|red sea|houthi|bab el|panama canal|shipping lane|strait", re.I)
    for r in json.load(open("matches.json")).get("matches", []):
        ts_ = " ".join([r["title"]] + [x.get("title") or "" for x in r["sites"].values()])
        if not _SH.search(ts_) or re.search(r"taiwan strait", ts_, re.I) or r.get("label") != "SAME":
            continue                              # SAME only: a "similar" pair's prices aren't comparable
        ship_mkts.append({"title": r["title"], "outcome": r.get("outcome"), "label": r.get("label"), "close": r.get("close"),
                          "prices": r.get("prices") or {}, "urls": {k: x.get("url") for k, x in r["sites"].items()}})
    ship_mkts = ship_mkts[:8]
except Exception as e:
    print("  WR shipping markets:", e)

# ---------------------------------------------------------------- 7. USDC on Algorand (hourly)
usdc = prev.get("usdc") or {}
if SLOW:
    um = next((m for m in alpha if "USDC" in m["title"] and "Algorand" in m["title"] and not m.get("hidden")), None)
    excl = sorted(set(re.findall(r"\b[A-Z2-7]{58}\b", (um or {}).get("rules") or "")))
    idx = "https://mainnet-idx.algonode.cloud/v2"
    a = get(idx + "/assets/31566704", 20)
    try:
        total = a["asset"]["params"]["total"]
        reserve = a["asset"]["params"]["reserve"]
        if reserve not in excl:
            excl.append(reserve)
        held = 0
        for ad in excl:
            r = get(idx + "/accounts/%s/assets?asset-id=31566704" % ad, 20) or {}
            held += sum(x.get("amount", 0) for x in r.get("assets") or [] if x.get("asset-id") == 31566704)
        supply = (total - held) / 1e6
        s = usdc.get("series") or []
        if not s or s[-1][0] != time.strftime("%Y-%m-%d"):
            s.append([time.strftime("%Y-%m-%d"), round(supply)])
        else:
            s[-1][1] = round(supply)
        usdc = {"supply": round(supply), "target": 200_000_000, "excluded": len(excl), "series": s[-120:],
                "market": {"title": um["title"], "url": "https://www.alphaarcade.com/market/" + um["slug"], "options": alpha_prices(um),
                           "vol": round(um.get("volume") or 0)} if um else None}
        print("WR USDC on Algorand: $%.1fM (excluding %d addresses)" % (supply / 1e6, len(excl)))
    except Exception as e:
        print("  WR USDC failed:", str(e)[:80])

# ---------------------------------------------------------------- 7. oil, VIX, gold (desk.json quotes, every run)
# Nov 24 (owner): money moves before headlines. Oil speaks for the oil regions; VIX (fear) and gold (safe haven) are
# world-wide, so together they make a "fear gauge" that lifts every hotspot already showing activity.
Q = (load("desk.json", {}) or {}).get("quotes") or {}
def qv(k, f="price"):
    return (Q.get(k) or {}).get(f)
clamp = lambda x: max(0.0, min(1.0, x))
oilchg = max([v for v in (qv("brent", "change"), qv("wti", "change")) if v is not None], key=abs, default=None)
macro, fear = {"oil": {"brent": qv("brent"), "wti": qv("wti"), "change": oilchg}}, []
vix, gold = qv("vix"), qv("gold")
# Dec 13: a quote only counts toward "normal" once per new price print. Weekends / after hours repeated Friday's close
# every 20 min (~30% of the VIX and gold history), pulling "normal" toward closing prices. Old repeats collapsed once.
for _k in ("g:vix", "g:gold"):
    _s = hist["obs"].get(_k) or []
    hist["obs"][_k] = [x for i, x in enumerate(_s) if i == 0 or x[1] != _s[i - 1][1]]
def remember_quote(key, value):
    t, seen = qv(key[2:], "time"), hist.setdefault("qt", {})
    if t and seen.get(key) == t:
        return                                              # same print as last run (market closed): don't count it again
    seen[key] = t
    remember(key, value)
if vix:
    nv = normal("g:vix", 12); remember_quote("g:vix", vix)
    p_ = 0.5 * clamp((vix - 15) / 20) + 0.5 * (clamp((vix / nv - 1) / 0.5) if nv else clamp((vix - 15) / 20))   # VIX 15 calm, 35 panic
    macro["vix"] = {"price": vix, "change": qv("vix", "change"), "normal": nv, "part": round(100 * p_)}; fear.append(p_)
if gold:
    ng = normal("g:gold", 12); remember_quote("g:gold", gold)
    p_ = 0.5 * clamp((qv("gold", "change") or 0) / 2.5) + 0.5 * (clamp((gold / ng - 1) / 0.05) if ng else 0)   # +2.5% day / +5% vs normal = 1
    macro["gold"] = {"price": gold, "change": qv("gold", "change"), "normal": ng, "part": round(100 * p_)}; fear.append(p_)
gasj = load("gas.json", {}) or {}
if (gasj.get("rbob") or {}).get("chg5d") is not None:      # gasoline futures up 10¢+ in 5 days = full marks (a fall counts as calm)
    p_ = clamp(gasj["rbob"]["chg5d"] / 10)
    macro["gasoline"] = {"price": gasj["rbob"]["price"], "chg5d": gasj["rbob"]["chg5d"], "part": round(100 * p_)}; fear.append(p_)
stress = sum(fear) / len(fear) if fear else 0
macro["fear"] = round(100 * stress)
print("WR macro:", {k: (v.get("part") if isinstance(v, dict) else v) for k, v in macro.items()}, "oil", oilchg)

# ---------------------------------------------------------------- 8. dates: anniversaries + scheduled events
# Anniversaries live in warroom_config.json ("dates", editable); scheduled events come from our Catalyst Calendar.
TODAY = datetime.fromtimestamp(NOW, timezone.utc).date()
def days_to(md):
    m, d = map(int, md.split("-"))
    best = None
    for y in (TODAY.year - 1, TODAY.year, TODAY.year + 1):
        try:
            k = (datetime(y, m, d).date() - TODAY).days
        except ValueError:
            continue
        if best is None or abs(k) < abs(best):
            best = k
    return best
cats = (load("catalysts.json", {}) or {})
cats = cats.get("events", cats) if isinstance(cats, dict) else cats
dates = {}
for h in HOTSPOTS:
    rows = []
    for x in (CFG.get("dates") or {}).get(h["id"], []):
        k, w = days_to(x["md"]), x.get("window", 3)
        if k is not None and abs(k) <= w:
            rows.append({"kind": "anniversary", "days": k, "what": x["what"], "close": round(1 - abs(k) / (w + 1), 2)})
    for e in cats if isinstance(cats, list) else []:
        try:
            k = (datetime.strptime(str(e.get("date") or e.get("when"))[:10], "%Y-%m-%d").date() - TODAY).days
        except Exception:
            continue
        if 0 <= k <= 7 and hit(" ".join(str(e.get(f) or "") for f in ("title", "name", "what", "note")), h):
            rows.append({"kind": "scheduled", "days": k, "what": e.get("title") or e.get("name"), "close": round(1 - k / 8, 2)})
    for x in CFG.get("black_swans") or []:                 # past shocks tied to this region
        k = days_to(x["md"])
        if x.get("hotspot") == h["id"] and k is not None and abs(k) <= 3:
            rows.append({"kind": "black swan", "days": k, "what": "%s (%s)" % (x["what"], x["year"]), "close": round(1 - abs(k) / 4, 2)})
    rows.sort(key=lambda r: -r["close"])
    dates[h["id"]] = rows
# "This week in history": every past shock within 7 days of today, shown for context (only region-tied ones nudge a score)
this_week = sorted([{"days": days_to(x["md"]), "year": x["year"], "what": x["what"], "hotspot": x.get("hotspot")}
                    for x in CFG.get("black_swans") or [] if days_to(x["md"]) is not None and abs(days_to(x["md"])) <= 7],
                   key=lambda r: r["days"])
print("WR dates:", {k: len(v) for k, v in dates.items() if v})

# ---------------------------------------------------------------- score
SIG = ("flights", "news", "trends", "radar", "markets", "ships", "oil", "airspace")
cur, mk_norm = {}, {}
oil_norm = normal("g:oilabs")                              # Nov 27: a usual day's oil move (size), so +2% means more on a calm week
if oilchg is not None:
    remember("g:oilabs", round(abs(oilchg), 2))
for h in HOTSPOTS:
    i = h["id"]
    c = {"flights": round(recent_avg(i + ":flights", flights[i]["w"]), 1), "radar": len(radar[i]), "trends": len(trends.get(i) or []),
         "markets": escalation(mk[i]["big"]) if mk[i]["big"] else 0}
    fh = [v for t, v in hist["obs"].get(i + ":flights", [])]
    if len(fh) >= 100 and not any(fh) and not flights[i]["w"]:
        del c["flights"]                                     # Dec 1 (owner): no plane ever seen here (Red Sea): the bar can't speak, leave it out
        flights[i]["dark"] = True
    if i in news:
        c["news"] = news[i]["day"]
    # Dec 12 (owner, formula review): +5 ships/day floor. Hormuz runs ~3/day, so 1.7 vs 3 read as a 43% drop (72/100) and
    # kept "shipping" clearly up in 71% of Gulf readings Nov 24-Dec 12. Big lanes (Suez ~43/day) barely change.
    drops = [1 - (choke[n]["ma7"] + 5) / (choke[n]["normal90"] + 5) for n in h["choke"] if n in choke and choke[n]["normal90"]]
    if drops:
        c["ships"] = round(max(0, max(drops)) * 100)         # % below the 90-day normal
    if h["oil"] and oilchg is not None:
        c["oil"] = max(0.0, oilchg)                          # oil up today, % (a fall counts as calm)
    if i in sky:                                             # Dec 12: airspace, % below normal for this hour
        s_ = sky[i]
        base = normal_tod(i + ":sky")
        s_["normal"] = base
        s_["since"] = min([t for t, v in hist["obs"].get(i + ":sky", [])] or [NOW])
        s_["learning"] = NOW - s_["since"] < 14 * 86400
        if base is not None and base >= 8:                   # too few planes normally = the bar can't speak
            now_ = recent_avg(i + ":sky", s_["n"], mins=45)
            c["airspace"] = round(max(0.0, 1 - (now_ + 2) / (base + 2)) * 100)
        remember(i + ":sky", s_["n"], keep_days=60)
    cur[i] = c
    remember(i + ":flights", flights[i]["w"])               # raw reading (smoothing is applied when scoring)
    for k in ("radar", "trends"):
        remember(i + ":" + k, c[k])
    mk_norm[i] = normal(i + ":markets")                  # Nov 27: each region's usual biggest daily move
    remember(i + ":markets", c["markets"])

# Dec 17 (owner): four extra confirming signals (extra_signals.py): satellite fires, travel advisories, internet outages,
# Wikipedia readers. They can ADD heat when they fire (u >= 0.3) and count toward the 2/3-signal rule; they never pull a score down.
try:
    import extra_signals as XS
    xs, xs_state = XS.run(HOTSPOTS, prev, get, NOW, SLOW, remember, normal, unusual, hist["obs"])
except Exception as _e:
    print("  XS failed:", str(_e)[:120]); xs, xs_state = {}, prev.get("xs_state") or {}
for h in HOTSPOTS:                                          # Dec 31: landings (section 1a2)
    i = h["id"]
    evs_ = landed.get(i) or []
    n_ = len(evs_)
    base = normal(i + ":landed", 24)
    remember(i + ":landed", n_)
    u = unusual(n_, base, floor=2.0) if base is not None else None   # like station: 1 where there are usually none adds a little, 2+ = clearly up
    kc_ = {}
    for e in evs_:
        kc_[e[3]] = kc_.get(e[3], 0) + 1
    kinds_ = ", ".join("%d %s%s" % (v, k, "s" if v > 1 else "") for k, v in sorted(kc_.items(), key=lambda kv: -kv[1]))
    xs.setdefault(i, {})["landed"] = {"v": n_, "u": u, "url": "https://globe.adsb.lol/?lat=%s&lon=%s&zoom=5&mil=1" % (h["lat"], h["lon"]),
        "t": ("Military planes that landed here in the last 6 h: %s%s" % (kinds_, " (normally ~%s)" % base if base is not None else ""))
             if n_ else "No tankers, airlifters or bombers landed here in the last 6 h"}
for h in HOTSPOTS:                                          # Dec 19: planes on station (section 1a)
    i = h["id"]
    n_ = sum(station[i].values())
    base = normal(i + ":station", 24)
    remember(i + ":station", n_)
    u = unusual(n_, base, floor=2.0) if base is not None else None   # floor 2 like flights: 1 plane where there are usually none adds a little, 2+ = clearly up
    kinds_ = ", ".join("%d %s%s" % (v, k, "s" if v > 1 else "") for k, v in sorted(station[i].items(), key=lambda kv: -kv[1]))
    xs.setdefault(i, {})["station"] = {"v": n_, "u": u, "url": "https://globe.adsb.lol/?lat=%s&lon=%s&zoom=5&mil=1" % (h["lat"], h["lon"]),
        "t": ("Planes holding on station nearby for 40+ min: " + kinds_) if n_ else "No tankers or spy planes holding on station nearby"}
# Dec 25 (owner): strike odds. The likeliest new-military-action market about the area (war_odds.py: Polymarket + Kalshi,
# deadline within 45 days). 5c or less adds nothing, 30c+ = full. An absolute level on purpose, not "vs this area's normal":
# an area can be dangerous for weeks without a big move today. Adds heat, never pulls a score down.
_wo = load("war_odds.json", {}) or {}
for h in HOTSPOTS if NOW - (_wo.get("at") or 0) <= 6 * 3600 else []:
    rows_ = [r for r in _wo.get("rows") or [] if hit(r.get("title"), h) and r["end"] - NOW >= 86400]
    if rows_:
        r = max(rows_, key=lambda r: r["price"])
        xs.setdefault(h["id"], {})["odds"] = {"v": r["price"], "u": clamp((r["price"] - 5) / 25), "url": r["url"],
            "t": "Highest odds of new military action: “%s” at %.0f¢ (%s)" % (r["title"] + (" · " + r["label"] if r["label"] else ""),
                 r["price"], {"polymarket": "Polymarket", "kalshi": "Kalshi"}[r["site"]])}
for i, v in jam.items():                                     # Jan 1: GPS jamming (section 1c)
    base, first_ = normal(i + ":jam", 24), min([t for t, _ in hist["obs"].get(i + ":jam", [])] or [NOW])
    if SLOW:
        remember(i + ":jam", v["pct"])
    learn_ = base is None or NOW - first_ < 14 * 86400
    xs.setdefault(i, {})["jam"] = {"v": v["pct"], "u": None if learn_ else unusual(v["pct"], base, floor=3.0), "url": "https://gpsjam.org/?lat=%s&lon=%s&z=4" % JAM[i][:2],
        "t": "GPS trouble reported by %s%% of planes in the last 24 h%s%s" % (v["pct"], " (normally ~%s%%)" % base if base is not None else "", " · learning, not in the score yet" if learn_ else "")}
print("WR extra:", {i: {k: (v["v"], v["u"]) for k, v in r.items()} for i, r in xs.items() if r})

hot = []
MIX = float(CFG.get("mix_unusual", 0.75))                 # Nov 27 (owner): 75% of each signal = unusual for THIS region
RANK, TH = ["CALM", "ACTIVE", "ELEVATED", "HOT"], [0, 25, 50, 75]
PREVH = {x.get("id"): x for x in (prev.get("watch") or []) + (prev.get("hotspots") or [])}
FLOOR = dict({"flights": 12, "news": 60, "trends": 4, "radar": 4, "markets": 15, "ships": 60, "oil": 4, "airspace": 60}, **(CFG.get("floor") or {}))   # "a lot" for each signal
maxv = {k: max([cur[i].get(k, 0) for i in cur if i in CORE_IDS] + [FLOOR[k]]) for k in SIG}   # Dec 27: measured on the core areas, so adding areas never shifts their scores
for h in HOTSPOTS:
    i, c = h["id"], cur[h["id"]]
    parts, why, calib, us = {}, [], [], {}
    for k in SIG:
        if k not in c:
            continue
        level = min(1.0, c[k] / maxv[k]) if maxv[k] else 0          # compared with the other hotspots
        if k == "news":
            u = unusual(news[i]["day"], news[i]["normal"], floor=5)
        elif k == "markets":
            u = max(0.0, min(1.0, (c[k] - 3) / 12))                    # 3c move = 0, 15c+ = 1
            if mk_norm.get(i) is not None and c[k] >= 3:               # Nov 27: and vs this region's usual biggest move
                u = min(u, unusual(c[k], mk_norm[i], floor=3)) if c[k] < 15 else u
        elif k in ("ships", "airspace"):
            u = max(0.0, min(1.0, c[k] / 60))                          # 60%+ below normal = 1                          # traffic 60%+ below normal = 1
        elif k == "oil":
            level, u = clamp(c[k] / FLOOR["oil"]), clamp((c[k] - 1) / 4)  # +1% = 0, +5% = 1
            if oil_norm is not None and c[k] > 0:                      # Nov 27: and vs a usual day's oil move
                u = min(u, unusual(c[k], oil_norm, floor=0.75)) if c[k] < 5 else u
        elif k == "flights":
            # Dec 8 (owner, 14-day review): floor 2 like searches/headlines. With floor 1, a region that usually has 0
            # planes read "clearly up" at 2 planes: 20-38% of the time; floor 2 = 4-13% (Ukraine 22%).
            u = unusual(c[k], normal_tod(i + ":flights"), floor=2.0)
            if u is None:                                          # Dec 25: a new area has no flight history yet (crashed here)
                calib.append(k); u = level * 0.5
        else:
            u = unusual(c[k], normal(i + ":" + k), floor=float(CFG.get("count_floor", 2)))
            # Dec 5 (owner, heat-map review): searches and headlines are small counts that are usually 0, so with floor 1 a
            # single item read as "clearly above normal" (26 of the ELEVATED readings sampled). Floor 2: 1 item still adds
            # (~0.37), 2+ items count as clearly up.
            if u is None:
                calib.append(k); u = level * 0.5                       # until we know "normal", lean on the level
        parts[k] = round(100 * ((1 - MIX) * level + MIX * u))
        us[k] = u
    # Dec 1 (owner): cross-check a flight spike against a different kind of evidence. Backed by conflict news or Conflict
    # Radar running above normal = "confirmed by news"; not backed = the flight bar counts at half.
    fcheck = None
    if us.get("flights", 0) >= 0.5:
        nr = (news[i]["day"] + 5) / (news[i]["normal"] + 5) if i in news else 0
        if nr >= 1.3 or (us.get("radar") or 0) >= 0.3:
            fcheck = "confirmed by news"
        else:
            fcheck = "not backed by news yet, counted at half"
            parts["flights"] = round(parts["flights"] / 2)
    flights[i]["check"] = fcheck
    learn = (sky.get(i) or {}).get("learning", True)
    wt = {k: WEIGHTS.get(k, 1) * (h["oil"] if k == "oil" else 1) * (0 if k == "airspace" and learn else 1) for k in parts}
    score = round(sum(parts[k] * wt[k] for k in parts) / sum(wt.values())) if parts and sum(wt.values()) else 0
    # Dec 27 (owner: "more accurate and realistic"): heat seen from space is mostly farm burning and gas flares (1,405 spots kept Taiwan's box hot
    # over burning fields in Vietnam). A jump counts only while conflict news in the area is above its normal too.
    fx = (xs.get(i) or {}).get("fires")
    if fx and (fx["u"] or 0) >= 0.3 and not (i in news and (news[i]["day"] + 5) / (news[i]["normal"] + 5) >= 1.3):
        fx["u"], fx["t"] = 0.0, fx["t"] + " · no extra conflict news with it, so not counted (often farm burning)"
    for k, v in (xs.get(i) or {}).items():                  # Dec 17: extra signals (see above)
        if v["u"] is None:
            calib.append(k); continue
        parts[k], us[k] = round(100 * v["u"]), v["u"]
        if v["u"] >= 0.3:
            wt[k] = WEIGHTS.get(k, 1)
    if any(k in wt for k in ("fires", "advisory", "netout", "wiki", "station", "landed", "odds", "jam")):
        score = max(score, round(sum(parts[k] * wt[k] for k in wt) / sum(wt.values())))
    # dots that amplify, not create: the fear gauge and a key date lift a hotspot that already shows activity
    act = min(1.0, score / 40)
    lift_fear = round(stress * 12 * act)
    dclose = max([r["close"] for r in dates[i]], default=0)
    lift_date = round(dclose * 10 * act)
    score = min(100, score + lift_fear + lift_date)
    f = flights[i]
    if f["n"]:
        nt = ", ".join("%d %s%s" % (v, k, "s" if v > 1 else "") for k, v in sorted(f["notable"].items(), key=lambda kv: -kv[1]))
        why.append({"k": "flights", "t": "%d military aircraft broadcasting near the region%s%s" % (f["n"], (" incl. " + nt) if nt else "",
                    (" · " + f["check"]) if f.get("check") else ""),
                    "u": "https://globe.adsb.lol/?lat=%s&lon=%s&zoom=5&mil=1" % (h["lat"], h["lon"])})
    if i in sky:
        s_ = sky[i]
        why.append({"k": "airspace", "t": "Airspace over %s: %d planes broadcasting now%s%s" % (s_["name"], s_["n"],
                    " (normally ~%d at this hour)" % s_["normal"] if s_.get("normal") is not None else "",
                    " · learning, not in the score yet" if s_.get("learning") else ""),
                    "u": "https://globe.adsb.lol/?lat=%s&lon=%s&zoom=5" % SKY[i]["circles"][0][:2]})
    if i in news:
        r = (news[i]["day"] + 5) / (news[i]["normal"] + 5)
        why.append({"k": "news", "t": ("%s different news stories about fighting here in the last 24 h" if news[i].get("src") == "files"
                                       else "%s conflict stories in the last day") % format(news[i]["day"], ",") + ", %s" % (
                    ("%.1f× normal" % r) if r >= 1.3 else ("about normal" if r > 0.77 else "below normal"))})
    if trends.get(i):
        why.append({"k": "trends", "t": "Trending searches: " + " · ".join("“%s” (%s)" % (t["q"], t["geo"]) for t in trends[i][:3]),
                    "u": "https://trends.google.com/trending?geo=" + trends[i][0]["geo"]})
    if radar[i]:
        why.append({"k": "radar", "t": "%d of our latest Conflict Radar headlines: “%s”" % (len(radar[i]), radar[i][0]["title"]), "u": radar[i][0].get("url")})
    if mk[i]["big"]:
        b = mk[i]["big"]
        why.append({"k": "markets", "t": "Market move toward conflict: “%s” %+.0f¢ in 24 h (%s)" % (b["title"], b["move"],
                    {"alpha": "Alpha Arcade", "polymarket": "Polymarket", "kalshi": "Kalshi"}[b["site"]]), "u": b.get("url")})
    if mk[i].get("calm"):                                    # Dec 8: shown, not scored
        b = mk[i]["calm"]
        why.append({"k": "calm", "t": "Calming move (not counted): “%s” %+.0f¢ in 24 h (%s)" % (b["title"], b["move"],
                    {"alpha": "Alpha Arcade", "polymarket": "Polymarket", "kalshi": "Kalshi"}[b["site"]]), "u": b.get("url")})
    for n in h["choke"]:
        lv = live.get(n)
        if n == "Panama Canal" and lv and lv.get("now") and lv.get("normal") is not None and NOW - (lv.get("at") or 0) <= 2 * 3600:   # Dec 3: aisstream only covers Panama well
            why.append({"k": "ships", "t": "Live: %d ships in the %s right now (normally ~%d)" % (lv["now"], n, lv["normal"])})
        if n == "Strait of Hormuz" and hzn.get("waiting") and NOW - (hzn.get("at") or 0) <= 3 * 3600:
            l24 = hzn.get("last24") or {}
            why.append({"k": "ships", "t": "Live (hormuz.now): %s crossings in the last 24 h; ships waiting: %s in the Gulf, %s in the Gulf of Oman"
                        % (l24.get("total"), hzn["waiting"].get("gulf"), hzn["waiting"].get("oman")), "u": "https://hormuz.now/"})
        if n in choke:
            ch = choke[n]
            why.append({"k": "ships", "t": "%s: %s ships/day (7-day avg) vs %s normal, data through %s" % (
                n, ch["ma7"], ch["normal90"], datetime.strptime(ch["latest"], "%Y-%m-%d").strftime("%b %-d")), "u": "https://portwatch.imf.org/"})
    for k, v in (xs.get(i) or {}).items():
        why.append({"k": k, "t": v["t"], "u": v.get("url")})
    if "oil" in c:
        why.append({"k": "oil", "t": "Oil %+.1f%% today (Brent $%s)" % (oilchg, qv("brent"))})
    if lift_fear:
        why.append({"k": "fear", "t": "Fear gauge %d/100 (VIX %s, gold %+.1f%%%s): +%d" % (macro["fear"], vix, qv("gold", "change") or 0,
                    (", gasoline futures %+.1f¢ in 5 days" % macro["gasoline"]["chg5d"]) if macro.get("gasoline") else "", lift_fear)})
    for r in dates[i][:2]:
        when = "today" if r["days"] == 0 else ("in %d day%s" % (r["days"], "s" * (r["days"] != 1)) if r["days"] > 0 else "%d day%s ago" % (-r["days"], "s" * (r["days"] != -1)))
        why.append({"k": "date", "t": {"anniversary": "Anniversary: ", "scheduled": "Scheduled: ", "black swan": "Black swan on this date: "}[r["kind"]] + "%s, %s" % (r["what"], when)})
    # Nov 27 (owner): escalation must be earned. Signals "clearly up" = at least half-way to 3x their own normal.
    strong = sorted([k for k, u in us.items() if u >= 0.5 and k != "oil" and not (k == "airspace" and learn)
                     # Dec 19 (owner, recalibration): Dec 13-19, 10-18% of all readings had flights "clearly up" with no news behind
                     # them (most of the flight agreements). An unbacked spike still adds heat (at half) but can't be one of the 2/3.
                     and not (k == "flights" and "half" in str(flights[i].get("check")))], key=lambda k: -us[k])   # oil is world-wide, not this region's own signal
    if "odds" in strong and "markets" in strong:               # Dec 25: both read prediction markets = one signal, not two
        strong.remove(min(("odds", "markets"), key=lambda k: us[k]))
    raw_score, gate = score, None
    if len(strong) < 3 and score >= 75:
        score, gate = 74, "HOT needs 3 signals clearly above normal"
    if len(strong) < 2 and score >= 50:
        score, gate = 49, "ELEVATED needs 2 signals clearly above normal"
    raw = sum(score >= t for t in TH) - 1
    p = PREVH.get(i) or {}
    shown_prev = RANK.index(p["level"]) if p.get("level") in RANK else raw
    raw_prev = p.get("raw_level", shown_prev)
    note = None
    if raw > shown_prev:                                   # going up: the higher level has to show twice in a row
        shown = min(raw, raw_prev) if raw_prev > shown_prev else shown_prev
        if shown < raw:
            note = "Rising toward %s: confirms if it holds on the next update" % RANK[raw]
    elif raw < shown_prev:                                 # coming down: one step at a time, with a 5-point buffer
        shown = shown_prev - 1 if score < TH[shown_prev] - 5 else shown_prev
        if shown > raw:
            note = "Cooling: holding at %s until the score clears the buffer" % RANK[shown]
    else:
        shown = raw
    shown = min(shown, 1 if len(strong) < 2 else 2 if len(strong) < 3 else 3)   # the 2/3-signal rule always wins
    # Dec 25 (owner): traders pricing a 15%+ chance of new military action within 45 days is not calm, however quiet the day.
    od_ = (xs.get(i) or {}).get("odds")
    if od_ and od_["v"] >= 15 and shown == 0:
        shown = 1
        why.append({"k": "gate", "t": "Kept at ACTIVE: strike odds are 15¢ or higher"})
    score = max(TH[shown], min(score, (TH[shown + 1] - 1) if shown < 3 else 100))   # number stays inside its label's band
    lvl = RANK[shown]
    names = {"odds": "strike odds", "station": "planes on station", "landed": "landings", "flights": "military flights", "news": "news", "trends": "searches", "radar": "Conflict Radar", "markets": "market moves", "ships": "shipping", "oil": "oil", "airspace": "airspace", "fires": "satellite fires", "advisory": "travel advisories", "netout": "internet outages", "wiki": "Wikipedia readers"}
    if gate and shown == raw:
        why.append({"k": "gate", "t": "Held below %s: %s (now: %s)" % ("HOT" if "HOT" in gate else "ELEVATED", gate,
                    ", ".join(names[k] for k in strong) or "none")})
    if note:
        why.append({"k": "gate", "t": note})
    first = min([t for t, v in hist["obs"].get(i + ":flights", [])] or [NOW])
    bdays = int((NOW - first) / 86400)
    if bdays < 14:
        why.append({"k": "base", "t": "Baselines still building: %d of 14 days of history" % bdays})
    hot.append({"id": i, "name": h["name"], "lat": h["lat"], "lon": h["lon"], "score": score, "level": lvl, "parts": parts,
                "raw_score": raw_score, "raw_level": raw, "strong": strong, "baseline_days": bdays,
                "why": why, "calibrating": calib, "markets": mk[i], "flights": f, "sky": sky.get(i), "news": news.get(i), "trends": trends.get(i) or [],
                "radar": radar[i][:3], "dates": dates[i], "lift": {"fear": lift_fear, "date": lift_date},
                "radar_n": len(radar[i]), "oil_w": h["oil"], "choke": h["choke"],   # Dec 1 (owner): for the plain-English bar notes
                "local": gd_local.get(i) or []})            # Nov 29 (owner): local press reports from GDELT's files
hot.sort(key=lambda x: -x["score"])

# Nov 29 (owner): which way each hotspot is moving. The score is saved every run (score:<id>, 35 days); the page shows the
# change since about a day and a week ago plus a 7-day line. The first days come from warroom_score_seed.json (scores rebuilt
# from warroom.json's history), used once while a hotspot has no saved scores of its own.
try:
    seed = load("warroom_score_seed.json", {}).get("score") or {}
except Exception:
    seed = {}
for h_ in hot:
    key = "score:" + h_["id"]
    if key not in hist["obs"] and seed.get(h_["id"]):
        hist["obs"][key] = [[int(t), v] for t, v in seed[h_["id"]] if NOW - t < 35 * 86400]
    remember(key, h_["score"])
    s_ = hist["obs"][key]
    def ago(hours, s_=s_):                           # the score about `hours` ago (the newest reading at least that old, within 12 h of it)
        old = [(t, v) for t, v in s_ if NOW - t >= hours * 3600]
        return old[-1][1] if old and NOW - old[-1][0] < (hours + 12) * 3600 else None
    d1, d7, d6h = ago(24), ago(24 * 6.5), ago(6)
    day = {}
    for t, v in s_:
        if NOW - t <= 7 * 86400:
            day.setdefault(int((NOW - t) // 86400), []).append(v)   # each day's average, oldest day first
    h_["trend"] = {"d1": None if d1 is None else h_["score"] - d1, "d7": None if d7 is None else h_["score"] - d7,
                   "h6": None if d6h is None else h_["score"] - d6h,      # Dec 19 (owner): "heating in the last 6 h" before the day catches up
                   "spark": [round(sum(day[k]) / len(day[k])) for k in sorted(day, reverse=True)], "since": int(min(t for t, v in s_))}
print("WR trend:", [(h_["id"], h_["trend"]["h6"], h_["trend"]["d1"], h_["trend"]["d7"]) for h_ in hot])
# Dec 19 (owner): context, not scored. ISW's daily assessments (free to read) for the areas it covers.
ISW = {"ukraine": ("Russia & Ukraine", "https://understandingwar.org/analysis/russia-ukraine/"),
       "levant": ("Middle East", "https://understandingwar.org/analysis/middle-east/"),
       "gulf": ("Middle East (Iran Update)", "https://understandingwar.org/analysis/middle-east/"),
       "redsea": ("Middle East", "https://understandingwar.org/analysis/middle-east/"),
       "taiwan": ("China & Taiwan", "https://understandingwar.org/analysis/china-taiwan/")}
for h_ in hot:
    if h_["id"] in ISW:
        h_["context"] = {"name": "Institute for the Study of War: " + ISW[h_["id"]][0], "url": ISW[h_["id"]][1]}

# ---------------------------------------------------------------- 9. emerging dots: signals converging outside the hotspots
def in_hotspot(lat, lon):
    return any(b[0] <= lat <= b[1] and b[2] <= lon <= b[3] for h in HOTSPOTS for b in h["boxes"])
cells = {}
for a in ac:                                            # military aircraft in 5° squares outside the hotspots
    if not in_hotspot(a["lat"], a["lon"]):
        k = (int(a["lat"] // 5), int(a["lon"] // 5))
        cells[k] = cells.get(k, 0) + 1 + 2 * (a.get("t") in NOTABLE)
air = {}
for (cy, cx), v in cells.items():
    key = "cell:%d:%d" % (cy, cx)
    u = unusual(v, normal(key), floor=2)
    remember(key, v)
    if u and v >= 4:
        lat, lon = cy * 5 + 2.5, cx * 5 + 2.5
        near = min(PLACES, key=lambda p: (p[1] - lat) ** 2 + (p[2] - lon) ** 2)
        if (near[1] - lat) ** 2 + (near[2] - lon) ** 2 <= 100:
            air[near[0]] = max(air.get(near[0], 0), u)
em_trends = prev.get("em_trends") or {}
if SLOW and "per" in dir():
    em_trends = {}
    for p_ in PLACES:
        em_trends[p_[0]] = [{"geo": g, "q": t} for g in ("US", "GB") for t, nt in per.get(g, [])
                            # Dec 2 (owner): same rule as the hotspots since Dec 1, the search ITSELF must name the place
                            # (a "selena grande" search whose articles mentioned a Thailand v Cambodia football match counted)
                            if matches(t, p_[3]) and not matches(t, IGNORE) and is_conflict(t + " " + nt)
                            and not peace_only(t) and not is_sport(t + " " + nt)][:3]
emerging = []
for name, lat, lon, terms in PLACES:
    if matches(name, IGNORE):
        continue
    rad = [c for c in radar_items if matches(c.get("title"), terms) and not matches(c.get("title"), IGNORE)]
    mks = [x for x in movers if matches(x.get("title"), terms) and abs(x.get("change") or 0) >= 5 and x.get("site") in ("polymarket", "kalshi")]
    mks += [{"site": "alpha", "title": m["title"], "change": alpha_move(m.get("id"))[0] or 0, "url": "https://www.alphaarcade.com/market/" + (m.get("slug") or "")}
            for m in alpha if not m.get("hidden") and matches(m.get("title"), terms)]
    mks = [x for x in mks if abs(x.get("change") or 0) >= 5] + [x for x in mks if abs(x.get("change") or 0) < 5 and x.get("site") == "alpha"]
    tr = em_trends.get(name) or []
    parts = {"radar": min(1, len(rad) / 3), "markets": min(1, max([escalation({"title": x.get("title"), "move": x.get("change")}) for x in mks] + [0]) / 15),
             "trends": min(1, len(tr) / 2), "flights": air.get(name, 0)}
    kinds = [k for k, v in parts.items() if v > 0]
    score = round(100 * sum(parts.values()) / 2.5)
    if not any(war_areas.GEO.search(x.get("title") or "") and not war_areas.BAD.search(x.get("title") or "") for x in mks):
        continue                                         # Dec 27: no open market about it, no dot
    if len(kinds) < 2 or score < 20:                     # a dot needs at least two independent signals agreeing
        continue
    why = []
    if rad:
        why.append({"k": "radar", "t": "%d Conflict Radar headline%s: “%s”" % (len(rad), "s" * (len(rad) > 1), rad[0]["title"]), "u": rad[0].get("url")})
    if air.get(name):
        why.append({"k": "flights", "t": "Unusual military air activity nearby", "u": "https://globe.adsb.lol/?lat=%s&lon=%s&zoom=5&mil=1" % (lat, lon)})
    if tr:
        why.append({"k": "trends", "t": "Trending searches: " + " · ".join("“%s” (%s)" % (t["q"], t["geo"]) for t in tr), "u": "https://trends.google.com/trending?geo=" + tr[0]["geo"]})
    big = max(mks, key=lambda x: abs(x.get("change") or 0), default=None)
    if big and abs(big.get("change") or 0) >= 5:
        why.append({"k": "markets", "t": "Market move: “%s” %+.0f¢" % (big["title"], big["change"]), "u": big.get("url")})
    emerging.append({"id": "em-" + re.sub(r"\W+", "-", name.lower()), "name": name, "lat": lat, "lon": lon, "score": min(100, score),
                     "level": "EMERGING", "parts": {k: round(100 * v) for k, v in parts.items()}, "why": why,
                     "markets": [{"site": x["site"], "title": x["title"], "url": x.get("url"), "move": round(x.get("change") or 0, 1)} for x in mks[:5]]})
    remember("em:" + name, score)
emerging.sort(key=lambda x: -x["score"])
print("WR emerging:", [(x["name"], x["score"]) for x in emerging])

# Dec 27: areas without an open market stay off the page ("watch": their level and score, so they carry on where they were)
_show = {h["id"] for h in HOTSPOTS if h["mk"]}
watch = [{k: h_.get(k) for k in ("id", "name", "score", "level", "raw_level", "strong")} for h_ in hot if h_["id"] not in _show]
hot = [h_ for h_ in hot if h_["id"] in _show]
print("WR watched, no market:", [(x["name"], x["score"], x["level"]) for x in watch])
hist["state"] = {"gd_state": gd_state, "xs_state": xs_state, "news_raw": news, "trends_raw": trends, "em_trends": em_trends}
try:                                                     # Dec 3 (owner): Intel Hub BONDS tab (never fails the job)
    import bonds
    bonds_out = bonds.build(prev.get("bonds"))
except Exception as err:
    print("  Bonds failed:", err)
    bonds_out = prev.get("bonds")
first = prev.get("first")
try:                                                     # Jan 1 (owner): "What moved first" timelines (first_moves.py)
    import first_moves
    fst = hist.get("first") or load("first_moves_seed.json", {})
    hist["first"] = first_moves.step(fst, NOW, hot)
    first = first_moves.summary(hist["first"], NOW)
    first["now"] = first_moves.moving_now(hist["first"], NOW, [h for h in HOTSPOTS if h["mk"]], (load("movers.json", {}) or {}).get("movers") or [], war_areas.about)
    print("WR what moved first:", {k: v for k, v in first.items() if k != "events"})
except Exception as err:
    print("  What moved first failed:", err)
try:                                                     # Jan 1 (owner): early signals and the Signal Grade, collecting only (early.py). Never shown, never scored
    import early
    hist["early"] = early.run(hist.get("early") or {}, NOW, hot, (hist.get("first") or {}).get("ep") or {}, {h["id"] for h in HOTSPOTS if h["mk"]}, hist.get("jam"))
except Exception as err:
    print("  Early signals failed:", err)
SHOW_GRADES = False                                      # Jan 2 (owner previewed it): True = "What moved first" with Signal Grades on the Intel Hub
SHOW_FIRST = False                                       # Jan 1 (owner): "hold it until we get more data". True = the page gets "What moved first"
out = {"first": first if SHOW_FIRST or SHOW_GRADES else None, "grades": (hist.get("early") or {}).get("page") if SHOW_GRADES else None, "updated": datetime.fromtimestamp(NOW, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
       "slow_at": NOW if SLOW else prev.get("slow_at"),
       "hotspots": hot, "chokepoints": choke, "ship_feed": ship_feed, "live_ships": live, "hormuz_markets": hormuz_mkts, "ship_markets": ship_mkts, "usdc": usdc, "macro": macro, "this_week": this_week, "emerging": emerging, "watch": watch,
       "bonds": bonds_out, "hormuz_now": hzn, "aircraft": len(ac),
       "sources": "Military aircraft, planes on station, landings and GPS trouble: adsb.lol (open data, ODbL) · News and local press: GDELT Project (event files) · Searches: Google Trends · "
                  "Shipping: IMF PortWatch" + (" (Hormuz latest day via straits.live)" if (choke.get("Strait of Hormuz") or {}).get("via") else "") + "; live Hormuz: hormuz.now (CC BY 4.0) · Fires: NASA FIRMS · Travel advisories: US State Dept · Internet outages: IODA (Georgia Tech) · Readers: Wikimedia pageviews · Oil, VIX, gold, gasoline futures: Yahoo Finance (delayed) · USDC: Algorand blockchain · Markets: Alpha Arcade, Polymarket, Kalshi"}
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
json.dump(hist, open(HIST, "w"), separators=(",", ":"))
print("WR heat:", [(x["id"], x["score"], x["level"]) for x in hot])
try:                                                     # Dec 27 (owner): regional maps (war_pts.json)
    import war_pts
    war_pts.save(NOW, HOTSPOTS, _show)
except Exception as err:
    print("  Map points failed:", err)
