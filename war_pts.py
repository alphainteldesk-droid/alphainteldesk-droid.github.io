"""Dec 27, 2026 (James): WHERE things are happening, for the regional maps on the Intel Hub (war_pts.json).

The heat map already downloads these with their coordinates and only counted them. Here they are kept:
  ev - conflict reports by town, last 24 h: GDELT events (show of force, assault, fighting, mass violence) placed in a city
       or town. Events GDELT could only place in a whole country or province are left out (they'd pile up in its middle).
       Counted as different articles, state-run outlets left out. These are automated readings of the news, not confirmed attacks.
  fi - satellite fire/heat spots (NASA FIRMS), last 24 h, grouped. Farm burning and gas flares show up too.
  ac - military planes at the last update (adsb.lol + adsb.fi): type and position rounded to 0.1 degrees, no identities.
war_pts_state.json holds the last 24 h of reports between runs. Never raises: a failure leaves the maps without dots.
"""
import json
import time

OUT, STATE = "war_pts.json", "war_pts_state.json"
KEEP = 24 * 3600
_new, _fires, _planes = {}, {}, {}
_seen = set()


def event(hid, ts, geo_type, lat, lon, place, url):
    """One conflict event from a 15-minute file. geo_type: 3 = US city, 4 = city elsewhere."""
    if str(geo_type) not in ("3", "4") or not place or (hid, place, url) in _seen:
        return
    _seen.add((hid, place, url))
    hour = str(int(ts) // 3600)
    p = _new.setdefault(hid, {}).setdefault(hour, {}).setdefault(place.split(",")[0].strip(), [round(lat, 3), round(lon, 3), 0])
    p[2] += 1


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


def save(now, hotspots):
    try:
        st = json.load(open(STATE))
    except Exception:
        st = {}
    try:
        prev = json.load(open(OUT)).get("areas") or {}
    except Exception:
        prev = {}
    for hid, hours in _new.items():
        for h, places in hours.items():
            cur = st.setdefault(hid, {}).setdefault(h, {})
            for nm, (la, lo, n) in places.items():
                x = cur.setdefault(nm, [la, lo, 0])
                x[2] += n
    lim = (now - KEEP) / 3600
    ids = {h["id"]: h for h in hotspots}
    st = {hid: {h: v for h, v in hs.items() if int(h) >= lim} for hid, hs in st.items() if hid in ids}
    areas = {}
    for hid, h in ids.items():
        tot = {}
        for places in (st.get(hid) or {}).values():
            for nm, (la, lo, n) in places.items():
                x = tot.setdefault(nm, [nm, la, lo, 0])
                x[3] += n
        b0 = h["boxes"]
        near = max(0.12, max((x[3] - x[2] for x in b0), default=4) / 50)      # Gaza and Gaza City, Delhi and New Delhi: one dot
        m = []
        for x in sorted(tot.values(), key=lambda x: -x[3]):
            y = next((y for y in m if abs(y[1] - x[1]) < near and abs(y[2] - x[2]) < near), None)
            if y:
                y[3] += x[3]
            else:
                m.append(x)
        ev = sorted((x for x in m if x[3] >= 3), key=lambda x: -x[3])[:16]      # one or two reports are often a wrongly placed story
        b = h["boxes"]
        fr = (min(x[0] for x in b), max(x[1] for x in b), min(x[2] for x in b), max(x[3] for x in b)) if b else (0, 1, 0, 1)
        fi = _group(_fires[hid], fr) if hid in _fires else (prev.get(hid) or {}).get("fi") or []
        areas[hid] = {"ev": ev, "fi": fi, "ac": _planes.get(hid) or []}
    json.dump({"updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), "areas": areas}, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(st, open(STATE, "w"), ensure_ascii=False, separators=(",", ":"))
    print("WR map points:", {k: (len(v["ev"]), len(v["fi"]), len(v["ac"])) for k, v in areas.items()})
