#!/usr/bin/env python3
"""Dec 23 (James): the FULL official rules of the pairs we compare -> rules_text.json, for the twice-a-day rules check.

The checker can't open polymarket.com or kalshi.com, but this job already reads both sites' public feeds, rules included.
Kept: every pair with Alpha Arcade, and Polymarket-Kalshi pairs 2c+ apart, biggest difference first. The rules are the exact
outcome's own. "since" = when that wording was first seen, so a rule that changes after a check stands out.
"""
import hashlib
import json
from datetime import datetime, timezone

MAX_ROWS, MIN_DIFF = 150, 2.0


def find(events, x, lab):
    c = [e for e in events if e.get("url") == x.get("url") and x.get("title") in (None, e.get("title"))]   # Alpha rows carry no title
    return next((e for e in c if lab in (e.get("outcomes") or {})), c[0] if c else None)


def build(rows, alpha, sites, now=None, path="rules_text.json", board="gaps.json"):
    now = now or datetime.now(timezone.utc)
    day = now.strftime("%Y-%m-%d")
    try:
        old = json.load(open(path, encoding="utf-8")).get("pairs") or {}
    except Exception:
        old = {}
    pools = dict(sites, alpha=alpha)
    pick = []
    for r in rows:
        ps = [v for v in (r.get("prices") or {}).values() if v is not None]
        diff = max(ps) - min(ps) if len(ps) > 1 else 0
        if r.get("label") == "SAME" and ("alpha" in r["sites"] or diff >= MIN_DIFF):
            pick.append((diff, r))
    pick.sort(key=lambda t: -t[0])
    # the board itself first (gaps.json from the last run): the Gap Scanner can list another date or name of the same question
    try:
        b = json.load(open(board, encoding="utf-8"))
        rows_now = (b.get("gaps") or []) + (b.get("alpha_side") or [])
    except Exception:
        rows_now = []
    by = {}
    for r in rows:
        by.setdefault(r["title"], r)
    first, seen = [], {"%s|%s" % (r["title"], r.get("outcome")) for _, r in pick}
    for g in rows_now:
        r = by.get(g.get("title"))
        if r and "%s|%s" % (g["title"], g.get("outcome")) not in seen:
            first.append((99, dict(r, outcome=g.get("outcome"), sites={s: dict(x, matched_outcome=g.get("outcome")) for s, x in r["sites"].items()})))
    pick = first + pick
    out, miss = {}, 0
    for diff, r in pick[:MAX_ROWS]:
        key, st = "%s|%s" % (r["title"], r.get("outcome")), {}
        for s, x in r["sites"].items():
            lab = x.get("matched_outcome") or r.get("outcome")
            e = find(pools.get(s) or [], x, lab)
            rr, own = (e or {}).get("rr") or {}, lab
            if e and lab not in rr:                       # Dec 27: Kalshi calls "December 31, 2027" "Before 2028". The market id settles which one it is
                tid = (x.get("book") or {}).get(lab)
                own = next((k for k, t in (e.get("book") or {}).items() if tid and t == tid), lab)
            txt = rr.get(own) or (e or {}).get("rules") or ""
            if not txt:
                miss += 1
                continue
            h = hashlib.sha1(txt.encode()).hexdigest()[:10]
            o = ((old.get(key) or {}).get("sites") or {}).get(s) or {}
            st[s] = {"title": (e or {}).get("title"), "outcome": lab, "url": x.get("url"), "rules": txt, "hash": h,
                     "exact": bool(rr.get(own)), "cut": s == "alpha" and len(txt) >= 1990,
                     "since": o.get("since", day) if o.get("hash", h) == h else day,
                     "changed": day if o and o.get("hash") != h else o.get("changed")}
        out[key] = {"sites": st}
    if out and out != old:                                # only written when something changed
        json.dump({"updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "about": "Full rules from each site's own public feed, for our rules check. "
                   "cut = Alpha's feed stops at 2,000 characters.", "pairs": out}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    print("Rules text: %d pairs, %d without rules, %d KB" % (len(out), miss, len(json.dumps(out)) // 1024))
    return out
