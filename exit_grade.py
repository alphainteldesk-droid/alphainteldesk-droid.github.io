# Alpha Intel Desk: Danger Zone "Exit grade" (Nov 15, session 19).
# "Can I get out before close?" For each Danger Zone row, read the live PUBLIC order book for the side
# you'd hold and add up how many dollars you could sell back right now within 2 cents of the best bid.
#   Yes holder sells into Yes bids. No holder sells into No bids
#   (Polymarket: No bids = the Yes token's asks mirrored, 1 - price; Kalshi lists No bids directly).
# Adds row["ex"] = {"usd": dollars, "px": lowest price counted (cents), "bid": best bid (cents), "g": "A".."D"}
# to expiry.json. Alpha Arcade (Nov 17): its on-chain book via the public Algorand indexer (fillable._alpha), Yes/No bids.
# Public data only, read-only. Never raises: if a book can't be read the row just has no grade.
import json
import math
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from fillable import _poly, _kalshi, _alpha

WITHIN = 0.02            # count bids down to 2 cents under the best bid
WITHIN5 = 0.05           # Nov 22 (owner): exit gauge also shows how much you could sell giving up 5 cents or less
FAR_DAYS = 14            # Dec 31 (owner): Kalshi contracts settling later than this are read about once an hour, not every run ...
MAX_AGE = 3600           # ... and never kept longer than this. Anything on the page (the top 50) is always read fresh.
BUDGET = 120             # seconds; whatever isn't read by then gets no grade this run
WORKERS = 8
GRADES = ((10000, "A"), (2000, "B"), (300, "C"), (0, "D"))   # $ depth -> grade. Set Nov 15 from 529 live books: p25 $430, median $2.2K, p75 $7.5K, p90 $29K


def depth(site, row, tries=3):
    """Retries a busy site (Kalshi rate limit) up to 3 times, then gives up on that row this run."""
    for i in range(tries):
        try:
            return _depth(site, row)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(1.5 * (i + 1))


def _depth(site, row):
    """-> (usd, lowest price counted, best bid) for selling the row's side, or None if no bids."""
    if site == "alpha":                                     # Nov 17: on-chain book, Yes and No bids listed separately
        book = _alpha(row["id"])
        held = book["yes" if row["side"] == "Yes" else "no"]
        asks = book["ask_yes" if row["side"] == "Yes" else "ask_no"]
        row["_ask"] = (asks[0][0] * 100, sum(q for a, q in asks if a <= asks[0][0] + 1e-9)) if asks else None   # Nov 19: real best ask
    elif site == "polymarket":
        asks, bids = _poly(row["id"])                       # the Yes token's book
        held = bids if row["side"] == "Yes" else [(round(1 - p, 4), q) for p, q in asks]
    else:
        d_asks, d_bids = _kalshi(row["id"])                 # fillable: asks = No bids mirrored
        held = d_bids if row["side"] == "Yes" else [(round(1 - p, 4), q) for p, q in d_asks]
    held = sorted((x for x in held if x[0] > 0 and x[1] > 0), reverse=True)
    if not held:
        return None
    best = held[0][0]
    lv = [(p, q) for p, q in held if p >= best - WITHIN - 1e-9]
    u5 = sum(p * q for p, q in held if p >= best - WITHIN5 - 1e-9)
    return sum(p * q for p, q in lv), lv[-1][0], best, u5


def grade(usd):
    return next(g for lo, g in GRADES if usd >= lo)


MIN_DAYS = 7             # Nov 21 (owner): nothing settling within a week (weekly coin flips swamped the track record)
TOP = 50                 # owner, Nov 15: a short list, not 600 rows
ALPHA_SPOTS = 10         # the 10 busiest Alpha Arcade contracts always make the list (Alpha is the site's niche)
CAT_CAP = 10             # Dec 8 (owner): at most 10 of the 50 from one category group, so one bad number can't take out a third of the list
CAT_GROUP = {"economics": "economy", "economy": "economy", "fed": "economy", "inflation": "economy", "jobs": "economy",
             "financials": "markets", "finance": "markets", "commodities": "markets", "oil": "markets", "companies": "markets",
             "business": "markets", "elections": "politics", "politics": "politics", "trump": "politics",
             "geopolitics": "world", "world": "world", "iran": "world", "middle east": "world", "israel": "world", "cuba": "world",
             "nato": "world", "europe": "world", "ai": "tech", "tech": "tech", "technology": "tech", "science and technology": "tech",
             "entertainment": "culture", "culture": "culture", "awards": "culture", "music": "culture"}


