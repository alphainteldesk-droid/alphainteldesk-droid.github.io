# Alpha Intel Desk: gap_track.py (Dec 12, 2026, James). Runs after week_gaps.py in every "Update markets" run.
# The Gap Scanner's track record: "Did it close?"
#  - Logs every gap the first time the Gap Scanner lists it: when, which two sites, their prices, the gap.
#  - Keeps following those two prices in matches.json after the gap leaves the board, until the market closes.
#  - Records when the gap first shrank to half its size (or less), and whether it shut (within 2c).
#  - At the close date, reads the last prices before close: 85c+ on average = Yes, 15c or less = No, else unknown.
#    The site whose first price was nearer that result "was right". Approximate: read from final prices, not the
#    sites' official results.
#  - Adds "first" (first listed, epoch s) to each gap in gaps.json for the page's NEW / STUCK tags.
# Seeded Dec 12 from 330 saved versions of gaps.json (Nov 7 - Dec 12), so first-seen dates go back to Nov 7.
# Writes gap_track.json. Never raises: a problem here must not break the update.
import json, time
from datetime import datetime

KEEP_DONE = 1500
GONE_DAYS = 3            # missing from matches.json this long before its close date = stop following ("left")


def ts(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def summary(st, now):
    rows = list(st["open"].values()) + st["done"]
    # counted only if we could follow it for a full week, or saw it halve sooner (a gap that left the matched list early
    # can't be judged either way)
    old = [r for r in rows if now - r["t0"] >= 7 * 86400 and
           (r.get("half") is not None or (r.get("lt") or r["t0"]) - r["t0"] >= 7 * 86400)]
    half = lambda r, d: r.get("half") is not None and r["half"] - r["t0"] <= d * 86400
    out = {"since": st["since"], "tracked": len(rows), "open": len(st["open"]), "week_old": len(old),
           "half": {str(d): sum(half(r, d) for r in old) for d in (1, 3, 7)},
           "shut": sum(r.get("shut") is not None for r in old),
           "never_half": sum(r.get("half") is None for r in old),
           "widened": sum((r.get("gmax") or 0) >= r["g0"] + 3 for r in old)}
    right = {}
    for r in st["done"]:
        if r.get("res") in ("Yes", "No"):
            win = r["s"][1] if r["res"] == "Yes" else r["s"][0]       # higher price right on Yes, lower on No
            for s_ in r["s"]:
                x = right.setdefault(s_, {"right": 0, "wrong": 0})
                x["right" if s_ == win else "wrong"] += 1
    out["right"] = right
    out["settled"] = sum(r.get("res") in ("Yes", "No") for r in st["done"])
    return out


def closed(st, now, n=5):
    """Dec 26 (James): the last few gaps that closed, for the Gap Scanner page. Only gaps we can stand behind: rules confirmed on
    both sites, still closed (within 2c, as the page says), and not simply decided (both prices at 97c+ or 3c or less)."""
    import private_topics, rules_check
    ver, seed, out = rules_check.load(), 1797123817, []          # seed: Dec 12, when old history was loaded; a "closed" stamp from that minute isn't a real time
    for r in sorted((x for x in list(st["open"].values()) + st["done"] if x.get("shut")), key=lambda x: -x["shut"]):
        a, b = r.get("lp") or [None, None]
        t, _, o = r["k"].partition("|")
        if a is None or abs(r["shut"] - seed) < 60 or round(abs(a - b), 1) > 2 or min(a, b) >= 97 or max(a, b) <= 3 or now - r["shut"] > 21 * 86400:
            continue
        if private_topics.is_private(t, o) or not rules_check.confirmed(t, o, r["s"], ver):
            continue
        pk = r.get("gs") or r.get("gmax") or 0
        out.append({"title": t, "outcome": o, "sites": r["s"], "from": r["p0"], "to": [a, b], "net": r.get("net0"),
                    "peak": pk if pk <= 2 * r["g0"] + 5 else None,    # a one-off price jump, not a gap anyone could trade
                    "t0": int(r["t0"]), "shut": int(r["shut"])})
        if len(out) >= n:
            break
    return out


def main():
    now = time.time()
    try:
        st = json.load(open("gap_track.json"))
    except Exception:
        st = {"v": 1, "since": datetime.utcnow().strftime("%Y-%m-%d"), "open": {}, "done": []}
    gj = json.load(open("gaps.json"))
    gaps = gj.get("gaps") or []
    mt = {}
    try:
        for m in json.load(open("matches.json")).get("matches") or []:
            mt[m["title"] + "|" + (m.get("outcome") or "")] = m
    except Exception as err:
        print("Gap track: no matches.json -", err)
        return
    new = 0
    for g in gaps:                                              # 1. log gaps the first time they are listed
        k = g["title"] + "|" + (g.get("outcome") or "")
        lo, hi = (g.get("low") or {}).get("site"), (g.get("high") or {}).get("site")
        if not lo or not hi:
            continue
        r = st["open"].get(k)
        if r is None:
            back = next((d for d in st["done"][:300] if d["k"] == k and d.get("res") == "left" and d["t0"] > now - 30 * 86400), None)
            if back is not None:                                # Dec 12: a gap that left the matched list and came back keeps
                st["done"].remove(back)                         # its first-seen date (was skipped, so no NEW/STUCK tag)
                for f_ in ("res", "end"):
                    back.pop(f_, None)
                r = st["open"][k] = back
        if r is None:
            pl, ph = g["low"]["price"], g["high"]["price"]
            r = st["open"][k] = {"k": k, "n": g["title"] + ("" if g.get("outcome") in (None, "", "Yes") else " · " + g["outcome"]),
                                 "t0": now, "s": [lo, hi], "p0": [pl, ph], "g0": round(ph - pl, 1), "net0": g.get("net"),
                                 "c": g.get("close"), "gmax": round(ph - pl, 1)}
            new += 1
        r["ls"] = now
        g["first"] = int(r["t0"])                               # for the page's NEW / STUCK tags
    moved = 0
    for k, r in list(st["open"].items()):                       # 2. follow the two prices until the close date
        m = mt.get(k)
        ps = (m or {}).get("prices") or {}
        a, b = ps.get(r["s"][0]), ps.get(r["s"][1])
        if a is not None and b is not None:
            r["lp"], r["lt"] = [a, b], now
            gap = b - a
            r["gmax"] = max(r.get("gmax", r["g0"]), round(gap, 1))
            if r.get("half") is None and gap <= r["g0"] / 2:
                r["half"] = now
            if r.get("shut") is None and abs(gap) <= 2:
                r["shut"], r["gs"] = now, r["gmax"]                # gs: the widest it got before it closed
        c = ts(r.get("c") or "") or 0
        if c and now > c + 3600:                                # 3. closed: read the result from the last prices
            lp = r.get("lp") or r["p0"]
            avg = sum(lp) / 2
            r["res"] = "Yes" if avg >= 85 else "No" if avg <= 15 else "unknown"
            r["end"] = now
            st["done"].insert(0, st["open"].pop(k))
            moved += 1
        elif now - r.get("lt", r["t0"]) > GONE_DAYS * 86400:     # no longer matched on both sites
            r["res"], r["end"] = "left", now
            st["done"].insert(0, st["open"].pop(k))
            moved += 1
    st["done"] = st["done"][:KEEP_DONE]
    st["summary"] = summary(st, now)
    json.dump(st, open("gap_track.json", "w"), separators=(",", ":"))
    try:
        gj["closed"] = closed(st, now)
    except Exception as err:
        print("Gap track: closed list skipped -", err)
    gj["track"] = st["summary"]                                 # the page's "Did the gaps close?" box
    json.dump(gj, open("gaps.json", "w"), indent=1)
    s = st["summary"]
    print("Gap track: %d new, %d following, %d finished; week-old %d: half-closed in 1d %s, 3d %s, 7d %s; right %s"
          % (new, len(st["open"]), moved, s["week_old"], s["half"]["1"], s["half"]["3"], s["half"]["7"], s["right"]))


try:
    main()
except Exception as err:
    print("Gap track skipped:", err)
