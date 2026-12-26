"""Dec 26, 2026 (James): is real money behind the headlines? For each heat-map area on the Intel Hub: the busiest prediction
markets, their price change over 48 h, dollars traded, and how that compares with the market's usual pace.

Three steps, so the heat-map scores are never touched:
  raw()   match_markets.py hands over the full Polymarket + Kalshi lists it already holds -> area_raw.json (not published)
  pick()  warroom.py matches them to its areas                                              -> area_pick.json (not published)
  main()  this script: price history + volume, at most once every 50 min                    -> area_money.json (page), area_money_hist.json

Dollars. Polymarket: its own 24 h figure now + the same figure saved 24 h ago = 48 h. Kalshi: hourly candles (contracts x price).
Alpha Arcade: all-time total now minus 48 h ago (own log). Until the log is a day old, the page shows 24 h and says so.
Usual pace = the average for the same length of time over the days before, up to a week back. No figure for markets under 4 days old.
Volume counts both sides of every trade: it shows interest, the price change shows direction."""
import json, os, re, time, urllib.parse
from datetime import datetime, timezone

NOW = time.time()
H, D = 3600, 86400
SPORTY = re.compile(r"(?i)\bvs\.?\b|\bat\b.+\bwinner\b|esports|\bcup\b|olympic|eurovision")
TALK = re.compile(r"(?i)\b(say|says|mention|mentions|tweets?|posts?)\b")
TAGS = ("sport", "soccer", "football", "nfl", "nba", "nhl", "mlb", "ufc", "tennis", "golf", "cricket", "basketball", "hockey", "mentions")


def load(p, default):
    try:
        return json.load(open(p))
    except Exception:
        return default


def usd24(site, o):
    return o["v"] * (o["p"] / 100 if site == "kalshi" else 1)      # Kalshi counts contracts: x price = dollars


def raw(sites, out="area_raw.json"):
    rows = []
    for site in ("polymarket", "kalshi"):
        for e in sites.get(site) or []:
            t, v24 = e.get("title") or "", e.get("v24") or {}
            if (e.get("volume24h") or 0) < 250 or SPORTY.search(t) or TALK.search(t) or \
                    any(x in (c or "").lower() for c in e.get("categories") or [] for x in TAGS):
                continue
            opts = [{"l": l, "p": p, "v": v24.get(l) or 0, "k": (e.get("book") or {}).get(l)}
                    for l, p in (e.get("outcomes") or {}).items() if p is not None]
            opts.sort(key=lambda o: -o["v"])
            if not opts or not opts[0]["v"]:
                continue
            tot = e["volume24h"] if site == "polymarket" else sum(usd24(site, o) for o in opts)
            rows.append({"site": site, "title": t, "url": e.get("url"), "n": len(e["outcomes"]), "v24": round(tot), "v1w": round(e.get("v1w") or 0),
                         "born": e.get("born") or 0, "opts": opts[:6]})
    json.dump(rows, open(out, "w"), ensure_ascii=False)
    print("Area money: %d non-sports markets with trading kept for matching" % len(rows))


def pick(hotspots, hit, not_conflict, alpha, src="area_raw.json", out="area_pick.json"):
    rows, areas = load(src, []), {}
    for h in hotspots:
        m = [dict(r, pol=bool(not_conflict.search(r["title"]))) for r in rows if hit(r["title"], h)]
        m.sort(key=lambda r: (r["pol"], -r["v24"]))                 # election / leader markets only when nothing else trades
        war = [r for r in m if not r["pol"]]
        al = []
        for a in alpha:
            if a.get("hidden") or not hit(a.get("title"), h):
                continue
            op = [{"l": o.get("label") or o.get("title") or "Yes", "p": round(o["yesProb"] / 10000, 1), "v": float(o.get("volume") or 0)} for o in a.get("options") or []
                  if isinstance(o.get("yesProb"), (int, float)) and o["yesProb"] != 500000]     # exactly 50c = Alpha's placeholder when nobody is quoting
            op.sort(key=lambda o: -o["v"])
            tot = max(float(a.get("volume") or 0), sum(float(o.get("volume") or 0) for o in a.get("options") or []))
            al.append({"site": "alpha", "title": a["title"], "url": "https://www.alphaarcade.com/market/" + (a.get("slug") or ""), "id": a.get("id"),
                       "slug": a.get("slug"), "tot": round(tot, 2), "opts": op, "n": len(a.get("options") or []), "pol": bool(not_conflict.search(a["title"]))})
        areas[h["id"]] = {"big": (war if len(war) >= 2 else m)[:8], "alpha": al}
    json.dump({"at": NOW, "areas": areas}, open(out, "w"), ensure_ascii=False)
    print("Area money: matched", {k: (len(v["big"]), len(v["alpha"])) for k, v in areas.items()})


