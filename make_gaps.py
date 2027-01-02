# Alpha Intel Desk: Gap Scanner + Catalyst Calendar data.
# Reads matches.json (from match_markets.py) and catalysts.json (hand-kept list of scheduled events).
# Writes gaps.json  (price gaps after estimated fees, no sports, strict filters: all-3-site gaps first, then top 10 two-site)
#    and calendar.json (next scheduled catalysts + big non-sports markets resolving soon).
# Wording rule: "price gap after fees" - never "guaranteed" or "arbitrage", no trade instructions.
import rules_check
import settle_date
import json
import re
from datetime import datetime, timezone, timedelta

f = "%Y-%m-%dT%H:%M:%SZ"
n = datetime.now(timezone.utc)
NOTE = ("Matches are automatic. Always check each site's rules before you trade. "
        "Fees are estimates; prices are midpoints and don't include the bid/ask spread.")

# ---------- filters (tune here) ----------
MIN_PRICE, MAX_PRICE = 2, 98          # skip near-certain outcomes: tiny prices are noisy
MAX_RAW_GAP = 35                      # bigger usually means a stale or mismatched market
FLIP_GAP, FLIP_SUM = 20, 6            # Nov 19: a 20¢+ gap whose two prices add up to 94-106 is a Yes/No flip
LONGSHOT = 10                         # if the lower price is under 10 cents...
MAX_RATIO = 3                         # ...the higher one can't be more than 3x it (thin/stale book)
MIN_NET_GAP = 1.0                     # points left after estimated fees
MIN_VOLUME = {"alpha": 50, "polymarket": 5000, "kalshi": 500}   # $ / $ / contracts traded
MAX_SPREAD = 10                       # Nov 14: cents between best bid and ask; wider = the midpoint is not a price anyone can trade
MIN_HOURS_LEFT = 2                    # markets about to close move too fast to compare
TOP = 12                              # Dec 1 (owner): 10 -> 12 so the extra Alpha rows don't push out Polymarket-Kalshi gaps
MIN_ALPHA_ROWS = 6                    # Alpha Arcade is our edge: keep up to this many Alpha rows (2c+ after fees) in the top 12 (Dec 1: 4 -> 6)
# owner, Nov 8: gaps priced on ALL THREE sites come first (tagged all3); two-site gaps fill in after them,
# so the homepage box is always full and the full page shows "On all 3 sites" then "More price gaps (2 sites)".

SPORT_TAGS = ("sport", "esports", "soccer", "football", "nfl", "nba", "mls", "nhl", "mlb", "ufc",
              "tennis", "f1", "golf", "league", "copa", "serie", "efl", "counter-strike")
NAMES = {"alpha": "Alpha Arcade", "polymarket": "Polymarket", "kalshi": "Kalshi"}


def is_sports(cats):
    # Jan 1: short league names as whole words only ("Military Conflict" contains "nfl", "TV series" contains "serie")
    return any(any((re.search(r"(?<![a-z])" + t + r"(?![a-z])", (c or "").lower()) if len(t) <= 3 or t == "serie" else t in (c or "").lower())
                   for t in SPORT_TAGS) for c in cats)


def fee_rate(site, row):
    """Taker fee rate r; fee per $1 contract = r * p * (1 - p).
    Nov 15: the fee the site publishes for this market comes first (matches.json "fr" = [rate, exponent]);
    the estimates below are only the fallback. All published exponents are 1 today; fee_pts() warns if not."""
    own = (row["sites"].get(site) or {}).get("fr")
    if own:
        if float(own[1]) != 1:
            print("Fees: %s publishes exponent %s on %s - using the rate with exponent 1" % (site, own[1], row.get("title", "")[:40]))
        return float(own[0])
    if site == "kalshi":
        return 0.07
    if site == "alpha":
        fb = row["sites"]["alpha"].get("fee")
        return (fb / 1e6) if fb else 0.07          # feeBasePercent 70000 -> 0.07 (estimate)
    cats = " ".join(row.get("categories") or []).lower()  # Polymarket fees from Nov 20, 2026: 0.01 or 0.05 by category
    if "geopolitic" in cats:
        return 0.0
    if "combo" in cats or "parlay" in cats:
        return 0.05
    if "crypto" in cats:                           # BTC 5/15-min up/down 0.05, all other crypto 0.01
        t = row.get("title", "").lower()
        return 0.05 if "up or down" in t and any(k in t for k in ("5 min", "15 min", "5m", "15m")) else 0.01
    if any(k in cats for k in ("sport", "election", "primar")):
        return 0.05
    if any(k in cats for k in ("politic", "econom", "culture", "weather", "mention")):
        return 0.01
    return 0.05                                    # finance, tech, other/general


def fee_pts(r, price_pct):
    p = price_pct / 100
    return 100 * r * p * (1 - p)


RANK = {"match": 0, "similar": 1, "unknown": 2, "differ": 3}


def site_pairs(row, ps):
    """Dec 19 (owner): each pair of sites with a price: buy YES on the cheaper, NO on the dearer, gap after fees, grade.
    The page shows a visitor the best pair among the sites they trade on."""
    out, ks = [], [k for k in ("polymarket", "kalshi", "alpha") if ps.get(k) is not None]
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            a, b = sorted((ks[i], ks[j]), key=lambda k: ps[k])
            fa, fb = fee_pts(fee_rate(a, row), ps[a]), fee_pts(fee_rate(b, row), ps[b])
            gr = fine_grade(row, a, b)
            out.append({"buy": a, "sell": b, "raw": round(ps[b] - ps[a], 1), "fees": round(fa + fb, 1), "net": round(ps[b] - ps[a] - fa - fb, 1),
                        "fee_low": round(fa, 2), "fee_high": round(fb, 2), "rate_low": fee_rate(a, row), "rate_high": fee_rate(b, row),
                        "grade": gr[0], "fine": gr[1]})
    return out


