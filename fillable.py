# Alpha Intel Desk: "Fillable size" for Gap Scanner gaps (Nov 10, phase 1: Polymarket + Kalshi).
# For each gap shown, read the two sites' PUBLIC order books and walk the real prices:
#   buy Yes on the cheap site at its asks, buy No on the expensive site (= its Yes bids, mirrored).
# Keep going while the gap after both fees stays >= MIN_NET cents. Result: about how many dollars
# could be traded at a real gap after fees, and the best real (executable) gap right now.
# Public data only. Alpha Arcade's book is on-chain (phase 2, next session). No trades, no keys.
import json
import urllib.request

MIN_NET = 1.0            # cents per $1 share left after fees, same floor as make_gaps.py
UA = {"User-Agent": "AlphaIntelDesk/1.0 (+https://alphainteldesk.com)", "Accept": "application/json"}


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12) as r:
        return json.load(r)


def _alpha(app_id):
    """Nov 17: Alpha Arcade's book is on-chain. Every order is a small app created by the market app, so the
    market app's address lists them (public Algorand indexer, no Alpha API key). Open limit orders only, as the
    Alpha SDK reads them: position 1 = Yes, 0 = No; side 1 = buy, 0 = sell; price and quantity in millionths.
    -> {"yes": [(price $, shares) high->low], "no": [...]} = what a holder of that side can sell into right now:
    direct buyers of that side + sellers of the other side at 1 - price (Alpha's "complementary matching",
    alpha-sdk utils/matching.ts). Wallet addresses are never read or kept."""
    import base64, hashlib
    pk = hashlib.new("sha512_256", b"appID" + int(app_id).to_bytes(8, "big")).digest()
    addr = base64.b32encode(pk + hashlib.new("sha512_256", pk).digest()[-4:]).decode().rstrip("=")
    out, nxt = {"yes": [], "no": [], "ask_yes": [], "ask_no": []}, ""
    for _ in range(10):                                     # 1,000 orders a page; 10 pages is far more than any market has
        d = _get("https://mainnet-idx.algonode.cloud/v2/accounts/%s/created-applications?limit=1000%s"
                 % (addr, "&next=" + nxt if nxt else ""))
        apps = d.get("applications") or []
        for a in apps:
            if a.get("deleted"):
                continue
            g = {}
            for kv in (a.get("params") or {}).get("global-state") or []:
                k = base64.b64decode(kv["key"]).decode("latin1")
                if k in ("price", "quantity", "quantity_filled", "side", "position", "slippage"):
                    g[k] = kv["value"].get("uint", 0)
            left = g.get("quantity", 0) - g.get("quantity_filled", 0)
            if left <= 0 or g.get("slippage") != 0 or not g.get("price"):
                continue
            pos, p = ("yes" if g.get("position") == 1 else "no"), g["price"] / 1e6
            other = "no" if pos == "yes" else "yes"
            if g.get("side") == 1:                          # a buy order: a holder of that side can sell to it,
                out[pos].append((p, left / 1e6))
                out["ask_" + other].append((round(1 - p, 6), left / 1e6))   # and a buyer of the other side gets it at 1 - p
            else:                                           # a sell order: a holder of the OTHER side gets 1 - p (merge),
                out[other].append((round(1 - p, 6), left / 1e6))
                out["ask_" + pos].append((p, left / 1e6))   # and anyone can buy that side at p
    # Nov 19: "ask_yes"/"ask_no" = what you'd pay to BUY each side right now, cheapest first (Danger Zone real prices)
        nxt = d.get("next-token") or ""
        if len(apps) < 1000 or not nxt:
            break
    for k in out:
        out[k].sort(reverse=not k.startswith("ask_"))
    return out


def _poly(token):
    """Polymarket CLOB book for one outcome token -> (asks low->high, bids high->low) as [(price $, shares)]."""
    d = _get("https://clob.polymarket.com/book?token_id=" + str(token))
    asks = sorted((float(x["price"]), float(x["size"])) for x in d.get("asks") or [])
    bids = sorted(((float(x["price"]), float(x["size"])) for x in d.get("bids") or []), reverse=True)
    return asks, bids


