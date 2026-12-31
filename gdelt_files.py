"""Nov 29 (owner): the heat map's news signal from GDELT's raw files instead of its search API.

Why: GDELT's search API (api.gdeltproject.org) limits by server address, and GitHub's shared servers got "429 too many
requests" on almost every run from about Nov 27, so the news signal went stale. The same GDELT data is published as plain
files on data.gdeltproject.org every 15 minutes (no search API, no 429s):
  - gdeltv2/lastupdate.txt (+ lastupdate-translation.txt): the newest 15-minute event files, English and machine-translated
    from 65 languages (the translated stream = local-language press: the "on the ground" reports);
  - events/YYYYMMDD.export.CSV.zip: the daily event file, used for each area's normal (one day per run, backfill 21 days).

What we count: conflict events (CAMEO root 15 show of force, 18 assault, 19 fight, 20 mass violence) whose location falls
inside a hotspot's boxes. "day" = events in the last 24 h (scaled up while the first day of 15-minute files builds), "normal"
= the median daily count of the days before (broken days left out, same rule as before). No reading until 5 days of normal.

Also kept per hotspot: up to 8 recent local reports (where, what happened, the outlet, the link). Local = the translated
stream or an outlet based in the region. Known state-run outlets are labelled as state media and left out of the count (owner, Nov 29).
Public data only. Never raises: on any failure the old DOC-API reading stays in place.
"""
import csv
import io
import re
import time
import zipfile
from datetime import datetime, timedelta, timezone

try:                      # Dec 27 (owner): the towns behind the counts, for the regional maps
    import war_pts
except Exception:
    war_pts = None

import news_filter

BASE = "http://data.gdeltproject.org/"
CONFLICT = {"15": "Show of military force", "18": "Assault / attack", "19": "Fighting", "20": "Mass violence"}
MAX_FILES = 6            # 15-minute files per stream per run (a run every ~20 min needs 1-2)
BACKFILL_DAYS = 21
MIN_DAYS = 5

# outlets based in each region (country web endings + well-known local outlets on .com)
LOCAL = {
    "gulf": ("ir", "ae", "sa", "om", "qa", "kw", "bh", "iq", "iranintl.com", "thenationalnews.com", "arabnews.com", "gulfnews.com", "khaleejtimes.com", "tehrantimes.com", "iranwire.com"),
    "levant": ("il", "lb", "ps", "jo", "sy", "timesofisrael.com", "jpost.com", "haaretz.com", "ynetnews.com", "ynet.co.il", "walla.co.il", "maariv.co.il", "israelhayom.com", "lorientlejour.com", "annahar.com", "naharnet.com", "middleeasteye.net"),
    "redsea": ("ye", "sa", "eg", "er", "dj", "so", "sd", "almasdaronline.com", "arabnews.com", "english.ahram.org.eg"),
    "ukraine": ("ua", "ru", "by", "pl", "md", "kyivindependent.com", "kyivpost.com", "pravda.com.ua", "ukrinform.net", "meduza.io", "novayagazeta.eu", "themoscowtimes.com"),
    "taiwan": ("tw", "ph", "cn", "hk", "vn", "taipeitimes.com", "focustaiwan.tw", "scmp.com", "inquirer.net", "rappler.com"),
    "korea": ("kr", "kp", "jp", "koreaherald.com", "koreatimes.co.kr", "yna.co.kr", "nknews.org", "dailynk.com", "japantimes.co.jp"),
    "southasia": ("in", "pk", "dawn.com", "thehindu.com", "hindustantimes.com", "indianexpress.com", "tribune.com.pk", "geo.tv", "thenews.com.pk", "haribhoomi.com", "jagran.com", "bhaskar.com", "amarujala.com", "aajtak.in", "jang.com.pk", "express.com.pk"),
    "caribbean": ("ve", "co", "pa", "elnacional.com", "efectococuyo.com", "eltiempo.com"),
    "cuba": ("cu", "14ymedio.com", "cibercuba.com", "diariodecuba.com", "cubanet.org", "miamiherald.com", "elnuevoherald.com"),
}
STATE = ("irna.ir", "presstv.ir", "tasnimnews.com", "farsnews.ir", "mehrnews.com", "tass.ru", "tass.com", "ria.ru", "rt.com", "sputniknews",
         "xinhuanet.com", "news.cn", "globaltimes.cn", "chinadaily.com.cn", "cgtn.com", "kcna.kp", "rodong.rep.kp", "telesurtv.net", "granma.cu", "prensa-latina.cu", "cubadebate.cu",
         "almanar.com.lb", "sana.sy", "sabanew.net")


