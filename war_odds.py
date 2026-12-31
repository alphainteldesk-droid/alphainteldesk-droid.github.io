"""Dec 25, 2026 (owner): the odds of a strike, for the heat map. match_markets.py calls build() with the full Polymarket and
Kalshi lists it already holds; warroom.py matches the rows to its areas. The "market moves" signal only sees today's change;
this one sees how high the odds already are.

Counts only: a market about NEW military action (strike, clash, invasion, attack, airspace closure...), with a deadline 1 to
45 days away, real trading ($100K+ in the event) and a bid/ask no wider than 10 cents.
Left out: peace / ceasefire markets, "how many / which / who" questions, single-day markets ("... on December 26?": in an
ongoing war they sit near 90 every day) and Alpha Arcade prices (still thin: on Dec 25 its Iran invasion market read 25c
against 0.5c on Polymarket). Alpha's markets stay listed beside the area on the page.
"""
import json
import re

WAR = re.compile(r"(?i)\b(strikes?|military (?:action|clash|operation|conflict|engagement|intervention)|clash|invad\w*|invasion|"
                 r"ground (?:operation|offensive|troops|invasion)|attacks?|declares? war|at war|airspace clos\w*|closes? (?:its )?airspace|"
                 r"blockades?|bomb(?:s|ed|ing)?|missiles?)\b")
NOT = re.compile(r"(?i)\b(cease-?fire|truce|peace|deal|agreement|talks|summit|ends?|lift\w*|withdraw\w*|re-?open\w*|vote|election|"
                 r"heart|shark|labou?r|union|walkout|bowling|bitcoin|cyber\w*|how (?:many|high|much|long)|which|who|whom|where|what|when|mention\w*|say)\b"
                 r"|\bon\s*(?:\.\.\.|…)|\bon (?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w* \d")
DAYS, MIN_VOL, MAX_SPREAD = 45, 100000, 10


def ok_title(t):
    return bool(WAR.search(t or "")) and not NOT.search(t or "")


def ok_label(label, title):
    """A yes/no market or one deadline of a "by...?" ladder. "9 countries" or a place name is another question."""
    return label in ("Yes", title) or bool(re.search(r"(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\b|\b20\d\d\b", label or ""))


def build(sites, now, out="war_odds.json"):
    rows, areas = [], {}
    try:                                                   # Dec 27 (owner): which areas have an open market (war_areas.py): the rest stay off the map
        import war_areas
        try:
            cfg = json.load(open("warroom_config.json"))
        except Exception:
            cfg = {}
        areas = war_areas.markets(sites, now, cfg)
    except Exception as err:
        print("  Area markets failed:", err)
    for site in ("polymarket", "kalshi"):
        for e in sites.get(site) or []:
            t = e.get("title") or ""
            if not ok_title(t) or (e.get("volume") or 0) < MIN_VOL:
                continue
            for lab, p in (e.get("outcomes") or {}).items():
                end = (e.get("ends") or {}).get(lab) or e.get("end") or 0
                sp = (e.get("spr") or {}).get(lab)
                one = len(e["outcomes"]) == 1
                if p is None or not (now + 86400 <= end <= now + DAYS * 86400) or (sp is not None and sp > MAX_SPREAD):
                    continue
                if not one and not ok_label(lab, t):
                    continue
                rows.append({"site": site, "title": t, "label": "" if lab in ("Yes", t) or lab.rstrip("?") == t.rstrip("?") else lab, "price": p,
                             "end": round(end), "vol": round(e.get("volume") or 0), "url": e.get("url")})
    rows.sort(key=lambda r: -r["price"])
    json.dump({"at": now, "rows": rows, "areas": areas}, open(out, "w"), indent=1, ensure_ascii=False)
    print("War odds: %d markets kept" % len(rows), [(r["title"][:50], r["label"], r["price"]) for r in rows[:12]])
    print("Area markets:", {k: len(v) for k, v in areas.items()})
    return rows