def cat_group(r):
    c = (r.get("cat") or "").strip().lower()
    return CAT_GROUP.get(c, c or "other")
PX = re.compile(r"bitcoin|ethereum|solana|dogecoin|\b(btc|eth|xrp|sol|doge|bnb)\b|\bprices?\b|\b(s&p|nasdaq|dow|nikkei|ftse|wti|brent|gold|silver|treasury|yield)\b|\bclose (above|below|at)\b", re.I)
EXIT_W = {"A": 1.0, "B": 0.85, "C": 0.65}


RULES_W = {"clear": 1.0, "mixed": 0.95, "none": 0.9, "judgement": 0.85}   # rules grade A B C D; not graded yet = 0.9


def score(r):
    """Good return (capped at 10%, so steadier 90¢+ contracts compete) x easy to sell x busy market x clear rules.
    Same volume factor as the Daily Short. Nov 17 (owner): the rules half of the DZ Grade counts too, as a gentle nudge
    (a stronger one pushed nearly every Polymarket geopolitics market out, since most say "consensus of credible reporting")."""
    w = EXIT_W.get((r.get("ex") or {}).get("g"), 0.6)
    rw = RULES_W.get((r.get("st") or {}).get("g"), 0.9)
    try:                                             # Nov 29 (owner): a gentle nudge toward contracts no single headline decides
        from dz_grade import story_part
        sw = 1.0 if story_part(r)[0] == "A" else 0.8
    except Exception:
        sw = 1.0
    return min(r["ret"], 10) * w * rw * sw * min(1, math.log10(max(r.get("volume") or 0, 10)) / 5.3)