def _domain(url):
    m = re.match(r"https?://(?:www\.)?([^/:?#]+)", url or "")
    return m.group(1).lower() if m else ""


try:                      # Dec 27 (owner): the new areas bring their own list
    import war_areas
    LOCAL.update({h["id"]: h["local"] for h in war_areas.NEW})
except Exception:
    pass


def is_local(hid, dom, translated):
    """Nov 29: local = an outlet based in the region (its country web ending or a known local outlet). A translated
    paper from elsewhere (a Greek site on Taiwan) is not on the ground, so `translated` only labels, it doesn't qualify."""
    ends = LOCAL.get(hid, ())
    return any(dom == e or dom.endswith("." + e) or dom.endswith(e) and "." in e for e in ends)


# Dec 8 (owner, heat-map text audit): GDELT tags some ordinary local stories as conflict events (a bus hitting an elephant,
# a grass fire, a tourist fare row, a children's books feature). The local-press list skips paper sections and story
# slugs that are plainly not conflict. Display only: the event COUNT is untouched (it's read against each area's own normal).
NOISE_SECTION = re.compile(r"/(culture|culture-desk|sports?|entertainment|lifestyle|life-style|travel|tourism|arts?|showbiz|"
                           r"celebrit(?:y|ies)|fashion|food|recipes?|sci-tech|science|health|weather|horoscopes?|kpop|k-pop)(?:/|$)", re.I)
NOISE_SLUG = re.compile(r"(?:^|[-_/])(elephants?|tourists?|picture-books?|festival|concert|film|movie|wedding|recipe|football|soccer|"
                        r"basketball|baseball|volleyball|marathon|beauty-pageant|lottery|grass-fire|horoscope)(?:[-_/.]|$)", re.I)


# Dec 8 (owner): the Taiwan box (5-28N, 105-125E) also covers the Philippines and Vietnam, so their local crime news
# (drug war, arrests) filled Taiwan's local press list. Outlets outside Taiwan now need a story ABOUT the Strait / sea.
TOPIC = {"taiwan": (("tw", "taipeitimes.com", "focustaiwan.tw", "chinamil.com.cn"),
                    re.compile(r"taiwan|strait|south-china-sea|southchinasea|west-philippine-sea|wps|scarborough|shoal|spratly|"
                               r"paracel|reef|coast-?guard|water-?cannon|pla\b|pla-|navy|naval|warship|military|missile|drill|"
                               r"maritime|territorial|sovereignty|incursion", re.I))}


def topic_ok(hid, dom, u):
    t = TOPIC.get(hid)
    if not t:
        return True
    home, rx = t
    if any(dom == e or dom.endswith("." + e) for e in home):
        return True
    return bool(rx.search(re.sub(r"^https?://[^/]+", "", u or "")))


def noise_url(u):
    path = re.sub(r"^https?://[^/]+", "", u or "")
    return bool(NOISE_SECTION.search(path) or NOISE_SLUG.search(path))


def is_state(dom):
    return any(s in dom for s in STATE)


def _rows(blob):
    """Rows of a zipped tab-separated GDELT file."""
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        name = z.namelist()[0]
        with z.open(name) as f:
            for line in io.TextIOWrapper(f, encoding="utf-8", errors="replace"):
                yield line.rstrip("\n").split("\t")


def _fields(r):
    """(root code, articles, place, lat, lon, url) for a GDELT 2.0 (61 columns) or 1.0 daily (58 columns) event row."""
    if len(r) >= 61:
        return r[28], r[33], r[52], r[56], r[57], r[60]
    if len(r) >= 58:
        return r[28], r[33], r[50], r[53], r[54], r[57]
    return None


def _inside(lat, lon, boxes):
    return any(b[0] <= lat <= b[1] and b[2] <= lon <= b[3] for b in boxes)


