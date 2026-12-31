#!/usr/bin/env python3
"""Dec 23 (owner): MOVIES box in the Intel Hub -> movies.json.

What traders expect, read only from the markets' own prices: Rotten Tomatoes scores and weekend box office.
No Rotten Tomatoes data is read or stored (its terms: personal, non-commercial use only).

Scores: each level's Yes price is the chance the score lands at that level or higher. Where it crosses 50% is the best
guess, 75% and 25% the likely range. Kalshi's "Above 70" means 71 or more, Polymarket's "70+" means 70 or more.
Box office: the bracket traders think most likely.
Whatever markets are open show up by themselves. Run by match_markets.py after matches.json is written.
"""
import json
import re
from datetime import datetime, timezone

TOP = 10
MAX_SPREAD = 15
MIN_VOL = {"alpha": 50, "kalshi": 200, "polymarket": 200}
_RT = re.compile(r"^(.*?)[\s:·\-–]*\bRotten Tomatoes\s+score\b", re.I)
_BO = re.compile(r"^(.*?)[\s:·\-–\"”]*\s(?:\d-day\s+)?(opening weekend|\d+(?:st|nd|rd|th) weekend)\s+box office\b", re.I)
_N = r"\$?\s*(\d+(?:\.\d+)?)\s*([mb])?"


_READ = re.compile(r"\bon ([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}), (20\d\d) at 10:00 AM E[SD]?T")


def read_day(rules):
    """Dec 23: the day the score is read, from the rules ('on Jan 11, 2027 at 10:00 AM ET'). Kalshi's own expiry stamp can be weeks early."""
    m = _READ.search(rules or "")
    if not m:
        return None
    try:
        d = datetime.strptime(" ".join(m.groups()), "%b %d %Y")
    except ValueError:
        return None
    from zoneinfo import ZoneInfo
    return d.replace(hour=10, tzinfo=ZoneInfo("America/New_York")).timestamp()


def film(name):
    return re.sub(r"\s+", " ", name.strip().strip("\"“”'‘’ :·").strip())


def key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def usable(e, whole=False):
    """{label: chance}: levels with real two-sided prices; one-sided only when nearly certain (95+ / 5-)."""
    spr, out = e.get("spr") or {}, {}
    for k, p in (e.get("outcomes") or {}).items():
        if p is None:
            continue
        s = spr.get(k)
        if (s is not None and s <= MAX_SPREAD) or (s is None and (p >= 95 or p <= 5)):
            out[k] = max(0.0, min(100.0, float(p)))
    return out


def score_levels(outs):
    """[(lowest score that pays, chance)], levels rising; None if the labels aren't a score ladder."""
    pts = {}
    for lab, p in outs.items():
        t = lab.replace("%", "").strip()
        m = re.fullmatch(r"(?:above|over|more than)\s+(\d+)", t, re.I)
        if m:
            pts[int(m[1]) + 1] = p
            continue
        m = re.fullmatch(r"(\d+)\s*(?:\++|or (?:more|higher|above))", t, re.I) or re.fullmatch(r"at least\s+(\d+)", t, re.I)
        if m:
            pts[int(m[1])] = p
    out = sorted((l, p / 100) for l, p in pts.items() if 0 <= l <= 101)
    return out if len(out) >= 2 else None


def crossing(pts, q):
    """Score where the chance falls to q; (score, 'below' / 'above' / '')."""
    if pts[0][1] < q:
        return pts[0][0], "below"
    for (l1, p1), (l2, p2) in zip(pts, pts[1:]):
        if p1 >= q >= p2:
            return (l1 if p1 == p2 else l1 + (p1 - q) / (p1 - p2) * (l2 - l1)), ""
    return pts[-1][0], "above"


def money(v):
    return "$%gB" % (v / 1000) if v >= 1000 else "$%gM" % v