def curate(rows):
    """The top 50: no daily price markets, no D (hard to sell) grades, the best contract per market,
    10 spots kept for Alpha Arcade (busiest first, even with a thin book: the page says so), the rest by score."""
    from short_crypto import short_crypto, is_crypto  # Nov 21 (owner): no weekly/daily crypto price contracts
    nc = sum(1 for r in rows if is_crypto(r["title"], r.get("cat")))   # Dec 8 (owner): no crypto at all
    print("Danger Zone: %d crypto contracts left out" % nc)
    ok = [r for r in rows if not (r["days"] < 3 and PX.search(r["title"] + " " + (r.get("cat") or "")))
          and not short_crypto(r["title"]) and not is_crypto(r["title"], r.get("cat")) and r["days"] >= MIN_DAYS
          and (r["site"] == "alpha" or (r.get("ex") or {}).get("g") != "D")]   # Nov 17 (owner): Alpha keeps its 10 spots even when its book is thin
    try:                                               # Nov 27 (owner): counting, price-target and live-vote markets are not
        from dz_grade import market_type               # listed at all (11 of our first 12 misses were these or one story)
        cut = [r for r in ok if market_type(r)[0] == "D"]
        ok = [r for r in ok if market_type(r)[0] != "D"]
        print("Danger Zone: %d counting / price-target / live-vote contracts left out" % len(cut))
    except Exception as e:
        print("Danger Zone: market-kind filter skipped (%s)" % e)
    best = {}
    for r in ok:
        k = (r["site"], r["title"])
        if k not in best or score(r) > score(best[k]):
            best[k] = r
    ok = list(best.values())
    # Nov 27 (owner): one contract per news story (4 Jensen Huang contracts missed on one headline). Alpha's spots pick
    # first, then the rest by score; a row that shares a story with one already kept is skipped. Each kept row says how
    # many listed contracts ride on the same story (dz_grade.story_tokens / same_story).
    try:
        from dz_grade import story_tokens, same_story
        tok = [story_tokens(r) for r in ok]
    except Exception as e:
        print("Danger Zone: stories skipped (%s)" % e)
        story_tokens = same_story = None
        tok = [set() for r in ok]
    idx = {id(r): i for i, r in enumerate(ok)}
    same = (lambda a, b: same_story(a, b, tok[idx[id(a)]], tok[idx[id(b)]])) if same_story else (lambda a, b: False)
    alpha_pool = sorted([r for r in ok if r["site"] == "alpha"], key=lambda r: -(r.get("volume") or 0))
    rest_pool = sorted([r for r in ok if r["site"] != "alpha"], key=lambda r: -score(r))
    keep, na, skipped, ncat, capped = [], 0, 0, {}, 0
    for pool, cap in ((alpha_pool, ALPHA_SPOTS), (rest_pool, TOP)):
        for r in pool:
            if len(keep) >= TOP or (pool is alpha_pool and na >= cap):
                break
            if any(same(r, k) for k in keep):
                skipped += 1
                continue
            cg = cat_group(r)
            if ncat.get(cg, 0) >= CAT_CAP:                # Dec 8 (owner): category cap
                capped += 1
                continue
            ncat[cg] = ncat.get(cg, 0) + 1
            keep.append(r)
            na += pool is alpha_pool
    print("Danger Zone: category cap %d (%d skipped) %s" % (CAT_CAP, capped, dict(sorted(ncat.items(), key=lambda kv: -kv[1]))))
    for r in keep:
        grp = [x for x in ok if x is not r and same(r, x)]
        if grp:
            names = sorted(tok[idx[id(r)]] & set().union(*[tok[idx[id(x)]] for x in grp])) or [r["title"][:60]]
            r["story"] = {"name": " / ".join(names[:2]), "n": len(grp) + 1,
                          "also": [{"site": x["site"], "t": x["title"], "o": x["outcome"], "s": x["side"], "a": x["ask"]}
                                   for x in sorted(grp, key=lambda x: -score(x))[:4]]}
        else:
            r.pop("story", None)
    print("Danger Zone: one per story (%d skipped); kept rows with a story: %s" % (skipped,
          ", ".join("%s %d" % (r["story"]["name"], r["story"]["n"]) for r in keep if r.get("story"))[:400]))
    keep = [(r, 0) for r in keep]
    return sorted([r for r, _ in keep], key=lambda r: r["days"])


LO, HI = 80, 98.5        # same price window as match_markets.EXP_LO / EXP_HI


def alpha_real_prices(rows):
    """Nov 19 (owner): Alpha Arcade rows used the last trade price ("est"). Now that we read Alpha's on-chain book,
    use the real best ask (what you'd pay right now) and redo the fee, return and per-year figure from it.
    No sellers at all: the row keeps the last price, stays "est" and says so. A real ask outside 80-98.5 or a
    return under 0.3% drops the row, same rules as every other site."""
    real = noask = gone = 0
    for r in list(rows):
        if r.get("site") != "alpha" or "_ask" not in r:
            continue
        got = r.pop("_ask")
        if not got:
            r["noask"] = True
            noask += 1
            continue
        ask, q = got
        p = ask / 100
        fee = 100 * r["fr"] * p * (1 - p)
        cost = ask + fee
        ret = (100 - cost) / cost * 100
        if not (LO <= ask <= HI) or ret < 0.3:
            rows.remove(r)
            gone += 1
            continue
        r.update(last=r["ask"], ask=round(ask, 1), fee=round(fee, 2), ret=round(ret, 2),
                 apr=round(ret * 365 / r["days"]), est=False, askq=round(q))
        real += 1
    if real or noask or gone:
        print("Danger Zone: Alpha real ask on %d rows, %d with no sellers (kept as est), %d dropped (real ask outside 80-98.5c or return under 0.3%%)"
              % (real, noask, gone))


