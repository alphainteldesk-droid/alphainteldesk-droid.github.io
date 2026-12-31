#!/usr/bin/env python3
"""The desk's activity log (Dec 29, 2026, owner: "something with the amount and frequency of updates").
One row per "Update markets" run, for the dial at the top of the homepage: when it ran, and how much each feed held. Keeps 49 hours (today and the day before, for the "vs yesterday" numbers).
Run by save_run.sh at the very end of a run. `python3 desk_log.py --backfill` rebuilds it from the git history.
Row: [unix time, Alpha Arcade markets, Polymarket events, Kalshi events, conflict stories (24 h), military aircraft, satellite heat spots (24 h), market prices, mask,
      dollars traded on Alpha Arcade in the last 24 h, odds that changed since the run before (all three sites, the markets we compare), Brent oil price,
      grades given (Danger Zone list + gaps), grades new or changed since the run before, biggest confirmed gap after fees in cents
      (the homepage's own pick), pairs whose rules were compared,
      odds changes on Alpha Arcade / Polymarket / Kalshi (they add up to the odds changes above), answers priced on 2+ sites at once (gap checks), headlines that were not there the run before]  (all after the mask added Dec 29 for the graph; null = not known)
mask = which of the six feeds brought something new in that run (1 Alpha, 2 Polymarket/Kalshi, 4 news, 8 flights, 16 satellites, 32 stocks/oil/gold/crypto).
Public counts only. Nothing here comes from the owner's trading."""
import hashlib, json, re, subprocess, sys, time
from datetime import datetime, timezone

OUT, KEEP = "desk_log.json", 49 * 3600
FILES = ("alpha_live.json", "matches.json", "warroom.json", "desk.json", "alpha_pulse.json", "gaps.json", "rules.json")


def ts(s):
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()


def odds(get):
    """Every price of the markets we compare: {(page, outcome, site): price}, and how many answers have a price on 2+ sites"""
    try:
        m = json.loads(get("matches.json"))
    except Exception:
        return {}, 0
    ms = m.get("matches") or []
    two = sum(1 for x in ms for o in {k for v in x["sites"].values() for k in v.get("outcomes") or {}} if sum((v.get("outcomes") or {}).get(o) is not None for v in x["sites"].values()) > 1)
    return {(v["url"], o, k): p for x in ms for k, v in x["sites"].items() if v.get("url") for o, p in (v.get("outcomes") or {}).items() if p is not None}, two      # Dec 30: a price that is hidden or comes back (alpha_books.py) is not an odds change


def heads(get):
    try:
        d = json.loads(get("desk.json"))
    except Exception:
        return set()
    return {x["title"] for x in (d.get("news") or []) + (d.get("conflict") or []) if x.get("title")}


def grades(get):
    """Every grade on the site: {contract or gap: letter}"""
    try:
        e, g = json.loads(get("expiry.json")), json.loads(get("gaps.json"))
    except Exception:
        return {}
    out = {(x["site"], x["title"], x.get("outcome"), x["side"]): (x.get("dz") or {}).get("g") for x in e.get("rows") or []}
    out.update({("gap", x["title"], x.get("outcome"), x["low"]["site"], x["high"]["site"]): x.get("grade") for x in g.get("gaps") or []})
    return {k: v for k, v in out.items() if v}


def read(get, at, before=None):
    """-> (row without mask, fingerprints per feed). A file that can't be read counts 0 and never as new."""
    def j(f):
        try:
            return json.loads(get(f))
        except Exception:
            return {}
    a, m, w, d, v, g, ru = (j(f) for f in FILES)
    c, hs = m.get("counts") or {}, w.get("hotspots") or []
    heat = [re.match(r"(\d+) satellite", x.get("t", "")) for h in hs for x in h.get("why") or [] if x.get("k") == "fires"]
    news = sum((h.get("news") or {}).get("day") or 0 for h in hs)
    px = {k: v.get("price") for g in ("quotes", "crypto") for k, v in (d.get(g) or {}).items() if v}
    t = at or max([ts(x["updated"]) for x in (m, w, d) if x.get("updated")] or [time.time()])
    row = [int(t), len(a.get("markets") or []), c.get("polymarket") or 0, c.get("kalshi") or 0, news, w.get("aircraft") or 0,
           sum(int(x.group(1)) for x in heat if x), len(px)]
    # satellites: by area name, because the areas change places with every score and that is not new data (Dec 30: it said 77 a day, NASA is read about once an hour)
    fp = [a.get("updated"), m.get("updated"), [news, max([(h.get("news") or {}).get("at") or 0 for h in hs] or [0])], w.get("updated"),
          sorted([h["id"], x["t"].split(" ")[0]] for h in hs for x in h.get("why") or [] if x.get("k") == "fires" and x.get("t")), sorted(px.items())]
    (new, two), old = odds(get), odds(before)[0] if before else {}
    ch = [k[2] for k in new if k in old and new[k] != old[k]] if new and old else None
    hn, ho = heads(get), heads(before) if before else set()
    extra = [v.get("vol24"), len(ch) if ch is not None else None, ((d.get("quotes") or {}).get("brent") or {}).get("price")]
    gn, go = grades(get), grades(before) if before else {}
    best = max([x["net"] for x in g.get("gaps") or [] if x.get("checked") and not x.get("inline") and x.get("net") and ((x.get("fill") or {}).get("usd") or 0) >= 100] or [0]) if g.get("top") else 0
    extra += [len(gn) or None, sum(1 for k in gn if gn[k] != go.get(k)) if gn and go else None, best or None, len(ru.get("rows") or []) or None]
    extra += [ch.count(k) if ch is not None else None for k in ("alpha", "polymarket", "kalshi")] + [two or None, len(hn - ho) if hn and ho else None]
    return row, extra, [hashlib.md5(json.dumps(x).encode()).hexdigest()[:8] if n else "" for x, n in zip(fp, (row[1], row[2] + row[3], row[4], row[5], row[6], row[7]))]


def add(log, row, extra, fp):
    old = log.get("fp") or [""] * 6
    row = row + [sum(1 << i for i in range(6) if fp[i] and fp[i] != old[i])] + extra
    rows = [r for r in log.get("rows", []) if r[0] > row[0] - KEEP and r[0] != row[0]] + [row]
    return {"updated": datetime.fromtimestamp(row[0], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "rows": sorted(rows), "fp": fp}


def main():
    if "--backfill" in sys.argv:
        git = lambda *a: subprocess.run(("git",) + a, capture_output=True, text=True, check=True).stdout
        log, prev = {}, None
        for line in reversed(git("log", "--since=51 hours ago", "--format=%H %ct %s").splitlines()):
            h, ct, msg = line.split(" ", 2)
            if msg == "Update markets":
                get = lambda f, h=h: git("show", h + ":" + f)
                log = add(log, *read(get, int(ct), prev))
                prev = get
    else:
        try:
            log = json.load(open(OUT))
        except Exception:
            log = {}
        log = add(log, *read(lambda f: open(f, encoding="utf-8").read(), int(time.time()),      # HEAD still holds the run before
                             lambda f: subprocess.run(("git", "show", "HEAD:" + f), capture_output=True, text=True, check=True).stdout))
    try:      # pairs whose full rules we read ourselves: [same, different]
        done = [x.get("result") for x in json.load(open("verified_pairs.json"))["pairs"].values()]
        log["read"] = [done.count("same"), done.count("different")]
    except Exception:
        pass
    json.dump(log, open(OUT, "w"), separators=(",", ":"))
    r = log["rows"]
    print("Desk log: %d updates kept, last %s" % (len(r), r[-1]))


main()