def _kalshi(ticker):
    """Kalshi book: only bids are listed, for Yes and for No. A No bid at q is a Yes ask at 1 - q."""
    d = _get("https://api.elections.kalshi.com/trade-api/v2/markets/%s/orderbook" % ticker)
    ob = d.get("orderbook_fp") or d.get("orderbook") or {}

    def side(dollars_key, cents_key):
        if ob.get(dollars_key):
            return [(float(p), float(q)) for p, q in ob[dollars_key]]
        return [(float(p) / 100, float(q)) for p, q in (ob.get(cents_key) or [])]
    yes, no = side("yes_dollars", "yes"), side("no_dollars", "no")
    bids = sorted(yes, reverse=True)
    asks = sorted((round(1 - p, 4), q) for p, q in no)
    return asks, bids


LADDER = (100, 250, 500, 1000, 2500, 5000, 10000, 25000)   # Nov 22 (James): "how far the gap holds as size grows"


def _alpha_yes(app_id):
    """Alpha Arcade on-chain book as (Yes asks low->high, Yes bids high->low), same shape as _poly/_kalshi."""
    b = _alpha(app_id)
    return sorted(b["ask_yes"]), sorted(b["yes"], reverse=True)


READ = {"polymarket": _poly, "kalshi": _kalshi, "alpha": _alpha_yes}


def walk(asks, bids, r_lo, r_hi, full=False):
    """Pair the cheap site's asks with the expensive site's bids while the gap after fees >= MIN_NET.
    Returns (dollars needed for both sides, shares, best executable gap in cents after fees);
    full=True also returns the fills [(cost $ of the pair, net cents, shares)] for the size ladder."""
    i = j = 0
    a = [list(x) for x in asks]
    b = [list(x) for x in bids]
    usd = shares = 0.0
    best = None
    fills = []
    while i < len(a) and j < len(b):
        pa, pb = a[i][0], b[j][0]
        net = 100 * (pb - pa - r_lo * pa * (1 - pa) - r_hi * pb * (1 - pb))
        if best is None:
            best = round(net, 1)
        if net < MIN_NET:
            break
        q = min(a[i][1], b[j][1])
        usd += q * (pa + (1 - pb))           # Yes at pa on one site + No at (1 - pb) on the other
        shares += q
        fills.append((pa + (1 - pb), net, q))
        a[i][1] -= q
        b[j][1] -= q
        if a[i][1] <= 1e-9:
            i += 1
        if b[j][1] <= 1e-9:
            j += 1
    if full:
        return round(usd), round(shares), best, fills
    return round(usd), round(shares), best


def ladder(fills):
    """[[dollars in, average gap after fees in cents per $1 pair]] for each LADDER step the books can fill."""
    out, cost, sh, prof, k = [], 0.0, 0.0, 0.0, 0
    for c, net, q in fills:
        while q > 1e-9:
            if k >= len(LADDER):
                return out
            take = min(q, (LADDER[k] - cost) / c)
            cost += take * c
            sh += take
            prof += take * net
            q -= take
            if cost >= LADDER[k] - 1e-6:
                out.append([LADDER[k], round(prof / sh, 1)])
                k += 1
    return out


def _book_id(row, site, outcome, url):
    x = row["sites"].get(site) or {}
    if site == "alpha":
        return (x.get("apps") or {}).get(outcome)
    tid = (x.get("book") or {}).get(outcome)
    if not tid and site == "polymarket":                 # Nov 22: multi-outcome Polymarket events store one token only
        from gap_chart import poly_token
        tid = poly_token(url or x.get("url"), outcome)
    return tid