def count(blob, hotspots, translated=False, keep_local=None, ts=0):
    """Keys of the conflict stories per hotspot in one file. keep_local: dict hid -> list, filled with local reports."""
    out = {h["id"]: set() for h in hotspots}      # Dec 27: different stories that pass news_filter.py, not GDELT records
    for r in _rows(blob):
        f = _fields(r)
        if not f or f[0] not in CONFLICT:
            continue
        try:
            lat, lon = float(f[3]), float(f[4])
        except ValueError:
            continue
        core = False                               # core areas: the first one that holds the spot counts it, as before. A new area always counts its own box
        for h in hotspots:
            if core and not h.get("own"):
                continue
            if _inside(lat, lon, h["boxes"]):
                dom = _domain(f[5])
                if not is_state(dom):          # Nov 29 (owner): state-run outlets are not counted (no propaganda spikes),
                    key = None if noise_url(f[5]) else news_filter.story(f[5], h["id"], r[53] if len(r) >= 61 else r[51], (r[12], r[22]))
                    if key:                    # but they still show, labelled, in the local press list
                        out[h["id"]].add(key)
                    if key and war_pts and ts and not translated and len(r) >= 61:
                        war_pts.event(h["id"], ts, r[51], lat, lon, f[2], f[5], key)
                if keep_local is not None:
                    if dom and is_local(h["id"], dom, translated) and not noise_url(f[5]) and topic_ok(h["id"], dom, f[5]):
                        try:
                            arts = int(f[1] or 0)
                        except ValueError:
                            arts = 0
                        keep_local.setdefault(h["id"], []).append({"u": f[5], "d": dom, "p": f[2], "w": CONFLICT[f[0]], "n": arts,
                                                                   "t": ts, "tr": bool(translated), "st": is_state(dom)})
                core = core or not h.get("own")
    return out


def _latest(get, name):
    b = get(BASE + "gdeltv2/" + name, raw=True, tries=2, wait=5)
    if not b:
        return None
    m = re.search(r"/gdeltv2/(\d{14})\.(?:translation\.)?export\.CSV\.zip", b.decode("utf-8", "replace"))
    return m.group(1) if m else None


def _stamps(after, latest):
    """15-minute file stamps after `after` up to `latest` (at most MAX_FILES, newest kept)."""
    fmt = "%Y%m%d%H%M%S"
    end = datetime.strptime(latest, fmt)
    t = datetime.strptime(after, fmt) + timedelta(minutes=15) if after else end
    out = []
    while t <= end:
        out.append(t.strftime(fmt))
        t += timedelta(minutes=15)
    return out[-MAX_FILES:]


