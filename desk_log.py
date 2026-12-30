#!/usr/bin/env python3
"""The desk's activity log (Dec 29, 2026, James: "something with the amount and frequency of updates").
One row per "Update markets" run, for the dial at the top of the homepage: when it ran, and how much each feed held. Keeps 25 hours.
Run by save_run.sh at the very end of a run. `python3 desk_log.py --backfill` rebuilds it from the git history.
Row: [unix time, Alpha Arcade markets, Polymarket events, Kalshi events, conflict stories (24 h), military aircraft, satellite heat spots (24 h), market prices, mask]
mask = which of the six feeds brought something new in that run (1 Alpha, 2 Polymarket/Kalshi, 4 news, 8 flights, 16 satellites, 32 stocks/oil/gold/crypto).
Public counts only. Nothing here comes from the owner's trading."""
import hashlib, json, re, subprocess, sys, time
from datetime import datetime, timezone

OUT, KEEP = "desk_log.json", 25 * 3600
FILES = ("alpha_live.json", "matches.json", "warroom.json", "desk.json")


def ts(s):
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()


def read(get, at):
    """-> (row without mask, fingerprints per feed). A file that can't be read counts 0 and never as new."""
    def j(f):
        try:
            return json.loads(get(f))
        except Exception:
            return {}
    a, m, w, d = (j(f) for f in FILES)
    c, hs = m.get("counts") or {}, w.get("hotspots") or []
    heat = [re.match(r"(\d+) satellite", x.get("t", "")) for h in hs for x in h.get("why") or [] if x.get("k") == "fires"]
    news = sum((h.get("news") or {}).get("day") or 0 for h in hs)
    px = {k: v.get("price") for g in ("quotes", "crypto") for k, v in (d.get(g) or {}).items() if v}
    t = at or max([ts(x["updated"]) for x in (m, w, d) if x.get("updated")] or [time.time()])
    row = [int(t), len(a.get("markets") or []), c.get("polymarket") or 0, c.get("kalshi") or 0, news, w.get("aircraft") or 0,
           sum(int(x.group(1)) for x in heat if x), len(px)]
    fp = [a.get("updated"), m.get("updated"), [news, max([(h.get("news") or {}).get("at") or 0 for h in hs] or [0])], w.get("updated"),
          [x.group(1) for x in heat if x], sorted(px.items())]
    return row, [hashlib.md5(json.dumps(x).encode()).hexdigest()[:8] if n else "" for x, n in zip(fp, (row[1], row[2] + row[3], row[4], row[5], row[6], row[7]))]


def add(log, row, fp):
    old = log.get("fp") or [""] * 6
    row = row + [sum(1 << i for i in range(6) if fp[i] and fp[i] != old[i])]
    rows = [r for r in log.get("rows", []) if r[0] > row[0] - KEEP and r[0] != row[0]] + [row]
    return {"updated": datetime.fromtimestamp(row[0], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "rows": sorted(rows), "fp": fp}


def main():
    if "--backfill" in sys.argv:
        git = lambda *a: subprocess.run(("git",) + a, capture_output=True, text=True, check=True).stdout
        log = {}
        for line in reversed(git("log", "--since=27 hours ago", "--format=%H %ct %s").splitlines()):
            h, ct, msg = line.split(" ", 2)
            if msg == "Update markets":
                row, fp = read(lambda f: git("show", h + ":" + f), int(ct))
                log = add(log, row, fp)
    else:
        try:
            log = json.load(open(OUT))
        except Exception:
            log = {}
        row, fp = read(lambda f: open(f, encoding="utf-8").read(), int(time.time()))
        log = add(log, row, fp)
    json.dump(log, open(OUT, "w"), separators=(",", ":"))
    r = log["rows"]
    print("Desk log: %d updates kept, last %s" % (len(r), r[-1]))


main()