def check_ticket(f, g, buy, sell):
    """Dec 19 (James): no trade idea goes out unless its numbers add up. Sets f["ok"] (True/False) and f["why"].
    1. both books read, prices between 1 and 99 cents;
    2. the ticket adds up: YES + fee + NO + fee + gap = 100 cents (within 0.2);
    3. the book prices sit near the prices we list (within 5 cents; Dec 19 data: the worst real case was 4.5), so a
       wrong or stale book can't slip through, and the book's gap can't beat the listed gap by more than 3 cents;
    4. the ladder never claims more than the best price, and shrinks (or holds) as size grows;
    5. sizes and profit are not negative."""
    why = None
    mid = next((p["net"] for p in g.get("pairs") or [] if p["buy"] == buy and p["sell"] == sell), g.get("net") if (buy, sell) == ((g.get("low") or {}).get("site"), (g.get("high") or {}).get("site")) else None)
    try:
        b, s_ = f.get("buy"), f.get("sell")
        pr = g.get("prices") or {}
        if not b or not s_ or f.get("exec") is None:
            why = "book missing"
        elif not (1 <= b["yes"] <= 99 and 1 <= s_["no"] <= 99):
            why = "price out of range"
        elif abs(b["yes"] + b["fee"] + s_["no"] + s_["fee"] + f["exec"] - 100) > 0.15:   # rounding alone is under 0.12
            why = "does not add up: %s + %s + %s + %s + %s" % (b["yes"], b["fee"], s_["no"], s_["fee"], f["exec"])
        elif pr.get(buy) is not None and abs(b["yes"] - pr[buy]) > 5:
            why = "%s book %s vs listed %s" % (buy, b["yes"], pr[buy])
        elif pr.get(sell) is not None and abs((100 - s_["no"]) - pr[sell]) > 5:
            why = "%s book %s vs listed %s" % (sell, 100 - s_["no"], pr[sell])
        elif mid is not None and f["exec"] > mid + 3:
            why = "book gap %s beats listed gap %s by over 3c" % (f["exec"], mid)
        elif (f.get("usd") or 0) < 0 or (f.get("profit") or 0) < 0:
            why = "negative size"
        else:
            lad = [x[1] for x in f.get("ladder") or []]
            if any(v > f["exec"] + 0.15 for v in lad) or any(lad[k + 1] > lad[k] + 0.15 for k in range(len(lad) - 1)):
                why = "ladder inconsistent %s vs best %s" % (lad, f["exec"])
            elif f.get("avg") is not None and f["avg"] > f["exec"] + 0.15:
                why = "average above best"
    except Exception as e:
        why = "check error %s" % e
    f["ok"], f["why"] = why is None, why
    if why and f.get("usd"):
        print("  TICKET CHECK FAILED | %s | %s>%s | %s" % (g.get("title", "")[:40], buy, sell, why))
    return f


