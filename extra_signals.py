"""Four extra Intel Hub signals (Dec 17, 2026, owner). Called from warroom.py; every feed is optional and never fails the job.

  fires    - NASA FIRMS: satellite fire/heat detections (VIIRS) inside the region's boxes, last 24 h, vs the region's normal.
             Strikes, shelling and burning depots show up as heat. Needs the free FIRMS_KEY secret (a FIRMS MAP_KEY).
             Gas flares and farm burning are there every day, so only a jump above the region's own normal counts.
  advisory - US State Dept travel advisories (public RSS, public domain): a level raised in the last 7 days, or a fresh
             "ordered/authorized departure" of embassy staff, in one of the region's countries.
  netout   - IODA (Georgia Tech): internet outages in the region's countries, last 24 h, vs normal. Shutdowns often come
             right before a crackdown or an offensive. Only our 0-100 rating is published, not IODA's data.
  wiki     - Wikipedia pageviews (Wikimedia API, CC0): yesterday's readers of the region's main articles vs the 4 weeks before.

The slow feeds refresh at most once an hour (SLOW); between refreshes the last reading is reused from warroom.json.
These are "confirming" signals: warroom.py lets them ADD heat when they fire and never pull a score down.
"""
import csv, io, math, os, re, statistics, time, urllib.parse
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET

KEYS = ("fires", "advisory", "netout", "wiki")
NAMES = {"fires": "Satellite fires", "advisory": "Travel advisories", "netout": "Internet outages", "wiki": "Wikipedia readers"}

# advisory country names (as they start the State Dept titles), IODA country codes, Wikipedia articles
REGION = {
    "gulf": {"adv": ["Iran", "Iraq", "Kuwait", "Bahrain", "Qatar", "United Arab Emirates", "Oman", "Saudi Arabia"],
             "net": ["IR", "IQ"], "wiki": ["Iran", "Strait_of_Hormuz", "Islamic_Revolutionary_Guard_Corps"]},
    "levant": {"adv": ["Israel", "Lebanon", "Syria", "Jordan"], "net": ["IL", "LB", "SY", "PS"], "wiki": ["Israel", "Gaza_Strip", "Hezbollah"]},
    "redsea": {"adv": ["Yemen", "Eritrea", "Djibouti", "Sudan"], "net": ["YE", "SD"], "wiki": ["Houthis", "Yemen", "Red_Sea"]},
    "ukraine": {"adv": ["Ukraine", "Russia", "Belarus", "Moldova", "Poland"], "net": ["UA", "RU"], "wiki": ["Russian_invasion_of_Ukraine", "Ukraine", "Vladimir_Putin"]},
    "taiwan": {"adv": ["Taiwan", "China", "Philippines"], "net": ["TW", "PH"], "wiki": ["Taiwan", "Taiwan_Strait", "South_China_Sea"]},
    "korea": {"adv": ["North Korea", "South Korea"], "net": ["KP", "KR"], "wiki": ["North_Korea", "Kim_Jong_Un"]},
    "southasia": {"adv": ["India", "Pakistan"], "net": ["PK", "IN"], "wiki": ["Kashmir", "India–Pakistan_relations"]},
    "caribbean": {"adv": ["Venezuela", "Colombia", "Trinidad and Tobago"], "net": ["VE"], "wiki": ["Venezuela", "Nicolás_Maduro"]},
    "cuba": {"adv": ["Cuba"], "net": ["CU"], "wiki": ["Cuba", "Guantanamo_Bay_Naval_Base", "Cuba–United_States_relations"]},
}


try:                      # Dec 27 (owner): every other trouble spot (war_areas.py)
    import war_areas
    REGION.update({h["id"]: {"adv": h["adv"], "net": h["net"], "wiki": h["wiki"]} for h in war_areas.NEW})
except Exception:
    pass

BUDGET = {"end": 0}   # all four feeds together get at most ~100 s, so warroom.py always finishes inside its time limit
NEW_PER_HOUR = 7      # satellite fires: the nine core areas every hour, the others take turns (those with a market first), so each is read every few hours


def late():
    return time.time() > BUDGET["end"]


def clamp(x):
    return max(0.0, min(1.0, x))