def near(pts, t, slack):
    """The saved point closest to time t, within slack seconds."""
    p = min(pts, key=lambda x: abs(x[0] - t), default=None)
    return p if p and abs(p[0] - t) <= slack else None


def lead(r):
    """The outcome to show: the most traded one that is still open to doubt (3-97c), else the most traded."""
    return next((o for o in r["opts"] if 3 <= o["p"] <= 97), r["opts"][0] if r["opts"] else None)


def label(o, title):
    """The deadline or answer shown under the title; nothing when it only repeats the question."""
    l = (o or {}).get("l") or ""
    return "" if l == "Yes" or l.endswith("?") or l.lower().startswith("will ") or l.rstrip("? ").lower() == title.rstrip("? ").lower() else l


def candles(gc, ticker, start):
    q = "/candlesticks?start_ts=%d&end_ts=%d&period_interval=60" % (start, NOW)
    return gc.get("https://api.elections.kalshi.com/trade-api/v2/series/%s/markets/%s%s" % (ticker.split("-")[0], ticker, q)).get("candlesticks") or []


def main():
    prev, src = load("area_money.json", {}), load("area_pick.json", {})
    if not src.get("areas") or NOW - (src.get("at") or 0) > 2 * H:
        return print("Area money: no fresh matches this run, last figures kept")
    hist = load("area_money_hist.json", {})
    log = hist.setdefault("m", {})
    hist.setdefault("since", NOW)
    allr = {r["url"]: r for a in src["areas"].values() for r in a["big"] + a["alpha"]}
    for u, r in allr.items():                                         # one point an hour, 8 days kept
        pts, o = log.setdefault(u, []), lead(r)
        if not pts or NOW - pts[-1][0] >= 50 * 60:
            pts.append([round(NOW), r["tot"] if r["site"] == "alpha" else r["v24"]] + ([{x["l"]: x["p"] for x in r["opts"]}] if r["site"] == "alpha" else []))
    for u in list(log):
        log[u] = [p[:2] + (p[2:] if NOW - p[0] <= 50 * H else []) for p in log[u] if NOW - p[0] <= 8 * D]
        if not log[u]:
            del log[u]
    json.dump(hist, open("area_money_hist.json", "w"), separators=(",", ":"), ensure_ascii=False)
    if NOW - (prev.get("at") or 0) < 50 * 60 and not os.environ.get("FORCE"):
        return print("Area money: figures are under 50 min old, kept")
    import gap_chart as gc                                            # the site's own price-history readers
    gc.START, gc.NOW = NOW - 50 * H, NOW
    W = 48 if NOW - hist["since"] >= 25 * H else 24                   # one window for every row, so totals add up
    atot, ahist = (load("most_traded.json", {}).get("alpha_tot") or {}), load("alpha_hist.json", [])
    done, t0, bad = {}, time.time(), 0

    def work(r):
        nonlocal bad
        o = lead(r)
        x = {"site": r["site"], "title": r["title"], "url": r["url"], "opt": label(o, r["title"]), "price": o["p"] if o else None,
             "ch": None, "usd": None, "usual": None}
        try:
            if r["site"] == "alpha":
                pts = log.get(r["url"]) or []
                old = near(pts, NOW - 48 * H, 3 * H)
                if old and len(old) > 2 and o and o["l"] in old[2]:
                    x["ch"] = round(o["p"] - old[2][o["l"]], 1)
                base = near(pts, NOW - W * H, 3 * H)
                tr = atot.get(r["slug"]) or []                        # most_traded.py's log covers the first day
                b = base[1] if base else next((p[1] for p in reversed(tr) if p[0] <= NOW - 24 * H), None) if W == 24 else None
                x["usd"] = round(max(0, r["tot"] - b)) if b is not None else None
                wk = near(pts, NOW - 7 * D, 12 * H)
                if wk and b is not None:
                    x["usual"] = max(0, b - wk[1]) * W / (7 * 24 - W)
                return x
            pts = []
            if r["site"] == "polymarket":
                pts = gc.poly_hist(o["k"]) if o.get("k") else []
                p24 = near(log.get(r["url"]) or [], NOW - 24 * H, 2 * H)
                x["usd"] = r["v24"] if W == 24 else r["v24"] + (p24[1] if p24 else 0)
                age = (NOW - r["born"]) / D if r["born"] else 0
                if r["v1w"] and age >= 4:
                    x["usual"] = max(0, r["v1w"] - x["usd"]) * W / (min(7, age) * 24 - W)
            else:
                usd, before, first = 0.0, 0.0, NOW
                for q in r["opts"][:4]:
                    if not q.get("k") or not q["v"] and q is not o:
                        continue
                    for c in candles(gc, q["k"], NOW - 7 * D):
                        ts, v = int(c["end_period_ts"]), float(c.get("volume_fp") or c.get("volume") or 0)
                        bid, ask = gc._c(c.get("yes_bid"), "close"), gc._c(c.get("yes_ask"), "close")
                        mid = (bid + ask) / 2 if bid and ask and 0 < bid <= ask < 100 and ask - bid <= 10 else gc._c(c.get("price"), "close")
                        first = min(first, ts)
                        if v:
                            d = v * ((gc._c(c.get("price"), "mean") or mid or q["p"]) / 100)
                            if ts > NOW - W * H: usd += d
                            else: before += d
                        if q is o and mid is not None and 0 < mid < 100:
                            pts.append([ts, mid])
                x["usd"], span = round(usd), (NOW - first) / H
                if span >= 96:
                    x["usual"] = before * W / (span - W)
            old = near(pts, NOW - 48 * H, 3 * H)
            if old:
                x["ch"] = round(o["p"] - old[1], 1)
        except Exception as err:
            bad += 1
            print("  Area money: %s %s failed: %s" % (r["site"], r["title"][:50], str(err)[:120]))
        return x

    areas = {}
    for i, a in src["areas"].items():
        rows = []
        for r in a["big"][:5] + sorted(a["alpha"], key=lambda r: r["pol"]):
            if time.time() - t0 > 100:
                break
            if r["url"] not in done:
                done[r["url"]] = work(r)
            rows.append(done[r["url"]])
        big = sorted([x for x in rows if x["site"] != "alpha" and x["usd"]], key=lambda x: -x["usd"])
        al = sorted([x for x in rows if x["site"] == "alpha" and x["price"] is not None], key=lambda x: -(x["usd"] or 0))
        shown = big[:3 if al else 4] + al[:1]
        known = [x for x in big + al if x["usd"] is not None and x["usual"] is not None]
        areas[i] = {"rows": [{**{k: v for k, v in x.items() if k != "usual"}, "pct": pct(x["usd"], x["usual"])} for x in shown],
                    "usd": round(sum(x["usd"] or 0 for x in big + al)), "n": len([x for x in big + al if x["usd"]]),
                    "pct": pct(sum(x["usd"] for x in known), sum(x["usual"] for x in known)) if known else None}
    if not any(a["rows"] for a in areas.values()) or bad > len(done) / 2:
        return print("Area money: too many failed reads (%d of %d), last figures kept" % (bad, len(done)))
    json.dump({"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "at": NOW, "hours": W, "areas": areas}, open("area_money.json", "w"), indent=1, ensure_ascii=False)
    print("Area money: %d areas, %d markets read, %d failed, %d h window, %.0f s |" % (len(areas), len(done), bad, W, time.time() - t0),
          {i: ("$%s" % format(a["usd"], ","), a["pct"]) for i, a in areas.items()})


def pct(now, usual):
    """Percent above or below the usual pace. None when unknown or when the usual pace is under $100 (a % of almost nothing)."""
    return round((now / usual - 1) * 100) if now is not None and usual and usual >= 100 else None


if __name__ == "__main__":
    main()