def add_alts(rows, budget=45):
    """Dec 19 (owner): Danger Zone TICKET + "I trade on". For each listed contract, the SAME contract (matches.json, SAME
    label, same outcome) on the other two sites, priced from their live order books: the real price to buy this side
    there, that market's fee and the return after fees. Checked before it's kept: price 1-99c, within 5c of that site's
    listed price, return worked out the same way as ours. r["alts"] = [{site, ask, fee, ret, q, url}]."""
    from fillable import _book_id, READ
    from make_gaps import fee_rate
    try:
        ms = json.load(open("matches.json")).get("matches") or []
    except Exception:
        return
    idx = {}
    for m in ms:
        ss = m.get("sites") or {}
        ok = {k: v for k, v in ss.items() if v.get("label") in (None, "SAME") and v.get("url")}
        if len(ok) < 2:
            continue
        for k, v in ok.items():
            for o in (v.get("outcomes") or {}):
                idx.setdefault((k, v["url"], o), (m, ok))
    t0, n, bad = time.time(), 0, 0
    for r in rows:
        if time.time() - t0 > budget:
            print("DZ alts: time budget reached")
            break
        hit = idx.get((r.get("site"), r.get("url"), r.get("outcome")))
        if not hit:
            continue
        m, ok = hit
        out = []
        for site, v in ok.items():
            if site == r["site"] or v.get("label") is not None and ok[r["site"]].get("label") is not None:
                continue                                   # two non-anchor sites were each matched to the anchor, not to each other
            listed = (v.get("outcomes") or {}).get(r["outcome"])
            try:
                tid = _book_id(m, site, r["outcome"], v.get("url"))
            except Exception:
                tid = None
            if listed is None or not tid:
                continue
            try:
                asks, bids = READ[site](tid)
            except Exception:
                continue
            if r["side"] == "Yes":
                if not asks:
                    continue
                ask, q = asks[0][0] * 100, asks[0][1]
                lp = listed
            else:
                if not bids:
                    continue
                ask, q = (1 - bids[0][0]) * 100, bids[0][1]
                lp = 100 - listed
            rate = fee_rate(site, m)
            fee = 100 * rate * (ask / 100) * (1 - ask / 100)
            cost = ask + fee
            ret = (100 - cost) / cost * 100
            if not (1 <= ask <= 99) or abs(ask - lp) > 5 or cost >= 100:
                bad += 1
                print("  DZ alt check failed | %s | %s ask %.1f vs listed %.1f" % (r.get("title", "")[:40], site, ask, lp))
                continue
            out.append({"site": site, "ask": round(ask, 1), "fee": round(fee, 2), "ret": round(ret, 2), "q": round(q), "url": v["url"]})
        if out:
            r["alts"] = out
            n += 1
    print("DZ alts: same contract priced on another site for %d of %d rows (%d failed checks, %.0fs)" % (n, len(rows), bad, time.time() - t0))


def last_reads():
    """Dec 31: the order-book readings in the last published expiry.json -> {(id, side): (reading, ask)}."""
    import subprocess
    try:
        old = json.loads(subprocess.run(["git", "show", "HEAD:expiry.json"], capture_output=True, timeout=30, check=True).stdout)
        return {(r["id"], r["side"]): (r["ex"], r["ask"]) for r in old.get("all") or [] if r.get("site") == "kalshi" and (r.get("ex") or {}).get("t")}
    except Exception as e:
        print("Exit grade: no earlier readings (%s), reading every book" % str(e)[:60])
        return {}