def bracket(lab):
    """'16m-20m' -> (16, 20), '<16m' -> (None, 16), '$130M+' -> (130, None), in $ millions; None if it isn't one."""
    t = lab.replace(",", "").strip().lower()
    mul = lambda n, u: float(n) * (1000 if u == "b" else 1)
    m = re.fullmatch(_N + r"\s*[-–—]\s*" + _N, t)
    if m and (m[2] or m[4]):
        return mul(m[1], m[2] or m[4]), mul(m[3], m[4] or m[2])
    m = re.fullmatch(r"(?:<|under|less than|below)\s*" + _N, t)
    if m and m[2]:
        return None, mul(m[1], m[2])
    m = re.fullmatch(r"(?:>|≥|over|above|more than|at least)\s*" + _N, t) or re.fullmatch(_N + r"\s*(?:\++|or more)", t)
    if m and m[2]:
        return mul(m[1], m[2]), None
    return None


def pick_bracket(outs):
    """(text, chance) traders lean to. Separate brackets: the likeliest. '$X or more' ladder: the highest one still at 50%+."""
    br = [(bracket(k), p) for k, p in outs.items()]
    br = [(b, p) for b, p in br if b]
    if len(br) < 2:
        return None
    txt = lambda b: "Under " + money(b[1]) if b[0] is None else money(b[0]) + " or more" if b[1] is None else money(b[0]) + "–" + money(b[1])
    if all(b[1] is None for b, _ in br):
        yes = [x for x in br if x[1] >= 50]
        if not yes:
            lo = min(br, key=lambda x: x[0][0])
            return "Under " + money(lo[0][0]), round(100 - lo[1], 1)
        b, p = max(yes, key=lambda x: x[0][0])
        return txt(b), p
    b, p = max(br, key=lambda x: x[1])
    return txt(b), p


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if t else None


def history(prev, films, now):
    """One forecast a day per film (Kalshi's, else the busiest site's): {key: {film, ev, close, pts: [[day, score]]}}"""
    h, day = {k: v for k, v in (prev.get("hist") or {}).items()}, now.strftime("%Y-%m-%d")
    for k, f in films.items():
        s = "kalshi" if "kalshi" in f["sites"] else max(f["sites"], key=lambda x: f["sites"][x]["vol"])
        r = f["sites"][s]
        if r["edge"] or r["thin"]:
            continue
        x = h.setdefault(k, {"film": f["film"], "site": s, "pts": []})
        if x["site"] != s:
            continue
        x["close"], x["ev"] = f["close"], r.get("ev") or x.get("ev")
        x["pts"] = ([p for p in x["pts"] if p[0] != day] + [[day, r["mid"]]])[-60:]
        old = [p for p in x["pts"] if (now - datetime.strptime(p[0], "%Y-%m-%d").replace(tzinfo=timezone.utc)).days >= 1][-7:]
        if old:
            f["was"], f["was_day"] = old[0][1], old[0][0]     # up to a week back
    return h


