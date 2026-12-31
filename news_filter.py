"""Dec 27, 2026 (owner: "476 conflict events... seems high, they all do"): which news stories count as fighting in an area.

GDELT files one article as many records and tags crime, politics and film listings as "attacks". On Dec 26 Ukraine had 523 records from 179
articles. Now every number on the heat map is a count of different STORIES that pass all of this:
  1. the headline (read from the web address) is about armed conflict, not crime, courts, accidents, sport or a news round-up;
  2. it isn't about somewhere else: a Gaza story filed under Riyadh doesn't heat up the Gulf;
  3. it isn't set in the United States (Texas crime sat inside Mexico's box);
  4. the same headline carried by many papers counts once;
  5. no readable headline: it counts only when the record itself names an army, rebels or insurgents.
story() returns a short key for a story that counts, or None. Used for the last 24 hours AND for the normal, so the two compare."""
import hashlib
import re

import war_areas
import war_pts

# the places each core area covers beyond its search words (the added areas' own words are already complete)
MORE = {
    "gulf": "iraq, iraqi, iraqs, baghdad, kuwait, kuwaiti, saudi, riyadh, qatar, qatari, doha, emirates, uae, dubai, abu dhabi, oman, bahrain, kataib, kataeb, irans, kurdish, erbil",
    "levant": "palestinian, palestinians, beirut, rafah, khan yunis, jerusalem, tel aviv, golan, jenin, nablus, hebron, israels, lebanons, gazas, damascus",
    "redsea": "sanaa, hodeidah, aden, taiz, marib, jeddah, jazan, houthis, djibouti",
    "ukraine": "ukraines, ukrainians, russias, putins, moscow, kharkiv, kherson, odesa, odessa, zaporizhzhia, donetsk, pokrovsk, kramatorsk, belgorod, kursk, bryansk, poland, polish, finland, belarus, moldova, zelenskyy",
    "taiwan": "taiwans, china, chinese, chinas, beijing, philippine, philippines, manila, taipei, spratly, paracel, scarborough, pla",
    "korea": "korea, korean, koreas, seoul, kim",
    "southasia": "india, indian, indias, delhi, pakistans, islamabad, karachi, lahore, balochistan, peshawar, bannu, waziristan, reko diq, jammu, srinagar, manipur",
    "caribbean": "trinidad, tobago, panama, dominican, venezuelas, puerto rico, guyana, curacao, aruba",
    "cuba": "cubas, castro",
}
WAR = re.compile(r"(?i)\b(air ?strikes?|missiles?|drones?|troops|military|militar\w+|army|armys|navy|naval|warships?|warplanes?|fighter jets?|soldiers?|militants?|militias?|rebels?|insurgen\w*|terror\w*|jihadis?t?s?|"
                 r"cease-?fire|truce|shelling|shelled|artillery|bomb\w*|offensive|invasion|invades?|invading|war|wars|warfare|battle\w*|frontline|front line|hostages?|rockets?|ballistic|gunmen|siege|airspace|air raid|sirens|"
                 r"hezbollah\w*|hamas|houthis?|taliban|boko haram|iswap|al shabaab|rsf|idf|irgc|isis|islamic state|jnim|m23|armed groups?|armed forces|security forces|bandits|paramilitar\w*|junta|coup|border clash\w*|"
                 r"strikes?|struck|attacks?|attacked|raids?|clash\w*|fighting|blasts?|explosions?|casualties|incursion|intercepted|nuclear)\b")
# words that are always about armed forces: these stand even beside a crime word
HARD = re.compile(r"(?i)\b(air ?strikes?|missiles?|drones?|troops|army|navy|warships?|soldiers?|militants?|militias?|rebels?|insurgen\w*|cease-?fire|shelling|artillery|invasion|ballistic|hezbollah\w*|hamas|houthis?|taliban|boko haram|"
                  r"iswap|al shabaab|rsf|idf|irgc|islamic state|jnim|m23|bombing|suicide bomb\w*|gunmen|armed groups?)\b")
NOT = re.compile(r"(?i)\b(police|cops?|murder\w*|rap(?:e|ed|es|ist|ing)|sex\w*|abuse\w*|court|judge|trial|lawsuit|sentenced|convicted|suspects?|robber\w*|thief|theft|stabb\w*|knife\w*|husband|wife|lover|girlfriend|boyfriend|mother|teen\w*|"
                 r"shooting|shot dead|shooter|gym|hotel|elevator|car|bus|truck|train|vehicle|crash\w*|collision|fire(?:fighters?)|stampede|flood\w*|earthquake|storm|weather|heart attack|asthma|shark|dog|labou?r strike|workers strike|walkout|union|"
                 r"football|soccer|cricket|nba|nfl|coach|league|wrestling|movies?|films?|netflix|streaming|tv|season|episode|album|music|festival|concert|celebrity|doctors?|nurses?|hackers?|museum|school board|fort hood|firefighters|book lovers|recipe|travel|tourism|pension|nutrition|deals?|dollars|stocks?|"
                 r"tiktoker|influencer|drug raid|drug bust|election\w*|candidates?|bitcoin|crypto|genocide studies)\b")
ROUNDUP = re.compile(r"(?i)\b(news summary|top news|news of the day|week in review|year in review|in pictures|morning brief\w*|daily brief\w*|newsletter|what to know|quiz|world in 20\d\d|other mideast news|letters? to|horoscope|"
                     r"anniversary|years (?:ago|after|since|later)|history of|looking back|remember\w*|obituar\w*)\b")
ARMED = ("MIL", "REB", "INS", "SEP", "UAF")
_named, _heads = {}, {}


def where(head):
    """Ids of every area the headline names."""
    if head not in _named:
        _named[head] = {h["id"] for h in war_areas.CORE + war_areas.NEW if war_areas.names(head, h["terms"] + ", " + MORE.get(h["id"], "")) and not war_areas.names(head, h.get("exclude") or "")}
    return _named[head]


def about_war(head):
    if not WAR.search(head) or ROUNDUP.search(head):
        return False
    return not NOT.search(head) or bool(HARD.search(head))


def story(url, area, country="", types=()):
    if country == "US" or not url:
        return None
    if url not in _heads:
        _heads[url] = war_pts.headline(url)
    head = _heads[url]
    if not head:
        return hashlib.md5(url.encode()).hexdigest()[:8] if any(str(t)[:3] in ARMED for t in types) else None
    if not about_war(head):
        return None
    w = where(head)
    if w and area not in w:
        return None
    return hashlib.md5(re.sub(r"[^a-z]", "", head.lower())[:44].encode()).hexdigest()[:8]