def add_fillable(gaps, matches):
    """Adds g['fill'] where both books could be read. Never raises. Nov 22 (James): the TRADE TICKET.
    g['fill'] = {usd, shares, exec, avg (average gap over the whole fillable size), profit ($),
                 ladder [[$ in, avg gap c]], buy {site, yes (c), fee (c)}, sell {site, no (c), fee (c)}, t}"""
    import time
    rows = {(m["title"], m.get("close")): m for m in matches}
    done = 0
    for g in gaps:
        try:
            lo, hi = g["low"]["site"], g["high"]["site"]
            row = rows.get((g["title"], g.get("row_close") or g.get("close")))   # Dec 27: a by-date outcome has its own date; the row has the last one
            if not row:
                continue
            tl = _book_id(row, lo, g["outcome"], g["low"].get("url"))
            th = _book_id(row, hi, g["outcome"], g["high"].get("url"))
            if not tl or not th:
                print("  FILL no book id | %s | %s=%s %s=%s" % (g["title"][:44], lo, bool(tl), hi, bool(th)))
                continue
            asks, _ = READ[lo](tl)
            _, bids = READ[hi](th)
            rl, rh = g.get("rate_low") or 0, g.get("rate_high") or 0
            usd, sh, best, fills = walk(asks, bids, rl, rh, full=True)
            f = {"usd": usd, "shares": sh, "exec": best, "t": int(time.time())}
            if asks and bids:
                pa, pb = asks[0][0], bids[0][0]
                f["buy"] = {"site": lo, "yes": round(100 * pa, 1), "fee": round(100 * rl * pa * (1 - pa), 2)}
                f["sell"] = {"site": hi, "no": round(100 * (1 - pb), 1), "fee": round(100 * rh * pb * (1 - pb), 2)}
            if fills:
                prof = sum(q * n for _, n, q in fills)
                f.update(avg=round(prof / sum(q for _, _, q in fills), 1), profit=round(prof / 100), ladder=ladder(fills))
            g["fill"] = check_ticket(f, g, lo, hi)
            done += 1
            # Dec 19 (James): fill every pair of sites on this gap (the page's "I trade on" picker shows the best pair
            # among a visitor's sites), and the Alpha Arcade ticket RULE: when Alpha is part of a gap and its book can fill
            # a paying pair, the ticket uses Alpha (fill_alpha); otherwise the normal ticket. Books are read once per site.
            books = {lo: (asks, None), hi: (None, bids)}
            pf = {lo + ">" + hi: f}
            for pr_ in g.get("pairs") or []:
                b_, s_ = pr_["buy"], pr_["sell"]
                k = b_ + ">" + s_
                if k in pf:
                    continue
                for site in (b_, s_):
                    if site not in books or None in books[site]:
                        tid = _book_id(row, site, g["outcome"], (g.get("urls") or {}).get(site))
                        books[site] = READ[site](tid) if tid else ([], [])
                a2, b2 = books[b_][0] or [], books[s_][1] or []
                u2, sh2, ex2, fl2 = walk(a2, b2, pr_["rate_low"], pr_["rate_high"], full=True)
                f2 = {"usd": u2, "shares": sh2, "exec": ex2, "t": int(time.time())}
                if a2 and b2:
                    pa, pb = a2[0][0], b2[0][0]
                    f2["buy"] = {"site": b_, "yes": round(100 * pa, 1), "fee": round(100 * pr_["rate_low"] * pa * (1 - pa), 2)}
                    f2["sell"] = {"site": s_, "no": round(100 * (1 - pb), 1), "fee": round(100 * pr_["rate_high"] * pb * (1 - pb), 2)}
                if fl2:
                    pf2 = sum(q * n for _, n, q in fl2)
                    f2.update(avg=round(pf2 / sum(q for _, _, q in fl2), 1), profit=round(pf2 / 100), ladder=ladder(fl2))
                pf[k] = check_ticket(f2, g, b_, s_)
            g["pair_fills"] = pf
            if (g.get("prices") or {}).get("alpha") is not None and "alpha" not in (lo, hi):
                al = [(pr_, pf.get(pr_["buy"] + ">" + pr_["sell"])) for pr_ in g.get("pairs") or [] if "alpha" in (pr_["buy"], pr_["sell"])]
                al = [(pr_, x) for pr_, x in al if x and x.get("usd") and x.get("buy") and x.get("sell") and x.get("ok")]
                if al:
                    pr_, x = max(al, key=lambda z: z[1].get("exec") or 0)
                    g["fill_alpha"] = dict(x, alpha_rule=True, best_pair=[lo, hi], best_net=g.get("net"))
                    print("  FILL ALPHA RULE | %s | %s>%s exec %s¢ $%s (best pair %s>%s %s¢)" % (g["title"][:40], pr_["buy"], pr_["sell"],
                          x.get("exec"), x.get("usd"), lo, hi, g.get("net")))
        except Exception as err:
            print("  FILL failed | %s | %s" % (g.get("title", "")[:44], err))
    tk = [x for g in gaps for x in (g.get("pair_fills") or {}).values() if x.get("usd")]
    print("Fillable: order books read for %d of %d gaps · ticket checks: %d passed, %d failed" % (done, len(gaps),
          sum(1 for x in tk if x.get("ok")), sum(1 for x in tk if not x.get("ok"))))
