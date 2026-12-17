#!/usr/bin/env python3
"""Nov 28 (James): GPU PRICES tab in the Intel Hub -> gpu.json.

What traders expect each GPU's monthly average rental price to be, read from the "Above $X" ladders on
Alpha Arcade, Kalshi and Polymarket (the markets settle on the Ornn index). This is NOT the Ornn index:
Ornn's terms don't allow republishing it, so no Ornn data is read or stored here, only the markets' own prices.

How: each level's Yes price is the chance the month's average ends above that level. Where the chance crosses
50% is the market's best guess (the median); 75% and 25% give the likely range. Run by match_markets.py,
which already has every market from all three sites loaded.
"""
import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone

GPUS = ["H100", "H200", "B200", "B300", "GB200", "A100", "RTX 5090"]
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]
_GPU = re.compile(r"\b(GB200|[HB][123]00|A100|RTX\s?5090)\b", re.I)
_AVG = re.compile(r"\baverage\b.*\bprice\b|\bprice\b.*\baverage\b", re.I)          # monthly-average markets only
_MON = re.compile(r"\b(" + "|".join(MONTHS) + r")\b(?:\s+(20\d\d))?", re.I)
_LEVEL = re.compile(r"\$?\s*(\d+(?:\.\d+)?)")
_UP = re.compile(r"\b(above|over|more than|higher than|at least|or (?:more|higher|above))\b|≥|↑|\+|>", re.I)
_DOWN = re.compile(r"\b(below|under|less than|lower than|at most|or (?:less|lower|below))\b|≤|↓|<", re.I)
MAX_SPREAD = 15          # Nov 28: a level whose buy/sell offers are further apart than this isn't really trading
MIN_VOL = {"alpha": 50, "kalshi": 200, "polymarket": 200}     # below this a site's guess is shown as "thin"
HIST_DAYS = 45
COARSE = 3               # Dec 17 (James): a ladder with this many levels or fewer gives only a rough best guess (Alpha lists 3)

# Dec 17 (James): live rental listings from Vast.ai's public pricing feed (hourly). Its license: "Free for display and
# citation with attribution. Bulk collection, redistribution, or use in any index, benchmark, or derivative product
# requires a data license". So: show the feed's current numbers with credit, keep no history of our own.
VAST_URL = "https://storage.googleapis.com/vast-public-gpu-pricing/gpu-pricing-public.json"
VAST_KEYS = {"H100": ["h100 sxm", "h100 sxm5", "h100"], "H200": ["h200"], "B200": ["b200"], "B300": ["b300"],
             "GB200": ["gb200"], "A100": ["a100 sxm4", "a100 sxm"], "RTX 5090": ["rtx 5090"]}


def gpu_of(title):
    m = _GPU.search(title or "")
    if not m:
        return None
    g = re.sub(r"\s+", "", m.group(1).upper())
    return "RTX 5090" if g.startswith("RTX") else g


def month_of(title, end_ts):
    """'2026-12' for '... in December 2026' / '... in December' (year from the close date: settles soon after)."""
    m = _MON.search(title or "")
    if not m:
        return None
    mo = MONTHS.index(m.group(1).lower()) + 1
    if m.group(2):
        return "%s-%02d" % (m.group(2), mo)
    if not end_ts:
        return None
    end = datetime.fromtimestamp(end_ts, timezone.utc)
    y = end.year if mo <= end.month else end.year - 1
    return "%d-%02d" % (y, mo)


def ladder(outcomes):
    """[(level, chance above)] from 'Above $8.40': 83 style outcomes; None if it isn't a clean 'above' ladder."""
    pts = []
    for label, p in (outcomes or {}).items():
        if p is None:
            continue
        lv = _LEVEL.search(label or "")
        if not lv or _DOWN.search(label) or not _UP.search(label):
            continue
        pts.append((float(lv.group(1)), max(0.0, min(100.0, float(p))) / 100))
    pts.sort()
    if len(pts) < 2:
        return None
    out, lo = [], 1.0                                   # a higher level can't be MORE likely: smooth any wobble
    for lvl, p in pts:
        lo = min(lo, p)
        out.append((lvl, lo))
    return out


def crossing(pts, q):
    """Price where the chance of 'above' falls to q (linear between levels); (value, 'below'/'above'/'')."""
    if pts[0][1] < q:
        return pts[0][0], "below"                       # even the lowest level is less likely than q
    for (l1, p1), (l2, p2) in zip(pts, pts[1:]):
        if p1 >= q >= p2:
            return (l1 if p1 == p2 else l1 + (p1 - q) / (p1 - p2) * (l2 - l1)), ""
    return pts[-1][0], "above"                          # even the highest level is more likely than q