def results(prev, hist, now, get):
    """Settled films: what traders expected about two days before, next to the score Kalshi settled on."""
    res = list(prev.get("results") or [])
    done = {r["ev"] for r in res}
    for k in list(hist):
        x = hist[k]
        cl = datetime.strptime(x["close"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) if x.get("close") else None
        if not cl or cl > now:
            continue
        if (now - cl).days > 10 or x.get("site") != "kalshi" or not x.get("ev") or x["ev"] in done:
            del hist[k]
            continue
        try:
            ms = get("https://api.elections.kalshi.com/trade-api/v2/markets?limit=200&event_ticker=" + x["ev"]).get("markets") or []
        except Exception as err:
            print("Movies: result for %s failed: %s" % (x["film"], str(err)[:60]))
            continue
        val = final_score(ms)
        early = [p for p in x["pts"] if (cl - datetime.strptime(p[0], "%Y-%m-%d").replace(tzinfo=timezone.utc)).days >= 2]
        if val is None or not early:
            continue
        res.append({"ev": x["ev"], "film": x["film"], "exp": early[-1][1], "final": val, "close": x["close"]})
        del hist[k]
    return sorted(res, key=lambda r: r["close"])[-40:]


def final_score(ms):
    """The one whole score that fits every settled level ('Above 72' yes + 'Above 73' no = 73), or Kalshi's own value."""
    for m in ms:
        v = str(m.get("expiration_value") or "").replace("%", "").strip()
        if re.fullmatch(r"\d{1,3}(\.0+)?", v) and m.get("result") in ("yes", "no"):
            return round(float(v))
    lo, hi = 0, 100
    for m in ms:
        a = re.search(r"(\d+)", m.get("yes_sub_title") or "")
        if not a or m.get("result") not in ("yes", "no"):
            continue
        if m["result"] == "yes":
            lo = max(lo, int(a[1]) + 1)
        else:
            hi = min(hi, int(a[1]))
    return lo if lo == hi else None


def build(alpha, sites, now=None, path="movies.json", get=None):
    now = now or datetime.now(timezone.utc)
    try:
        prev = json.load(open(path, encoding="utf-8"))
    except Exception:
        prev = {}
    films, box = {}, {}
    for site, evs in [("alpha", alpha)] + list(sites.items()):
        for e in evs:
            t, url = e.get("title") or "", e.get("url") or ""
            end = max([x for x in (e.get("ends") or {}).values() if x] or [e.get("end") or 0])
            if _RT.match(t):
                end = read_day(e.get("rules")) or end
            if end and end < now.timestamp():
                continue
            v24, vol = float(e.get("volume24h") or 0), max(float(e.get("volume") or 0), float(e.get("volume24h") or 0))
            m = _RT.match(t)
            if m and film(m[1]) and "kxrttv" not in url.lower():          # films only, no TV premieres
                pts = score_levels(usable(e))
                if not pts:
                    continue
                wob = max(b[1] - a[1] for a, b in zip(pts, pts[1:]))      # a higher score can't be MORE likely
                lo_, sm = 1.0, []
                for l, p in pts:
                    lo_ = min(lo_, p)
                    sm.append((l, lo_))
                mid, edge = crossing(sm, .5)
                f = films.setdefault(key(film(m[1])), {"film": film(m[1]), "close": iso(end), "v24": 0, "sites": {}})
                old = f["sites"].get(site)
                if old and old["vol"] >= vol:
                    continue
                f["sites"][site] = {"mid": round(mid), "edge": edge, "lo": round(crossing(sm, .75)[0]), "hi": round(crossing(sm, .25)[0]),
                                    "close": iso(end), "vol": round(vol), "v24": round(v24), "url": url,
                                    "thin": vol < MIN_VOL.get(site, 200) or wob > .1,
                                    "ev": next(iter((e.get("book") or {}).values()), "").rsplit("-", 1)[0] if site == "kalshi" else None}
                continue
            m = _BO.match(t)
            if m and film(m[1]):
                pk = pick_bracket(usable(e))
                if not pk:
                    continue
                # Dec 27 (owner): a loosely priced favorite is left out by usable(), and a 1c leftover once showed as "most likely"
                if pk[1] < 15 or (not pk[0].endswith("or more") and max([p for p in (e.get("outcomes") or {}).values() if p is not None] or [0]) > pk[1] + 5 and len(e.get("outcomes") or {}) > 2 and not all((bracket(x) or (0, 1))[1] is None for x in e["outcomes"])):
                    continue
                k = (key(film(m[1])), m[2].lower(), site)
                if k not in box or vol > box[k]["vol"]:                   # same weekend listed twice: keep the busiest
                    box[k] = {"film": film(m[1]), "what": m[2].lower().capitalize(), "site": site, "pick": pk[0], "p": round(pk[1], 1),
                              "close": iso(end), "vol": round(vol), "v24": round(v24), "url": url, "thin": vol < MIN_VOL.get(site, 200)}
    for f in films.values():
        f["v24"] = sum(s["v24"] for s in f["sites"].values())
        f["close"] = min([s["close"] for s in f["sites"].values() if s["close"]] or [None], key=lambda x: x or "9")
    hist = history(prev, films, now)
    res = results(prev, hist, now, get) if get else list(prev.get("results") or [])
    scores = sorted(films.values(), key=lambda f: (-f["v24"], -sum(s["vol"] for s in f["sites"].values())))[:TOP]
    boxes = sorted(box.values(), key=lambda b: (-b["v24"], -b["vol"]))[:TOP]
    json.dump({"updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "scores": scores, "box": boxes, "hist": hist, "results": res,
               "note": "What traders expect, from each site's own prices. Not Rotten Tomatoes data."},
              open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("Movies: %d score markets, %d box office, %d results" % (len(scores), len(boxes), len(res)))
    return scores, boxes