def _fires(hotspots, get, old=None):
    key = os.environ.get("FIRMS_KEY", "").strip()
    if not key:
        print("  XS fires: no FIRMS_KEY, skipped")
        return {}
    out, old, stop = {}, old or {}, time.time() + 55
    new = sorted((h for h in hotspots if h.get("own")), key=lambda h: (old.get(h["id"]) or {}).get("at", 0) - (3 * 3600 if h.get("mk") else 0))
    for h in [h for h in hotspots if not h.get("own")] + new[:NEW_PER_HOUR]:
        if h.get("own") and time.time() > stop:
            break
        n, ok, pts = 0, False, []
        for b in h["boxes"]:
            for src in ("VIIRS_NOAA20_NRT", "VIIRS_SNPP_NRT"):
                if late():
                    break
                raw = get("https://firms.modaps.eosdis.nasa.gov/api/area/csv/%s/%s/%s,%s,%s,%s/2" % (key, src, b[2], b[0], b[3], b[1]), 15, raw=True, tries=1)
                if not raw:
                    continue
                txt = raw.decode("utf-8", "replace")
                if "latitude" not in txt[:200]:
                    print("  XS fires: unexpected answer", txt[:80].replace("\n", " "))
                    continue
                ok = True
                for r in csv.DictReader(io.StringIO(txt)):      # Dec 17: FIRMS days are UTC dates, so ask for 2 and keep the last 24 h
                    try:
                        t = datetime.strptime(r["acq_date"] + " " + r["acq_time"].zfill(4), "%Y-%m-%d %H%M").replace(tzinfo=timezone.utc).timestamp()
                    except (KeyError, ValueError):
                        continue
                    if time.time() - t <= 86400 and (r.get("confidence") or "n").lower()[:1] != "l":
                        n += 1
                        try:
                            pts.append((float(r["latitude"]), float(r["longitude"])))
                        except (KeyError, ValueError):
                            pass
        if ok and not late():                 # a region cut short by the time budget keeps its last reading
            out[h["id"]] = {"n": n, "at": round(time.time())}
            try:                              # Dec 27 (owner): where they are, for the regional maps
                import war_pts
                war_pts.fires(h["id"], pts)
            except Exception as err:
                print("  XS fire positions failed:", err)
    return out


def _advisory(get, now):
    raw = get("https://travel.state.gov/_res/rss/TAsTWs.xml", 25, raw=True, tries=1)
    if not raw:
        return None
    rows = {}
    for it in ET.fromstring(raw).iter("item"):
        t = (it.findtext("title") or "").strip()
        m = re.match(r"(.+?)\s*-\s*Level\s*(\d)", t)
        if not m:
            continue
        try:
            pub = datetime.strptime((it.findtext("pubDate") or "").strip()[:16], "%a, %d %b %Y").replace(tzinfo=timezone.utc).timestamp()
        except ValueError:
            pub = None
        d = (it.findtext("description") or "").lower()
        dep = "ordered" if "ordered departure" in d else "authorized" if "authorized departure" in d else None
        rows[m.group(1).strip()] = {"lv": int(m.group(2)), "pub": pub, "dep": dep, "url": (it.findtext("link") or "").strip()}
    return rows


def _netout(get, now):
    q = urllib.parse.urlencode({"entityType": "country", "from": int(now - 86400), "until": int(now)})
    d = get("https://api.ioda.inetintel.cc.gatech.edu/v2/outages/summary?" + q, 25, tries=1)
    if not d:
        return None
    out = {}
    for r in d.get("data") or []:
        code = ((r.get("entity") or {}).get("code") or "").upper()
        sc = (r.get("scores") or {}).get("overall") or 0
        if code:
            out[code] = {"score": float(sc), "events": r.get("event_cnt") or 0}
    return out


def _wiki(hotspots, get, now, old=None):
    end = datetime.fromtimestamp(now, timezone.utc) - timedelta(days=1)
    start = end - timedelta(days=29)
    out = {}
    for h in hotspots:
        arts = REGION.get(h["id"], {}).get("wiki") or []
        days = {}
        if ((old or {}).get(h["id"]) or {}).get("day") == end.strftime("%Y%m%d"):      # daily numbers: already have yesterday's
            out[h["id"]] = old[h["id"]]
            continue
        for a in arts:
            if late():
                return out
            u = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/%s/daily/%s/%s"
                 % (urllib.parse.quote(a, safe=""), start.strftime("%Y%m%d00"), end.strftime("%Y%m%d00")))
            d = get(u, 12, tries=1)
            for it in (d or {}).get("items") or []:
                days[it["timestamp"][:8]] = days.get(it["timestamp"][:8], 0) + it.get("views", 0)
        if len(days) >= 15:
            ks = sorted(days)
            last, base = days[ks[-1]], statistics.median(days[k] for k in ks[:-1])
            out[h["id"]] = {"day": ks[-1], "views": last, "normal": round(base)}
    return out