def vast(now):
    """Current Vast.ai asking prices per GPU, or None. Display only (feed's own numbers, credited)."""
    try:
        req = urllib.request.Request(VAST_URL, headers={"User-Agent": "alphainteldesk.com"})
        f = json.load(urllib.request.urlopen(req, timeout=25))
    except Exception as err:
        print("GPU Vast feed failed:", str(err)[:120])
        return None
    gp, out, miss = f.get("gpus") or {}, {}, []
    for g, keys in VAST_KEYS.items():
        k = next((k for k in keys if k in gp), None)
        cur = (gp.get(k) or {}).get("current") or {}
        if not k or cur.get("median") is None:
            miss.append(g)
            continue
        d = {x.get("date"): x.get("median") for x in gp[k].get("daily") or [] if x.get("median") is not None}
        ago = (now - timedelta(days=30)).strftime("%Y-%m-%d")
        old = min(d, key=lambda x: abs((datetime.strptime(x, "%Y-%m-%d") - datetime.strptime(ago, "%Y-%m-%d")).days)) if d else None
        out[g] = {"name": gp[k].get("name") or k.upper(), "median": cur.get("median"), "min": cur.get("min"),
                  "offers": cur.get("available"), "ago": old, "median_ago": d.get(old) if old else None,
                  "url": "https://vast.ai/pricing/gpu/" + (gp[k].get("slug") or "")}
    print("GPU Vast feed: %s (updated %s)%s" % (" ".join("%s $%.2f" % (g, v["median"]) for g, v in out.items()),
          f.get("updated"), " | not in feed: " + ", ".join(miss) if miss else ""))
    if not out:
        return None
    return {"updated": f.get("updated"), "license": f.get("license"), "gpus": out}


def build(alpha, sites, now=None, path="gpu.json"):
    now = now or datetime.now(timezone.utc)
    rows = []
    pools = [("alpha", alpha)] + [(k, v) for k, v in sites.items()]
    for site, evs in pools:
        for e in evs:
            t = e.get("title") or ""
            g = gpu_of(t)
            if not g or not _AVG.search(t):
                continue                                  # end-of-month brackets and "hit" markets ask other questions
            mo = month_of(t, e.get("end"))
            outs = e.get("outcomes") or {}
            spr = e.get("spr")
            if isinstance(spr, dict):                     # Kalshi: drop levels with no real two-sided market (1c bid / 99c ask
                outs = {k: v for k, v in outs.items()     # reads as a fake 50c); a level with no bid or ask at all is dropped too
                        if spr.get(k) is not None and spr[k] <= MAX_SPREAD}
                if len(outs) < 4:
                    continue
            pts = ladder(outs)
            if not mo or not pts:
                continue
            mid, flag = crossing(pts, 0.5)
            lo, _ = crossing(pts, 0.75)
            hi, _ = crossing(pts, 0.25)
            gap = next((l2 - l1 for (l1, p1), (l2, p2) in zip(pts, pts[1:]) if p1 >= 0.5 >= p2), 0)
            wide = mid and gap / mid > 0.2                # Nov 28: best guess sits in a wide jump between levels = rough
            vol = max(float(e.get("volume") or 0), float(e.get("volume24h") or 0))   # Alpha often reports 0 total
            rows.append({"gpu": g, "month": mo, "site": site, "mid": round(mid, 2), "edge": flag,
                         "lo": round(lo, 2), "hi": round(hi, 2), "levels": [[l, round(p * 100, 1)] for l, p in pts],
                         "vol": round(vol), "thin": vol < MIN_VOL.get(site, 200) or bool(wide),
                         "coarse": len(pts) <= COARSE,
                         "url": e.get("url"), "title": t,
                         "close": datetime.fromtimestamp(e["end"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if e.get("end") else None})
    best = {}                                             # one row per site, GPU and month (the busiest)
    for r in rows:
        k = (r["gpu"], r["month"], r["site"])
        if k not in best or r["vol"] > best[k]["vol"]:
            best[k] = r
    rows = sorted(best.values(), key=lambda r: (GPUS.index(r["gpu"]) if r["gpu"] in GPUS else 99, r["month"], r["site"]))
    this_month = now.strftime("%Y-%m")
    rows = [r for r in rows if r["month"] >= this_month]

    try:
        hist = json.load(open(path)).get("hist", {})
    except Exception:
        hist = {}
    day = now.strftime("%Y-%m-%d")
    for r in rows:                                        # one reading a day per GPU / month / site, for the trend line
        if r["edge"] or r["thin"]:
            continue
        h = hist.setdefault("%s|%s|%s" % (r["gpu"], r["month"], r["site"]), [])
        if h and h[-1][0] == day:
            h[-1] = [day, r["mid"]]
        else:
            h.append([day, r["mid"]])
    for k in list(hist):
        hist[k] = hist[k][-HIST_DAYS:]
        mo = k.split("|")[1]
        if mo < this_month:
            del hist[k]
    vx = vast(now)
    if vx is None:                                        # feed down: keep the last good reading for up to a day
        try:
            old = json.load(open(path)).get("vast")
            if old and old.get("updated") and now - datetime.strptime(old["updated"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) < timedelta(hours=24):
                vx = old
        except Exception:
            pass
    json.dump({"updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "rows": rows, "hist": hist, "vast": vx,
               "note": "Market-implied monthly average (what traders expect), from each site's 'Above $X' odds. "
                       "Not the Ornn index."}, open(path, "w"), separators=(",", ":"))
    from collections import Counter
    print("GPU prices: %d monthly markets %s | %s" % (len(rows), dict(Counter(r["site"] for r in rows)),
          " ".join("%s %s %s $%.2f%s" % (r["gpu"], r["month"], r["site"][0].upper(), r["mid"],
                                          "(" + r["edge"] + ")" if r["edge"] else "") for r in rows[:12])))
    return rows