def fine_grade(row, lo, hi):
    """Fine-print checks for the two sites in a gap (Nov 10). Grade A = sources named on both and the same,
    cancel rules consistent; B = passed every check we can run, but read the rules (source not named / differs in outlet)."""
    fps = [row["sites"][x].get("fine") for x in (lo, hi) if x != "alpha" and row["sites"][x].get("fine")]
    if not fps:
        return None, None
    src = max((f["src"] for f in fps), key=RANK.get)
    srcs = sorted({n for f in fps for n in f["srcs"]})
    void = "check" if any(f["void"] == "check" for f in fps) else "same" if all(f["void"] == "same" for f in fps) else "none"
    note = next((f["note"] for f in fps if f.get("note")), None)   # Dec 12 (owner): a known rules difference (award ties,
    grade = "A" if src == "match" and void != "check" and not note else "B"   # election results, joint winners)
    fine = {"src": src, "srcs": srcs[:4], "void": void}
    if note:
        fine["note"] = note
    if fps and all(f.get("twin") for f in fps):
        fine["twin"] = True                             # Nov 14: same rules text on both sites
    return grade, fine


CHECK_DAYS = 14                          # Dec 20 (owner): a rules check counts for 2 weeks, then the daily check redoes it


def mark_checked(gaps_list):
    """Dec 20 (owner): gaps whose rules a person/Claude read on both sites and found the same question get
    g["checked"] = "YYYY-MM-DD". verified_pairs.json: {"<title>|<outcome>": {"date", "sites": [..], "note"}}, written by the
    every-other-day Gap Scanner check. A check covers only the sites it read, and runs out after CHECK_DAYS."""
    try:
        ver = json.load(open("verified_pairs.json")).get("pairs", {})
    except Exception:
        return
    # Dec 21 (owner): "different" covers every date/outcome of that question (the wording is the event's, not one date's), for
    # the sites that were read. An outcome with its own entry keeps its own verdict; "only": true limits a verdict to its outcome.
    fam = {}
    for k, v in ver.items():
        if v.get("result") == "different" and not v.get("only"):
            fam.setdefault(k.rsplit("|", 1)[0], v)
    for x in gaps_list:
        v = ver.get(x["title"] + "|" + x["outcome"])
        f = fam.get(x["title"])
        pair = {(x.get("low") or {}).get("site"), (x.get("high") or {}).get("site")}
        own = v and (v.get("result") != "same" or pair <= set(v.get("sites") or []))   # Dec 23: a "same" for two sites says nothing about the third
        if not own and f and (pair <= set(f.get("sites") or []) or f.get("odd") in pair):
            v = f
        if v and v.get("result") == "different":
            x["rules_differ"] = v.get("note") or "rules read: different questions"
            continue
        if not v or v.get("result") != "same":
            continue
        try:
            age = (n - datetime.strptime(v["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)).days
        except Exception:
            continue
        sites = {(x.get("low") or {}).get("site"), (x.get("high") or {}).get("site")}
        if age <= CHECK_DAYS and sites <= set(v.get("sites") or []):
            x["checked"] = v["date"]
            x["checked_sites"] = sorted(v["sites"])
            if v.get("card"):
                x["check_note"] = v["card"]          # Dec 21 (owner): a wording difference visitors should see on the card


def fair_price(row, ps):
    """Fair price estimate (Nov 10): each site's price weighted by dollars traded there.
    Kalshi volume is in contracts, so it's converted at that price. Deep markets count more."""
    w = {}
    for site, p in ps.items():
        v = row["sites"][site].get("volume") or 0
        w[site] = v * p / 100 if site == "kalshi" else v
    tot = sum(w.values())
    return round(sum(ps[x] * w[x] for x in ps) / tot, 1) if tot > 0 else None


COMBO = re.compile(r"\s&\s|\bparlay\b|\bcombo\b", re.I)      # Nov 13: two events in one question


def alpha_traded_48h():
    """URLs of Alpha Arcade markets that traded in the last 48 h (from alpha_trades.json); None if no record yet."""
    try:
        st = json.load(open("alpha_trades.json"))
    except Exception:
        return None
    now = n.timestamp()
    return {u for u, x in st.items() if now - x.get("last", 0) <= 48 * 3600}


def brackets_ok(row):
    """Nov 13: if the two sites disagree by more than 40¢ on ANY outcome of the same market, the outcomes were
    paired wrong (e.g. Picasso: Polymarket "<$40m" 8.6¢ vs Kalshi 87.5¢ - Kalshi uses "above $X" thresholds),
    so the pair isn't the same contract and none of its gaps are real."""
    sites = [x.get("outcomes") or {} for x in row["sites"].values()]
    for i, a in enumerate(sites):
        for b in sites[i + 1:]:
            for o, p in a.items():
                q = b.get(o)
                if p is not None and q is not None and abs(p - q) > 40:
                    return False
    return True


LEAN_MIN, LEAN_SHARE, LEAN_CENTS = 4, 0.75, 5


def lean_ok(row):
    """Nov 14: two sites that list the same names but one is higher on nearly all of them (4+ shared outcomes,
    75%+ leaning the same way, typical difference 5 cents or more) are not pricing the same contract: the rules or
    the deadline differ across the whole event, or one market is too new to have real prices. None of its gaps count.
    (e.g. "Who will leave Trump Administration before 2028?": Kalshi higher on 9 of 10 names, by 10 cents typically)"""
    sites = [x.get("outcomes") or {} for x in row["sites"].values()]
    for i, a in enumerate(sites):
        for b in sites[i + 1:]:
            d = sorted(b[o] - p for o, p in a.items() if p is not None and b.get(o) is not None)
            if len(d) < LEAN_MIN:
                continue
            one_way = max(sum(x >= 2 for x in d), sum(x <= -2 for x in d)) / len(d)
            mid = (d[len(d) // 2] + d[(len(d) - 1) // 2]) / 2
            if one_way >= LEAN_SHARE and abs(mid) >= LEAN_CENTS:
                return False
    return True


_BOOKS = {}
ALPHA_RESERVED_MIN = 2.0               # Nov 21 (owner): an Alpha gap only gets the reserved spot at 2c+ after fees
MIN_TOP_FILL = 100                     # Dec 1 (owner): the top gap must be fillable for $100+ at real prices
MIN_BOOK_USD = 10                      # Nov 21: Alpha book price must have at least $10 of orders behind it


def alpha_book_mid(alpha, outcome):
    """Nov 21 (owner: the same Alpha gap sat on the board for days): Alpha's feed price can stay frozen even
    after trades, so check it against the real on-chain order book (fillable._alpha, as the Danger Zone does).
    -> midpoint of the best Yes bid and ask with $10+ behind each, in cents; False = no buyer or no seller, or wider than
    MAX_SPREAD (no real price); None = book could not be read (keep the feed price)."""
    app = (alpha.get("apps") or {}).get(outcome)
    if not app:
        return None
    if app not in _BOOKS:
        try:
            from fillable import _alpha
            _BOOKS[app] = _alpha(app)
        except Exception as err:
            print("  Alpha book read failed | %s | %s" % (outcome[:30], err))
            _BOOKS[app] = None
    b = _BOOKS[app]
    if b is None:
        return None
    def level(orders, bid=False):                   # first price with $10+ behind it (a $1 order is not a price)
        tot = 0.0
        for px, q in orders:
            # Dec 22 (owner): a 7¢ bid for 100 shares is $7 to its owner but $93 to whoever trades against it: count the larger
            tot += (max(px, 1 - px) if bid else px) * q
            if tot >= MIN_BOOK_USD:
                return 100 * px
        return None
    bid, ask = level(b["yes"], True), level(b["ask_yes"])
    if bid is None or ask is None:
        return False
    if ask - bid > MAX_SPREAD or ask < bid:
        return False
    return round((bid + ask) / 2, 1)


def gaps(matches, alpha_fresh):
    out = []
    live = alpha_traded_48h()
    skipped = {"combo": 0, "alpha_idle": 0, "brackets": 0, "wide": 0, "lean": 0, "flip": 0, "alpha_book": 0}
    for row in matches:
        if is_sports(row.get("categories") or []):
            continue
        if COMBO.search(row.get("title") or ""):
            skipped["combo"] += 1
            continue
        if not brackets_ok(row):
            skipped["brackets"] += 1
            continue
        if not lean_ok(row):
            skipped["lean"] += 1
            continue
        try:
            left = (datetime.strptime(settle_date.latest(row), f).replace(tzinfo=timezone.utc) - n).total_seconds() / 3600
        except (KeyError, ValueError):
            continue
        if left < MIN_HOURS_LEFT:
            continue
        # every site's price for every outcome: {outcome: {site: price}}
        table = {}
        for site, x in row["sites"].items():
            if site == "alpha" and not alpha_fresh:
                continue
            if site == "alpha" and live is not None and x.get("url") not in live:
                skipped["alpha_idle"] += 1
                continue                               # Nov 13: no trade in 48 h, its price is stale
            if site != "alpha" and (x.get("label") != "SAME" or x.get("flags")):
                continue                               # each site's match must be SAME with no warnings
            if (x.get("volume") or 0) < MIN_VOLUME[site]:
                continue
            for o, p in (x.get("outcomes") or {}).items():
                sp = (x.get("spread") or {}).get(o)
                if sp is not None and sp > MAX_SPREAD:
                    skipped["wide"] += 1
                    continue                           # Nov 14: bid and ask too far apart to trust the midpoint
                if p is not None and MIN_PRICE <= p <= MAX_PRICE:
                    table.setdefault(o, {})[site] = p
        for o, ps in table.items():                     # Nov 21: Alpha price = real order book midpoint
            if "alpha" in ps and len(ps) >= 2:
                q = alpha_book_mid(row["sites"]["alpha"], o)
                if q is False:
                    del ps["alpha"]
                    skipped["alpha_book"] += 1
                    print("  Alpha no real book | %s | %s (feed %s)" % (row["title"][:40], o[:20], ps.get("alpha")))
                elif q is not None:
                    if abs(q - ps["alpha"]) >= 2:
                        print("  Alpha book mid %s vs feed %s | %s | %s" % (q, ps["alpha"], row["title"][:40], o[:20]))
                    ps["alpha"] = q
        best = None
        for o, ps in table.items():
            if len(ps) < 2:
                continue
            lo = min(ps, key=ps.get)
            hi = max(ps, key=ps.get)
            raw = ps[hi] - ps[lo]
            if raw > MAX_RAW_GAP:
                continue
            if raw >= FLIP_GAP and abs(ps[lo] + ps[hi] - 100) <= FLIP_SUM:
                skipped["flip"] += 1
                continue                               # Nov 19: big gap but the prices add to ~100 = opposite sides
            if ps[lo] < LONGSHOT and ps[hi] > MAX_RATIO * ps[lo]:
                continue                               # long shot on one site, not on the other: thin book
            f_lo, f_hi = fee_pts(fee_rate(lo, row), ps[lo]), fee_pts(fee_rate(hi, row), ps[hi])
            fees = f_lo + f_hi
            net = raw - fees
            three = len(ps) == 3
            end = settle_date.settle(row["title"], o, row["close"])
            if (datetime.strptime(end, f).replace(tzinfo=timezone.utc) - n).total_seconds() / 3600 < MIN_HOURS_LEFT:
                continue                               # Dec 27: this option settles too soon, whatever the event's own date says
            if net >= MIN_NET_GAP and (best is None or (three, net) > (best["all3"], best["net"])):
                best = {"title": row["title"], "outcome": o, "close": end, "row_close": row["close"],   # row_close = the whole market's date: finds its row in matches.json
                        "prices": {s: ps.get(s) for s in ("polymarket", "kalshi", "alpha")},
                        "low": {"site": lo, "name": NAMES[lo], "price": ps[lo], "url": row["sites"][lo]["url"]},
                        "high": {"site": hi, "name": NAMES[hi], "price": ps[hi], "url": row["sites"][hi]["url"]},
                        "urls": {s: x["url"] for s, x in row["sites"].items()},
                        "volumes": {s: x.get("volume") for s, x in row["sites"].items()},
                        "volumes24": {s: x.get("volume24h") for s, x in row["sites"].items()},
                        "raw": round(raw, 1), "fees": round(fees, 1), "net": round(net, 1), "all3": three,
                        "fee_low": round(f_lo, 2), "fee_high": round(f_hi, 2),
                        "fair": fair_price(row, ps),
                        "grade": fine_grade(row, lo, hi)[0], "fine": fine_grade(row, lo, hi)[1],
                        "rate_low": fee_rate(lo, row), "rate_high": fee_rate(hi, row),
                        "category": (row.get("categories") or ["Other"])[0],
                        # Dec 19 (owner): every pair of sites on this outcome, for the Gap Scanner's "I trade on" picker
                        "pairs": site_pairs(row, ps)}
        if best:
            out.append(best)
    print("Gaps: left out %d combo markets, %d bracket mismatches, %d idle Alpha Arcade prices (no trade in 48h), "
          "%d prices with a bid/ask wider than %d cents, %d events where one site is higher on nearly every outcome"
          % (skipped["combo"], skipped["brackets"], skipped["alpha_idle"], skipped["wide"], MAX_SPREAD, skipped["lean"]))
    print("Gaps: left out %d Alpha Arcade prices with no real buyer/seller within %d cents (on-chain book)"
          % (skipped["alpha_book"], MAX_SPREAD))
    print("Gaps: left out %d likely Yes/No flips (gap %d¢+, prices add to ~100)" % (skipped["flip"], FLIP_GAP))
    out.sort(key=lambda g: -g["net"])
    three = [g for g in out if g["all3"]]              # every all-three-sites gap, always shown first
    rest = [g for g in out if not g["all3"]]
    has_a = [g for g in rest if g["prices"].get("alpha") is not None]
    keep = [g for g in has_a if g["net"] >= ALPHA_RESERVED_MIN][:MIN_ALPHA_ROWS]   # Nov 21 (owner): reserved spot needs 2c+
    keep += [g for g in rest if g not in keep][:TOP - len(keep)]
    keep.sort(key=lambda g: -g["net"])
    return three + keep


def history_dates():
    """Anniversaries and past black swans from warroom_config.json (the same dates the War Room scores), placed
    on their next date in the calendar window as all-day HISTORY events."""
    try:
        cfg = json.load(open("warroom_config.json"))
    except Exception:
        return []
    NAMES = {"gulf": "Iran & the Gulf", "levant": "Israel, Gaza & Lebanon", "redsea": "Red Sea & Yemen", "ukraine": "Ukraine & Russia",
             "taiwan": "Taiwan Strait", "korea": "Korean Peninsula", "southasia": "India & Pakistan", "caribbean": "Venezuela & the Caribbean", "cuba": "Cuba & the Florida Straits"}
    rows = [(x["md"], "Anniversary: " + x["what"], hid, "Anniversary in the Intel Hub's %s region. Dates like this can bring "
             "protests, speeches, drills or attacks; the Intel Hub adds a little heat to the region around it." % NAMES.get(hid, hid), 1)
            for hid, xs in (cfg.get("dates") or {}).items() for x in xs]
    rows += [(x["md"], "Black swan on this date, %s: %s" % (x["year"], x["what"]), x.get("hotspot"),
              "A past market or world shock on this date. History doesn't repeat on schedule, but traders remember."
              + (" Counts toward the Intel Hub's %s score." % NAMES.get(x["hotspot"], x["hotspot"]) if x.get("hotspot") else ""), 2)
             for x in cfg.get("black_swans") or []]
    out = []
    for md, name, hid, note, imp in rows:
        mo, dd = map(int, md.split("-"))
        for y in (n.year, n.year + 1):
            try:
                when = datetime(y, mo, dd, 5, tzinfo=timezone.utc)          # midnight US Eastern
            except ValueError:
                continue
            if n - timedelta(hours=19) <= when <= n + timedelta(days=45):
                out.append({"date": when.strftime(f), "name": name, "source": "", "kind": "scheduled", "cat": "history",
                            "note": note, "end": None, "allday": True, "est": False, "impact": imp, "links": None, "market": None})
    return out


def calendar(matches):
    """Scheduled catalysts (catalysts.json) + big non-sports markets resolving in the next 14 days."""
    try:
        cats = json.load(open("catalysts.json"))["events"]
    except Exception as err:
        print("Calendar: no catalysts.json -", err)
        cats = []
    pool = [m for m in matches if not is_sports(m.get("categories") or [])]
    try:                                             # each site's own market per event (match_markets.py)
        direct = json.load(open("cal_links.json"))["links"]
    except Exception:
        direct = {}

    def market_card(m):
        ps = {s: m["prices"].get(s) for s in ("polymarket", "kalshi", "alpha")}
        live = [v for v in ps.values() if v is not None]
        return {"title": m["title"], "outcome": m["outcome"], "prices": ps,
                "urls": {s: x["url"] for s, x in m["sites"].items()}, "label": m.get("label"),
                "coiled": bool(live) and any(40 <= v <= 60 for v in live)}

    items = []
    for c in cats:
        try:
            when = datetime.strptime(c["date"], f).replace(tzinfo=timezone.utc)
        except (KeyError, ValueError):
            continue
        try:
            last = datetime.strptime(c["end"] + "T23:59:59Z", f).replace(tzinfo=timezone.utc) if c.get("end") else when
        except ValueError:
            last = when
        if c.get("allday"):
            last = max(last, when + timedelta(hours=14))   # all-day events stay up for the rest of that day
        if not (last >= n - timedelta(hours=2) and when <= n + timedelta(days=45)):
            continue
        keys = [k.lower() for k in c.get("keys", [])]
        linked = [m for m in pool if any(k in m["title"].lower() for k in keys)]
        def near(m):                                 # markets that settle near the event first, then by volume
            try:
                d = abs((datetime.strptime(m["close"], f).replace(tzinfo=timezone.utc) - when).days)
            except (KeyError, ValueError):
                d = 999
            return (d > 10, -len(m["sites"]), -sum((x.get("volume") or 0) for s, x in m["sites"].items() if s != "kalshi"))
        linked.sort(key=near)
        items.append({"date": c["date"], "name": c["name"], "source": c.get("source", ""), "kind": "scheduled",
                      "cat": c.get("cat", "econ"), "note": c.get("note", ""), "end": c.get("end"),
                      "allday": bool(c.get("allday")), "est": bool(c.get("est")), "impact": int(c.get("impact", 1)),
                      "links": direct.get(c["date"] + "|" + c["name"]),
                      "market": None if direct.get(c["date"] + "|" + c["name"]) else (market_card(linked[0]) if linked else None)})
    items += history_dates()                         # Nov 24 (owner): every War Room date + black swan on the calendar
    try:                                             # Dec 23 (owner): movie score days, one line per day (movies.py)
        by = {}
        for x in json.load(open("movies.json", encoding="utf-8")).get("scores") or []:
            if x.get("close"):
                by.setdefault(x["close"], []).append(x["film"])
        for d, films in by.items():
            when = datetime.strptime(d, f).replace(tzinfo=timezone.utc)
            if n - timedelta(hours=2) <= when <= n + timedelta(days=45):
                items.append({"date": d, "name": "Movie scores settle: " + ", ".join(films[:3]) + (" + %d more" % (len(films) - 3) if len(films) > 3 else ""),
                              "source": "", "kind": "scheduled", "cat": "fyi", "note": "Rotten Tomatoes score markets settle. See what traders expect in the Intel Hub's Movies box.",
                              "end": None, "allday": False, "est": False, "impact": 1, "links": None, "market": None})
    except Exception as err:
        print("Calendar: no movie dates -", err)
    res = []
    for m in pool:                                   # markets that resolve in the next 2 weeks, on 2+ sites
        try:
            when = datetime.strptime(m["close"], f).replace(tzinfo=timezone.utc)
        except (KeyError, ValueError):
            continue
        if any(k in " ".join(m.get("categories") or []).lower()
               for k in ("entertain", "culture", "pop", "music", "movie", "film", "tv", "netflix", "celebr", "award")):
            continue                                 # chart/awards markets aren't market-moving events
        live = [v for v in m["prices"].values() if v is not None]
        if not any(8 <= v <= 92 for v in live):
            continue                                 # already decided (99c): not worth a calendar slot
        if n <= when <= n + timedelta(days=14) and len(m["sites"]) >= 2:
            vol = sum((x.get("volume") or 0) for s, x in m["sites"].items() if s != "kalshi")
            res.append((vol, {"date": m["close"], "name": "Resolves: " + m["title"], "kind": "resolves",
                              "cat": "resolves", "impact": 1, "market": market_card(m)}))
    res.sort(key=lambda r: -r[0])
    items += [r[1] for r in res[:20]]                # the 20 busiest settling markets
    items.sort(key=lambda i: i["date"])
    return items


def add_also(matches):
    """For each mover, the matched market's price on the other two sites (same outcome), from matches.json."""
    mv = json.load(open("movers.json"))
    found = 0
    for x in mv.get("movers", []):
        if x.get("also"):                              # Nov 12: matcher already found it (mover_cross)
            found += 1
            continue
        x["also"] = {}
        for row in matches:
            me = row["sites"].get(x["site"])
            if not me or me.get("url") != x["url"]:
                continue
            outs = me.get("outcomes") or {}
            if x["site"] == "alpha":
                key = x["outcome"] if x["outcome"] in outs else None
            else:                                      # other sites: find the Alpha-side label with this price
                key = next((l for l, p in outs.items() if p is not None and abs(p - x["price"]) < 0.05), None)
            if key is None and x["outcome"] == "Yes" and len(outs) == 1:
                key = next(iter(outs))
            if key is None:
                continue
            for s, other in row["sites"].items():
                if s != x["site"] and other.get("label", "SAME") == "SAME" and (other.get("outcomes") or {}).get(key) is not None:
                    x["also"][s] = other["outcomes"][key]
            if x["also"]:
                found += 1
                break
    json.dump(mv, open("movers.json", "w"), indent=1)
    print("Movers: %d of %d also priced on another site" % (found, len(mv.get("movers", []))))


DEADLINE_Q = re.compile(r"\bby\b|\bbefore\b|\buntil\b|\bthrough\b|\bin 20\d\d\b|\bthis (year|month|week)\b|\.\.\.", re.I)


_INSIDE = re.compile(r"\bJames (?:Dec|Jan|chose|ruled|approved|accepted|OK)|pasted by|rules_text|alpha_live|\.json|\bentry\b|\bruling\b|mirrors?\b|[Rr]e-read|stale|empty-book|^Applies to|^Covers every|^Only \$|"
                     r"[Ss]afer option|\baccepted\b|^Ruled |^Dec \d+: different|^Decision|[Dd]o not change back|read in full|\bslug\b|fillable|can still be compared|no gap b")


def plain_note(note, most=300):
    """Dec 31 (owner): the visitor's version of a verified_pairs.json note. Whole sentences only, without our sources and working remarks."""
    t = re.split(r"\s*\bSources?:", note or "")[0]
    t = re.sub(r"\s*\([^()]*(?:owner|ruling|entry|rules_text|same issue)[^()]*\)", "", t)
    out = ""
    for x in re.split(r"(?<=[a-z0-9)'\"%])\. (?=[A-Z0-9'])", t.strip()):
        x = x.strip().rstrip(".")
        if not x or _INSIDE.search(x):
            continue
        if out and len(out) + len(x) > most:
            break
        out += (" " if out else "") + x + "."
    return out if len(out) <= 520 else ""


def add_reads(rows):
    """Dec 31 (owner): show the full reads on the Rules page. Each row gets "read" (which answers we read in full, the verdict, the day, why),
    and the page gets "fake": pairs with different prices that look like a gap but aren't, because the rules differ. -> (fake, how many read)"""
    import private_topics
    ver, by = rules_check.load(), {}
    for k, v in ver.items():
        t, _, o = k.rpartition("|")
        by.setdefault(t, []).append((o, v))
    fake = []
    for r in rows:
        rd = [{"o": o, "r": v["result"], "d": v.get("date"), "why": plain_note(v.get("note")) if v["result"] == "different" else ""} for o, v in by.get(r["title"], [])
              if v.get("result") in ("same", "different") and {r["a"], r["b"]} == set((v.get("sites") or [])) or
              (v.get("result") == "same" and {r["a"], r["b"]} <= set(v.get("sites") or []))]
        if not rd:
            continue
        rd.sort(key=lambda x: (x["r"] != "different", x["o"] != r["outcome"], x["d"] or ""))
        r["read"] = rd[:3]
        on_it = rd[0]["o"] == r["outcome"] or not re.search(r"\b(?:Jan|Feb|Mar|Apr|May|June?|July?|Aug|Sep|Oct|Nov|Dec)[a-z]*\b", rd[0]["why"])      # an explanation about another date stays off this card
        if on_it and rd[0]["r"] == "different" and rd[0]["why"] and None not in r["prices"] and abs(r["prices"][0] - r["prices"][1]) >= 3 and not private_topics.is_private(r["title"], r["outcome"]):
            fake.append({"v": r["volume"], "title": r["title"], "outcome": r["outcome"], "a": r["a"], "b": r["b"], "prices": r["prices"], "urls": r["urls"], "why": rd[0]["why"]})
    fake.sort(key=lambda x: -x["v"])                    # the most traded ones: the ones people run into
    res = [v.get("result") for v in ver.values()]
    return fake[:4], {"same": res.count("same"), "different": res.count("different")}


def rule_risk(matches):
    """Nov 14: Rule Risk (rules.json). One row per matched pair of sites with plain badges for what the two sets of
    rules agree and disagree on. Everything comes from checks the matcher already runs (flags, fine print, the
    scanner's own leave-out rules); nothing here is a new judgement.
    level: differ = the rules are known to differ, check = something could not be confirmed, clear = they line up."""
    rows = []
    for row in matches:
        if is_sports(row.get("categories") or []):
            continue
        sites = row["sites"]
        pairs = [("alpha", s) for s in ("polymarket", "kalshi") if s in sites] if "alpha" in sites else [("polymarket", "kalshi")]
        if row.get("rules_note"):                    # Dec 22: from rules_check.py, only the pair that was read
            pairs = [tuple(row["rules_sites"])]
        lined_up = brackets_ok(row) and lean_ok(row)
        for a, b in pairs:
            x = sites[b]
            fine = x.get("fine") or {}
            bad, warn, ok = [], [], []
            for fl in x.get("flags") or []:
                if fl.startswith("end dates differ"):
                    apart = re.sub(r"(\d)h$", r"\1 hours", fl[len("end dates differ by"):])
                    if fine.get("twin") or not DEADLINE_Q.search((row.get("title") or "") + " " + (row.get("outcome") or "")):
                        # the event decides the answer (an election, a nomination), or the rules are word for word the
                        # same: the date each site lists for closing is housekeeping, not a different contract
                        warn.append(["LISTED END DATES DIFFER", "the sites list closing dates" + apart +
                                     " apart; the event decides the answer, so check each site's cutoff"])
                    else:
                        bad.append(["DEADLINE MISMATCH", "the two sites list end dates" + apart + " apart"])
                elif fl.startswith("resolution sources differ"):
                    bad.append(["SOURCE DIFFERS", fl.replace("resolution sources differ", "they settle from different sources")])
                elif "draw" in fl or "overtime" in fl:
                    bad.append(["TIE RULE DIFFERS", fl])
                else:
                    bad.append(["RULES DIFFER", fl])
            if COMBO.search(row.get("title") or ""):
                bad.append(["COMBO MARKET", "two events in one question rarely mean the same thing on two sites"])
            if not lined_up:
                bad.append(["PRICES DON'T LINE UP", "the two sites disagree across the whole event, which points to different rules"])
            if fine.get("twin"):
                ok.append(["IDENTICAL RULES", "both sites publish the same rules, word for word"])
            elif fine.get("src") == "match":
                ok.append(["SAME SOURCE", ", ".join((fine.get("srcs") or [])[:3]) + " on both"])
            elif fine.get("src") == "differ" and not any(t[0] == "SOURCE DIFFERS" for t in bad):
                bad.append(["SOURCE DIFFERS", ", ".join((fine.get("srcs") or [])[:4])])
            elif fine.get("src") == "similar":
                warn.append(["DIFFERENT OUTLETS", "both use news reports, but not the same ones: " + ", ".join((fine.get("srcs") or [])[:4])])
            elif not fine.get("twin"):
                warn.append(["SOURCE NOT NAMED", "at least one site doesn't say who decides the answer"])
            if fine.get("void") == "check" and not fine.get("twin"):
                warn.append(["CANCEL RULE ON ONE SITE", "only one site says what happens if the event is cancelled"])
            if not bad and not warn and not ok:
                continue
            o = row.get("outcome") or ""
            pa, pb = (sites[a].get("outcomes") or {}).get(o), (x.get("outcomes") or {}).get(o)
            if pa is None and len(sites[a].get("outcomes") or {}) == 1:
                pa = next(iter(sites[a]["outcomes"].values()))
            if row.get("rules_note") and {a, b} == set(row["rules_sites"]):   # Dec 22: read in full, found different
                bad = [t for t in bad if t[0] != "RULES DIFFER"]      # Dec 31: the full read says it better than the automatic flag
                bad.insert(0, ["RULES DIFFER", plain_note(row["rules_note"]) or "we read both sets of rules, and they can pay out differently"])
            if any(t[0] == "RULES DIFFER" for t in bad):      # Dec 31: a card can't say "rules differ" and "identical rules"
                ok = [t for t in ok if t[0] != "IDENTICAL RULES"]
            rows.append({"title": row["title"], "outcome": o, "close": settle_date.settle(row["title"], o, row.get("close")), "a": a, "b": b,
                         "urls": [sites[a]["url"], x["url"]], "prices": [pa, pb],
                         "level": "differ" if bad else "check" if warn else "clear",
                         "bad": bad, "warn": warn, "ok": ok,
                         "volume": round(max(x.get("volume") or 0, sites[a].get("volume") or 0))})
    order = {"differ": 0, "check": 1, "clear": 2}
    rows.sort(key=lambda r: (order[r["level"]], -r["volume"]))
    counts = {k: sum(r["level"] == k for r in rows) for k in order}
    fake, read = add_reads(rows)
    json.dump({"updated": n.strftime(f), "counts": counts, "read": read, "fake": fake, "rows": rows}, open("rules.json", "w"), separators=(",", ":"))
    print("Rule risk: %d pairs | rules differ %d, check %d, clear %d" % (len(rows), counts["differ"], counts["check"], counts["clear"]))


def main():
    try:
        mj = json.load(open("matches.json"))
    except Exception as err:
        print("Gaps: no matches.json -", err)
        return
    try:
        a_up = datetime.strptime(json.load(open("alpha_live.json"))["updated"], f).replace(tzinfo=timezone.utc)
        alpha_fresh = (n - a_up).total_seconds() < 3 * 3600
    except Exception:
        alpha_fresh = False
    g = gaps(mj["matches"], alpha_fresh)
    try:
        rule_risk(mj["matches"] + (mj.get("rules_differ") or []))
    except Exception as err:
        print("Rule risk failed:", err)
    try:                                               # Nov 10: Movers page - same market's price on the other sites
        add_also(mj["matches"])
    except Exception as err:
        print("Movers cross-check failed:", err)
    try:                                               # Nov 10: fillable size from live order books (phase 1, logs first)
        from fillable import add_fillable
        add_fillable(g, mj["matches"])
        # Nov 12: gaps the order books show can't be traded right now ($0 at real prices) drop to the bottom
        g.sort(key=lambda x: (not x.get("all3"), bool(x.get("fill")) and not x["fill"].get("usd")))
    except Exception as err:
        print("Fillable step failed:", err)
    # Nov 29 (owner) STANDING RULE: the day's biggest gap at the top of the homepage (and the Gap Scanner) includes Alpha
    # Arcade whenever it can: the best gap where Alpha is the cheap or the expensive side, at the same 2c+ after fees an
    # Alpha row needs for its reserved spot, and not one the order books show can't be traded right now ($0), goes first.
    # Dec 1 (owner): the top spot goes to the best gap a trader can ACTUALLY take, not the best midpoint gap: it needs
    # $MIN_TOP_FILL+ fillable at real buy/sell prices (when the books were read), and is ranked by the real average gap
    # over that size (fill["avg"]). An Alpha Arcade gap also needs an Alpha trade in the last 24 h (a stale Alpha price
    # can look like a 20c+ gap). Order of the rest of the board is unchanged.
    try:
        last = json.load(open("alpha_trades.json"))
    except Exception:
        last = {}
    def real_gap(x):
        fl = x.get("fill")
        if not fl:
            return x["net"]                            # books not read: midpoint gap after fees is all we have
        return fl["avg"] if fl.get("avg") is not None else fl.get("exec") or 0
    def top_ok(x):
        fl = x.get("fill")
        if "alpha" in ((x.get("low") or {}).get("site"), (x.get("high") or {}).get("site")) \
                and n.timestamp() - (last.get(x["urls"].get("alpha"), {}).get("last") or 0) > 24 * 3600:
            return False                               # Jan 1 (owner): no Alpha trade in 24 h = never the top gap, whichever rule picks it
        return not fl or (fl.get("usd") or 0) >= MIN_TOP_FILL
    mark_checked(g)
    for x in [x for x in g if x.get("rules_differ")]:   # Dec 20: a pair the rules check found to be two different questions
        print("Gaps: removed %s / %s: %s" % (x["title"][:40], x["outcome"][:20], x["rules_differ"]))
        g.remove(x)
    # Dec 21 (owner): the homepage card NEVER shows an unchecked gap. "top" in gaps.json names the gap it may show: rules
    # read on both sites (verified_pairs.json "same") and $MIN_TOP_FILL+ fillable. None = the card says so. The Gap Scanner
    # board still leads with its best gap either way (each row carries its own RULES CHECKED tag, or none).
    confirmed = any(x.get("checked") and top_ok(x) for x in g)
    top_pool = [x for x in g if x.get("checked")] if confirmed else g
    if not confirmed:
        print("Gaps: no confirmed gap for the homepage card (rules-checked on the board: %s)" % (", ".join(
            "%s $%d fillable" % (x["title"][:40], (x.get("fill") or {}).get("usd") or 0) for x in g if x.get("checked")) or "none"))
    al = [x for x in top_pool if "alpha" in ((x.get("low") or {}).get("site"), (x.get("high") or {}).get("site"))
          and x.get("net", 0) >= ALPHA_RESERVED_MIN and top_ok(x)
          and n.timestamp() - (last.get(x["urls"].get("alpha"), {}).get("last") or 0) <= 24 * 3600]
    if al:
        top = max(al, key=real_gap)
        print("Gaps: top gap = Alpha Arcade gap %s / %s, %.1fc after fees, %.1fc at real prices" % (
            top["title"][:40], top["outcome"][:20], top["net"], real_gap(top)))
    else:
        ok = [x for x in top_pool if top_ok(x)]
        fresh = [x for x in g if "alpha" not in ((x.get("low") or {}).get("site"), (x.get("high") or {}).get("site"))
                 or n.timestamp() - (last.get(x["urls"].get("alpha"), {}).get("last") or 0) <= 24 * 3600]
        top = max(ok, key=real_gap) if ok else (fresh[0] if fresh else None)
        print("Gaps: no tradeable Alpha Arcade gap at %.0fc+ after fees; top gap = %s, %.1fc at real prices" % (
            ALPHA_RESERVED_MIN, (top or {}).get("title", "-")[:40], real_gap(top) if top else 0))
    if top:
        g.remove(top)
        g.insert(0, top)
    # Dec 21 (owner): never a blank card. "last_top" = the last gap the homepage card showed, frozen as it was, so the card can
    # show it marked as past when nothing qualifies. Dropped if a later rules check finds the two questions different.
    try:
        last_top = json.load(open("gaps.json")).get("last_top")
        ver = json.load(open("verified_pairs.json")).get("pairs", {})
        if last_top and any(v.get("result") == "different" and (k == last_top["title"] + "|" + last_top["outcome"] or
                (not v.get("only") and k.rsplit("|", 1)[0] == last_top["title"]
                 and (ver.get(last_top["title"] + "|" + last_top["outcome"]) or {}).get("result") != "same")) for k, v in ver.items()):
            last_top = None
    except Exception:
        last_top = None
    if confirmed and top:
        last_top = {k: top.get(k) for k in ("title", "outcome", "prices", "low", "high", "net", "grade", "checked", "check_note")}
        last_top["usd"] = (top.get("fill") or {}).get("usd")
        last_top["seen"] = n.strftime(f)
    try:                                             # price change per site since the last update (shown as ▲ / ▼)
        old = {(o["title"], o["outcome"]): o["prices"] for o in json.load(open("gaps.json")).get("gaps", [])}
    except Exception:
        old = {}
    for x in g:
        was = old.get((x["title"], x["outcome"])) or {}
        x["chg"] = {s: round(p - was[s], 1) for s, p in x["prices"].items()
                    if p is not None and was.get(s) is not None and abs(p - was[s]) >= 0.5}
    # Nov 24 (owner): Alpha Arcade markets traded in the last 24 h that the other sites also price, gap or not,
    # so the Alpha column isn't empty. Only markets with real Alpha trading today (an untraded Alpha price is often a placeholder).
    shown = set(x["title"] for x in g if x["prices"].get("alpha") is not None)
    import rules_check
    ver_ = rules_check.load()
    side = []
    for r in mj["matches"]:
        a = r["sites"].get("alpha") or {}
        ps = r.get("prices") or {}
        if (not a or is_sports(r.get("categories") or []) or COMBO.search(r.get("title") or "") or r["title"] in shown
                or (a.get("volume24h") or 0) < 1 or ps.get("alpha") is None or len([v for v in ps.values() if v is not None]) < 2):
            continue
        # Dec 22 (owner): only SAME sites are compared here, and each row says RULES CONFIRMED or RULES PENDING
        ps = {k: v for k, v in ps.items() if k == "alpha" or (v is not None and (r["sites"].get(k) or {}).get("label") == "SAME"
                                                              and not (r["sites"].get(k) or {}).get("flags"))}
        if len(ps) < 2:
            continue
        diff = max(abs(ps["alpha"] - v) for k, v in ps.items() if k != "alpha" and v is not None)
        if diff > 15:
            continue                                  # a gap this big on a no-gap list = a placeholder price or a bad match
        side.append({"title": r["title"], "outcome": r.get("outcome"), "close": settle_date.settle(r["title"], r.get("outcome"), r.get("close")),
                     "prices": {s_: ps.get(s_) for s_ in ("polymarket", "kalshi", "alpha")},
                     "urls": dict({s_: x["url"] for s_, x in r["sites"].items()}, **(r.get("not_compared") or {})),
                     "checked": rules_check.confirmed(r["title"], r.get("outcome"), list(ps), ver_),
                     "diff": round(max(abs(ps["alpha"] - v) for k, v in ps.items() if k != "alpha" and v is not None), 1),
                     "vol24": a.get("volume24h") or 0})
        # Dec 23 (owner): these rows get the same A/B grade as the gaps (the weaker one when Alpha is compared with two sites)
        gr = [fine_grade(r, "alpha", k)[0] for k in ps if k != "alpha"]
        side[-1]["grade"] = max(gr) if gr and all(gr) else None
    side = sorted(side, key=lambda r: -r["vol24"])[:10]
    json.dump({"updated": n.strftime(f), "note": NOTE, "alpha_fresh": alpha_fresh,
               "top": top["title"] + "|" + top["outcome"] if confirmed and top else None, "last_top": last_top, "gaps": g, "alpha_side": side},
              open("gaps.json", "w"), indent=1)
    cal = calendar(mj["matches"])
    year = {}                                        # Jan 2, 2027: odds for the 2027 big dates page (match_markets.py year_dates); a miss keeps the last reading for 24 h
    try:
        old = (json.load(open("calendar.json")) or {}).get("year") or {}
        year = {k: v for k, v in old.items() if n - datetime.strptime(v["at"], f).replace(tzinfo=timezone.utc) < timedelta(hours=24)}
    except Exception:
        pass
    try:
        year.update(json.load(open("year_odds.json", encoding="utf-8")))
    except Exception as err:
        print("2027 dates: no new odds -", err)
    json.dump({"updated": n.strftime(f), "note": NOTE, "items": cal, "year": year}, open("calendar.json", "w"), indent=1)
    print("Gaps: %d after filters (Alpha data fresh: %s)" % (len(g), alpha_fresh))
    for x in g:
        print("  net %4.1f (raw %4.1f - fees %3.1f) | %s | %s | low %s %s, high %s %s" % (
            x["net"], x["raw"], x["fees"], x["title"][:44], x["outcome"][:20],
            x["low"]["name"], x["low"]["price"], x["high"]["name"], x["high"]["price"]))
    print("Calendar: %d items" % len(cal))
    for i in cal:
        if i.get("links"):
            print("  %s | %s | LINKS %s" % (i["date"][:10], i["name"][:50], "; ".join(
                "%s %s %s" % (s[0].upper(), v["outcome"][:16], v["price"]) for s, v in i["links"].items())))
            continue
        mk = i["market"]
        print("  %s | %s | %s" % (i["date"][:10], i["name"][:50],
                                  ("%s P %s K %s A %s" % (mk["outcome"][:18], mk["prices"]["polymarket"],
                                                           mk["prices"]["kalshi"], mk["prices"]["alpha"])) if mk else "-"))


if __name__ == "__main__":
    main()