def run(hotspots, prev, get, now, slow, remember, normal, unusual, obs):
    """Returns ({hotspot_id: {key: {"v": shown value, "u": 0..1 or None, "t": evidence line, "url": link}}}, state)."""
    st = dict(prev.get("xs_state") or {})
    BUDGET["end"] = time.time() + 100
    if slow:
        for k, fn in (("fires", lambda: _fires(hotspots, get, (st.get("fires") or {}).get("d"))), ("advisory", lambda: _advisory(get, now)),
                      ("netout", lambda: _netout(get, now)), ("wiki", lambda: _wiki(hotspots, get, now, (st.get("wiki") or {}).get("d")))):
            try:
                if late():
                    print("  XS %s: out of time this run" % k); continue
                v = fn()
                if v and k in ("fires", "wiki") and st.get(k):        # keep regions this run didn't reach
                    v = dict(st[k]["d"], **v)
                if v:
                    st[k] = {"at": now, "d": v}
            except Exception as e:
                print("  XS %s failed: %s" % (k, str(e)[:100]))
    fresh = lambda k, hrs: st.get(k) and now - st[k]["at"] <= hrs * 3600
    res = {}
    for h in hotspots:
        i, reg, r = h["id"], REGION.get(h["id"], {}), {}
        if fresh("fires", 6) and i in st["fires"]["d"] and now - (st["fires"]["d"][i].get("at") or now) <= 10 * 3600:
            n = st["fires"]["d"][i]["n"]
            if slow and now - (st["fires"]["d"][i].get("at") or now) < 3000:      # a reading counts once toward "normal"
                remember(i + ":fires", n)
            base = normal(i + ":fires")
            u = unusual(n, base, floor=20) if base is not None else None
            r["fires"] = {"v": n, "u": u, "t": "%d satellite fire/heat detections in the last 24 h%s" % (
                n, (" (normally ~%d)" % base) if base is not None else " · learning what's normal, not counted yet"),
                "url": "https://firms.modaps.eosdis.nasa.gov/map/#d:24hrs;@%s,%s,6.0z" % (h["lon"], h["lat"])}
        if fresh("advisory", 6):
            best = None
            for name, a in st["advisory"]["d"].items():
                if not any(re.match(re.escape(c) + r"(?![a-z])", name, re.I) for c in reg.get("adv") or []):
                    continue
                k = "adv:" + name
                if slow:
                    remember(k, a["lv"], keep_days=21)
                was = prev_level(k, now, obs)
                age = (now - a["pub"]) / 86400 if a.get("pub") else 99
                u = 0.0
                if was is not None and a["lv"] > was:
                    u = {2: 0.4, 3: 0.7, 4: 1.0}.get(a["lv"], 0.4)
                if a.get("dep") and age <= 7:
                    u = max(u, 0.8 if a["dep"] == "ordered" else 0.6)
                u *= clamp(1 - max(0, age - 2) / 7) if age < 99 else 1   # fades over the week after it was issued
                t = "%s: Level %d%s%s" % (name, a["lv"], (" (raised from %d)" % was) if was is not None and a["lv"] > was else "",
                                          (", %s departure of embassy staff" % a["dep"]) if a.get("dep") and age <= 7 else "")
                if best is None or u > best["u"] or (u == best["u"] and a["lv"] > best["lv"]):
                    best = {"u": round(u, 2), "lv": a["lv"], "t": t, "url": a["url"]}
            if best:
                r["advisory"] = {"v": best["lv"], "u": best["u"], "t": "US travel advisory, " + best["t"], "url": best["url"]}
        if fresh("netout", 6):
            got = [(c, st["netout"]["d"].get(c, {"score": 0, "events": 0})) for c in reg.get("net") or []]
            if got:
                c, w = max(got, key=lambda x: x[1]["score"])
                lv = round(math.log10(1 + w["score"]), 2)
                if slow:
                    remember(i + ":net", lv)
                base = normal(i + ":net")
                u = clamp((lv - base - 0.5) / 2) if base is not None else None
                r["netout"] = {"v": w["events"], "u": u, "t": ("Internet outage alerts in the last 24 h: %d (%s)" % (w["events"], c)) if w["events"]
                               else "No internet outages detected in the last 24 h", "url": "https://ioda.inetintel.cc.gatech.edu/country/" + c}
        if fresh("wiki", 30) and i in st["wiki"]["d"]:
            w = st["wiki"]["d"][i]
            u = unusual(w["views"], w["normal"], floor=1000)
            ratio = (w["views"] + 1000) / (w["normal"] + 1000)
            r["wiki"] = {"v": w["views"], "u": u, "t": "Wikipedia: %s readers of the area's main articles yesterday, %s" % (
                format(w["views"], ","), ("%.1f× normal" % ratio) if ratio >= 1.3 else "about normal" if ratio > 0.77 else "below normal"),
                "url": "https://pageviews.wmcloud.org/?project=en.wikipedia.org&pages=" + "|".join(reg.get("wiki") or [])}
        res[i] = r
    return res, st


def prev_level(key, now, obs):
    """The advisory level about 7 days ago (oldest saved reading within 6-9 days), or None while history builds."""
    xs = [v for t, v in obs.get(key, []) if 6 * 86400 <= now - t <= 9 * 86400]
    return xs[0] if xs else None