def _normal(days):
    xs = sorted(days)
    if not xs:
        return 0
    p75 = xs[min(len(xs) - 1, int(len(xs) * .75))]
    good = [x for x in xs if x >= 0.3 * p75] or xs        # GDELT sometimes loses most of a day: leave those days out
    return good[len(good) // 2]


def run(state, hotspots, now, get):
    """-> (state, readings, local). readings: hid -> {"day","normal","at","v":3,"src":"files","days"} for hotspots with
    MIN_DAYS of normal. local: hid -> recent local reports (newest first). state is stored in warroom.json."""
    st = dict(state or {})
    if st.get("v") != 5:                       # Dec 27: the count changed from records to stories. gd_seed.json = the last weeks counted the new way
        try:
            import json
            st = dict(json.load(open("gd_seed.json")), local=st.get("local") or {}, last_tr=st.get("last_tr"))
        except Exception:
            st = {"v": 5, "local": st.get("local") or {}}
    st.setdefault("slots", {})                 # hid -> [[ts, n], ...] new stories per 15 minutes, last 26 h
    st.setdefault("seen", {})                  # hid -> {story key: first seen}, last 26 h
    st.setdefault("days", {})                  # hid -> {"YYYYMMDD": n} daily counts (GDELT 1.0 daily files)
    st.setdefault("local", {})                 # hid -> local reports
    # Dec 25 (owner): when an area is new or its boxes change, its old counts no longer fit. Drop them and count the past
    # days again (one a run), so its "normal" comes from the same boxes. First run: only the two areas changed that day.
    sig = {h["id"]: repr(h["boxes"]) for h in hotspots}
    old = st.get("boxes") or sig
    changed = [k for k in sig if old.get(k) != sig[k]]
    for k in changed:
        for part in ("slots", "days", "local", "seen"):
            st[part].pop(k, None)
    if changed:
        st["daydone"] = []
        print("  GDELT files: boxes changed, recounting", changed)
    st["boxes"] = sig
    t0 = time.time()
    # 1. the newest 15-minute files, English and translated
    for stream, name, key in (("en", "lastupdate.txt", "last_en"), ("tr", "lastupdate-translation.txt", "last_tr")):
        latest = _latest(get, name)
        if not latest:
            continue
        for s in _stamps(st.get(key), latest):
            url = BASE + "gdeltv2/" + s + (".translation" if stream == "tr" else "") + ".export.CSV.zip"
            blob = get(url, raw=True, timeout=60, tries=2, wait=5)
            if not blob:
                continue
            ts = int(datetime.strptime(s, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).timestamp())
            loc = {}
            try:
                c = count(blob, hotspots, translated=(stream == "tr"), keep_local=loc, ts=ts)
            except Exception as e:
                print("  GDELT files: %s unreadable (%s)" % (s, str(e)[:60]))
                continue
            if stream == "en":                 # the count (and its normal) uses the English stream, like the daily files
                for hid, ks in c.items():
                    sn = st["seen"].setdefault(hid, {})
                    fresh = [k for k in ks if k not in sn]
                    sn.update({k: ts for k in fresh})
                    st["slots"].setdefault(hid, []).append([ts, len(fresh)])
            for hid, items in loc.items():
                st["local"].setdefault(hid, []).extend(items)
            st[key] = s
    yday = (datetime.fromtimestamp(now, timezone.utc) - timedelta(days=1)).strftime("%Y%m%d")
    for hid in list(st["slots"]):             # backup normal: a full UTC day of 15-minute files (in case the daily file is missing)
        yd = [n for t, n in st["slots"][hid] if datetime.fromtimestamp(t, timezone.utc).strftime("%Y%m%d") == yday]
        if len(yd) >= 90 and yday not in st["days"].setdefault(hid, {}):
            st["days"][hid][yday] = round(sum(yd) * 96 / len(yd))
        st["slots"][hid] = [x for x in st["slots"][hid] if now - x[0] < 26 * 3600]
    for hid in list(st["seen"]):
        st["seen"][hid] = {k: t for k, t in st["seen"][hid].items() if now - t < 26 * 3600}
    for hid in list(st["local"]):              # newest first, one per link, 36 h, 8 per area
        seen, keep, per = set(), [], {}
        for x in sorted(st["local"][hid], key=lambda x: (-x["t"], -x["n"])):
            if per.get(x["d"], 0) >= 2:                 # Nov 29: at most 2 reports per outlet, so the list stays varied
                continue
            if x["u"] in seen or now - x["t"] > 36 * 3600 or not is_local(hid, x["d"], x.get("tr")) or noise_url(x["u"]) or not topic_ok(hid, x["d"], x["u"]):   # Nov 29: re-check saved ones; Dec 8: noise
                continue
            seen.add(x["u"])
            per[x["d"]] = per.get(x["d"], 0) + 1
            keep.append(x)
        st["local"][hid] = keep[:8]
    # 2. one daily file per run: yesterday first, then backfill older days for the normal
    want = [(datetime.fromtimestamp(now, timezone.utc) - timedelta(days=d)).strftime("%Y%m%d") for d in range(1, BACKFILL_DAYS + 1)]
    have = set(st.get("daydone") or [])
    todo = [d for d in want if d not in have]
    for d in todo[:2] if time.time() - t0 < 120 else []:   # Dec 25: yesterday's file appears hours late; don't let it block the older days
        blob = get(BASE + "events/" + d + ".export.CSV.zip", raw=True, timeout=120, tries=1, wait=1)
        if blob:
            try:
                c = count(blob, hotspots)
                for hid, ks in c.items():
                    st["days"].setdefault(hid, {})[d] = len(ks)
                have.add(d)
                print("  GDELT files: daily %s counted %s" % (d, {k: len(v) for k, v in c.items()}))
            except Exception as e:
                print("  GDELT files: daily %s unreadable (%s)" % (d, str(e)[:60]))
        elif (datetime.fromtimestamp(now, timezone.utc) - datetime.strptime(d, "%Y%m%d").replace(tzinfo=timezone.utc)).days > 2:
            have.add(d)                       # an old day that isn't there won't appear later
    st["daydone"] = sorted(d for d in have if d in want)
    for hid in list(st["days"]):
        st["days"][hid] = {d: n for d, n in st["days"][hid].items() if d in want}
    # 3. readings: last 24 h of 15-minute counts vs the daily normal
    readings = {}
    for h in hotspots:
        hid = h["id"]
        days = st["days"].get(hid) or {}
        sl = st["slots"].get(hid) or []
        recent = [n for t, n in sl if now - t <= 24 * 3600]
        if len(days) < MIN_DAYS:
            continue
        if len(recent) >= 8:                   # 2 h+ of 15-minute files: scale to a full day
            day = round(sum(recent) * 96 / min(96, len(recent)))
        else:
            y = sorted(days)[-1]               # not enough yet: yesterday's full day
            day = days[y]
        readings[hid] = {"day": day, "normal": _normal(list(days.values())), "at": now, "v": 3, "src": "files", "days": len(days),
                         "slots": len(recent)}
    print("GDELT files: %d areas ready, slots %s, days %s (%.0fs)" % (
        len(readings), {k: len(v) for k, v in st["slots"].items()}, {k: len(v) for k, v in st["days"].items()}, time.time() - t0))
    return st, readings, st["local"]