def carry(rows, old, now):
    """Dec 31 (owner): fewer Kalshi requests. A far-off contract keeps its last reading if that is under an hour old and
    its price moved a cent or less. A third of them are due each run, so they never all come due at once."""
    import zlib
    kept = []
    for r in rows:
        ex, ask = old.get((r["id"], r["side"]), (None, 0))
        if (r["site"] == "kalshi" and r["days"] > FAR_DAYS and ex and 0 <= now - ex["t"] < MAX_AGE and abs(r["ask"] - ask) <= 1.0
                and zlib.crc32(r["id"].encode()) % 3 != int(now // 1200) % 3):
            r["ex"] = dict(ex)
            kept.append(r)
    return kept


def note(r, got, now):
    """Write one order-book reading on its row."""
    if got is None:
        r["ex"] = {"usd": 0, "u5": 0, "px": None, "bid": None, "g": "D"}
    else:
        usd, px, best, u5 = got
        r["ex"] = {"usd": round(usd), "u5": round(u5), "px": round(px * 100, 1), "bid": round(best * 100, 1), "g": grade(usd)}
    if r["site"] == "kalshi":
        r["ex"]["t"] = int(now)


def fresh_top(rows, start):
    """The top 50, with every reading on it taken this run: read any kept one that made the list, then choose again."""
    keep = curate(rows)
    for turn in range(4):
        late = [r for r in keep if r["site"] == "kalshi" and "ex" in r and r["ex"].get("t", 0) < start]
        if not late:
            break
        with ThreadPoolExecutor(3) as ex:
            for r, f in [(r, ex.submit(depth, r["site"], r)) for r in late]:
                try:
                    note(r, f.result(), time.time())
                except Exception:
                    r.pop("ex", None)                  # couldn't be read: no grade, same as before
        print("Exit grade: %d kept readings reached the list, read again" % len(late))
        if turn < 3:
            keep = curate(rows)
    return keep


def main(path="expiry.json"):
    d = json.load(open(path))
    todo = [r for r in d["rows"] if r.get("site") in ("polymarket", "kalshi", "alpha") and r.get("id")]
    t0, done, fail, empty = time.time(), 0, 0, 0
    kept = carry(todo, last_reads(), t0)
    skip = {id(r) for r in kept}
    print("Exit grade: %d far-off Kalshi contracts keep a reading under an hour old" % len(kept))
    ex = ThreadPoolExecutor(WORKERS)
    futs = {ex.submit(depth, r["site"], r): r for r in todo if id(r) not in skip}
    try:
        for f in as_completed(futs, timeout=BUDGET):
            r = futs[f]
            try:
                got = f.result()
            except Exception:
                fail += 1
                continue
            if got is None:
                empty += 1
            note(r, got, time.time())
            done += 1
    except Exception:
        print("Exit grade: time budget (%ds) reached" % BUDGET)
    ex.shutdown(wait=False, cancel_futures=True)
    vals = sorted(r["ex"]["usd"] for r in todo if "ex" in r)
    if vals:
        pct = lambda q: vals[min(len(vals) - 1, int(q * len(vals)))]
        print("Exit grade: %d of %d books read in %.0fs (%d failed, %d no bids) | $ depth p10 %s p25 %s p50 %s p75 %s p90 %s | grades %s"
              % (done, len(futs), time.time() - t0, fail, empty, pct(.1), pct(.25), pct(.5), pct(.75), pct(.9),
                 {g: sum(1 for r in todo if r.get("ex", {}).get("g") == g) for _, g in GRADES}))
        for site in ("polymarket", "kalshi", "alpha"):
            v = sorted(r["ex"]["usd"] for r in todo if "ex" in r and r["site"] == site)
            if v:
                print("  %s: n=%d median $%s p25 $%s p75 $%s" % (site, len(v), v[len(v) // 2], v[len(v) // 4], v[3 * len(v) // 4]))
    try:
        alpha_real_prices(d["rows"])
    except Exception as e:                             # never let this stop the Danger Zone building
        print("Danger Zone: Alpha real ask skipped (%s)" % e)
        for r in d["rows"]:
            r.pop("_ask", None)
    d["all"] = d["rows"]                               # the full list stays in the file (the Daily Short falls back to it)
    d["rows"] = fresh_top(d["rows"], int(t0))
    try:
        add_alts(d["rows"])
    except Exception as e:                             # never let this stop the Danger Zone building
        print("DZ alts skipped (%s)" % e)
    from collections import Counter
    print("Danger Zone top %d: %s | windows %s" % (len(d["rows"]), dict(Counter(r["site"] for r in d["rows"])),
          dict(Counter("<7d" if r["days"] < 7 else "<31d" if r["days"] < 31 else "1-3m" if r["days"] < 91 else "3-6m" for r in d["rows"]))))
    json.dump(d, open(path, "w"), separators=(",", ":"))


if __name__ == "__main__":
    main(*sys.argv[1:])
