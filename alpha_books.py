#!/usr/bin/env python3
"""Dec 30 (James: "fix the Alpha price"): an Alpha Arcade price is shown only when somebody is there to trade with.
"US military action against Cuba by December 31, 2026?" still said 16c after the strike: the last trade, with an empty order book.

First step of "Update markets". Reads the public on-chain order book of every Alpha answer that has a price (fillable._alpha_yes, about
15 seconds, no Alpha API call) and cleans alpha_live.json FOR THIS RUN ONLY, so every page follows without a rule of its own:
  - the market has ended, or the answer's own date has passed ("November 7") -> no price
  - no order on either side (read twice)                              -> no price
  - orders on one side only, and the price is 10c+ away from them     -> no price
  - orders on both sides, 20c+ apart                                  -> no price
  - orders on both sides, but the price is 5c+ outside them           -> the middle of the real orders
A book that can't be read keeps its price. If over 20% can't be read, nothing is changed. save_run.sh puts the original file back.
Prints counts and prices only. Nothing about who placed an order is read or kept."""
import hashlib
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

EMPTY = "alpha_empty.json"
FAR, WIDE, OUT = 10.0, 20.0, 5.0      # cents. FAR is the Gap Scanner's own "within 10 cents"


def judge(p, bid, ask):
    """price in cents, best bid / ask in cents or None -> (new price or None, why)"""
    if bid is None and ask is None:
        return None, "empty"
    if bid is None or ask is None:
        return (None, "far from the only offer") if abs(p - (ask if bid is None else bid)) >= FAR else (p, None)
    if ask - bid >= WIDE:
        return None, "too wide"
    if p < bid - OUT or p > ask + OUT:
        return round((bid + ask) / 2, 2), "moved to the real orders"
    return p, None


def over(label, made, now):
    """True when the answer is a date that has passed. No year in it: the first such date after the market was made."""
    x = re.fullmatch(r"([A-Z][a-z]+ \d{1,2})(?:, (\d{4}))?", str(label or "").strip())
    if not x:
        return False
    y = datetime.fromtimestamp(made or now, timezone.utc).year
    for yr in ([int(x[2])] if x[2] else [y, y + 1]):
        try:
            t = datetime.strptime("%s, %d" % (x[1], yr), "%B %d, %Y").replace(tzinfo=timezone.utc).timestamp() + 29 * 3600      # 11:59 PM ET
        except ValueError:
            return False
        if x[2] or t >= (made or now):
            return t < now
    return False


def read(app):
    import fillable
    for k in range(3):
        try:
            asks, bids = fillable._alpha_yes(app)
            return (bids[0][0] * 100 if bids else None, asks[0][0] * 100 if asks else None)
        except Exception:
            time.sleep(1 + k)
    return "failed"


def key(app):
    return hashlib.sha1(str(app).encode()).hexdigest()[:12]


def remember(seen, now, f=EMPTY):
    """Dec 31 (James): since when a book has had no order at any of our checks, for the "Needs a trader" list (alpha_desk.py), which waits
    3 days. The clock starts again when an order shows up, or when we haven't looked for 6 hours. Keys are hashes, so the file itself is no list."""
    try:
        old = json.load(open(f))
    except Exception:
        old = {}
    was, fresh, out = old.get("e") or {}, now - (old.get("t") or 0) < 6 * 3600, {}
    for a, g in seen:
        k = key(a)
        if g == (None, None):
            out[k] = was[k] if fresh and k in was else round(now)
        elif g == "failed" and fresh and k in was:
            out[k] = was[k]
    json.dump({"t": round(now), "e": out}, open(f, "w"), separators=(",", ":"))


def clean(d, read=read, now=None):
    now = now or time.time()
    ended = [o for m in d.get("markets") or [] if 0 < (m.get("endTs") or 0) / 1000 <= now for o in m.get("options") or [] if o.get("yesProb") is not None]
    opts = [(m, o) for m in d.get("markets") or [] if (m.get("endTs") or 0) / 1000 > now for o in m.get("options") or []
            if o.get("yesProb") is not None and (o.get("marketAppId") or m.get("marketAppId"))]
    app = lambda x: x[1].get("marketAppId") or x[0].get("marketAppId")
    with ThreadPoolExecutor(8) as p:
        got = list(p.map(lambda x: read(app(x)), opts))
        again = [i for i, g in enumerate(got) if g == (None, None)]        # an order can be cancelled and put back within seconds
        for i, g in zip(again, p.map(lambda i: read(app(opts[i])), again)):
            got[i] = g
    bad, n = sum(g == "failed" for g in got), {}
    if not opts or bad > len(opts) * .2:
        print("Alpha books: %d of %d not read, prices left as they are" % (bad, len(opts)))
        return 0
    remember([(app(x), g) for x, g in zip(opts, got)], now)
    for o in ended:
        o["yesProb"] = o["noProb"] = None
    if ended:
        n["the market has ended"] = len(ended)
    for (m, o), g in zip(opts, got):
        if g == "failed":
            continue
        old = o["yesProb"] / 1e4
        new, why = (None, "its date has passed") if over(o.get("label"), (m.get("createdAt") or 0) / 1000, now) else judge(old, *g)
        if not why:
            continue
        n[why] = n.get(why, 0) + 1
        o["yesProb"] = None if new is None else round(new * 1e4)
        o["noProb"] = None if new is None else 1000000 - o["yesProb"]
        if why != "empty":
            print("  Alpha price | %s | %s | %.1f -> %s (%s)" % ((m.get("title") or "")[:50], (o.get("label") or "")[:24], old, new, why))
    print("Alpha books: %d prices checked, %d not read, %s" % (len(opts), bad, n))
    return sum(n.values())


if __name__ == "__main__":
    f = sys.argv[1] if len(sys.argv) > 1 else "alpha_live.json"
    d = json.load(open(f, encoding="utf-8"))
    if clean(d):
        json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
