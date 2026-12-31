"""ALPHA ARCADE PULSE (Dec 19, 2026, owner): Alpha Arcade's own trading activity for the Intel Hub's Alpha box.
Volume, trades and ALPHA token holders, plus the Alpha markets tied to the heat-map areas. Writes alpha_pulse.json.

  Volume  = trading on Alpha Arcade (USDC, every market, sports included), measured by us: each run adds up how much each
            market's all-time volume rose since we last saw it (alpha_live.json, the Chromebook bridge, about hourly).
            Two traps handled: a market that drops out of the feed and comes back is not counted again, and a daily series
            market that carries the whole series' volume (e.g. "Bitcoin Up on November 10?": $28,883.75 on every day's
            market) is skipped. History rebuilt from the bridge's git history back to Nov 7.
  Trades  = filled orders on the Algorand blockchain in the last 24 h (public indexer, hourly). A transaction counts when
            it raises an order's quantity_filled. Placing, changing or cancelling an order does NOT count: market makers'
            bots place and cancel all day and would inflate the number many times over. Both sides of one fill = 1 trade.
  Holders = accounts holding any ALPHA token (asset 2726252423), every 6 h.
Aggregates only: no wallet address is ever kept or published."""
import base64, hashlib, json, os, re, sys, time, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
OUT = "alpha_pulse.json"
STATE = "alpha_pulse_state.json"     # the tracker (market totals, hourly readings); the page only loads OUT
IDX = "https://mainnet-idx.algonode.cloud/v2"
ALPHA_ASSET = 2726252423
QF = base64.b64encode(b"quantity_filled").decode()
SPORT = re.compile(r"\b(nfl|nba|wnba|nhl|mlb|mls|ncaa\w*|ufc|epl|premier league|champions league|la liga|serie a|bundesliga|ligue 1|fifa|super bowl|spreads?|golf|tennis|atp|wta|cricket|boxing|esports|vs\.?|@)\b|: O/U", re.I)
UA = {"User-Agent": "AlphaIntelDesk/1.0 (+https://alphainteldesk.com)", "Accept": "application/json"}


def load(f, d):
    try:
        return json.load(open(f))
    except Exception:
        return d


def get(url, timeout=20):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return json.loads(r.read())


def total(m):
    return max(float(m.get("volume") or 0), sum(float(o.get("volume") or 0) for o in m.get("options") or []))


def nyday(ts):
    return datetime.fromtimestamp(ts, NY).strftime("%Y-%m-%d")


def step(st, markets, now):
    """Add one reading of the Alpha feed. Returns the volume counted in this step."""
    known, seen, recent, act = st.setdefault("known", {}), st.setdefault("seenval", {}), st.setdefault("recent", {}), st.setdefault("apps", {})
    prev_t = st.get("last_t")
    added = 0.0
    for m in markets:
        k, t = m.get("id"), round(total(m), 2)
        if not k:
            continue
        key = "%.2f" % t
        if t >= 100 and seen.get(key, [k])[0] != k:       # another market already carried this exact all-time total: series copy
            continue
        seen.setdefault(key, [k, nyday(now)])[1] = nyday(now)
        if k in known:
            dv = max(0.0, t - known[k][0])
        elif prev_t and (m.get("createdAt") or 0) / 1000 > prev_t:
            dv = t                                        # opened since our last look: all of it is new
        else:
            dv = 0.0                                      # first time we see an older market: no baseline, count nothing
        known[k] = [max(t, known.get(k, [0])[0]), nyday(now)]
        if dv > 0.005:
            added += dv
            recent.setdefault(k, []).append([round(now), round(dv, 2)])
            for o in m.get("options") or []:              # which on-chain markets traded: only those are read for trades
                if o.get("marketAppId"):
                    act[str(o["marketAppId"])] = round(now)
    day = nyday(now)
    st.setdefault("days", {})
    st["days"][day] = round(st["days"].get(day, 0) + added, 2)
    st.setdefault("runs", []).append([round(now), round(added, 2)])
    cut = now - 26 * 3600
    st["runs"] = [r for r in st["runs"] if r[0] > cut]
    st["recent"] = {k: [p for p in v if p[0] > cut] for k, v in recent.items() if any(p[0] > cut for p in v)}
    st["apps"] = {a: t for a, t in act.items() if t > now - 48 * 3600}
    old = nyday(now - 40 * 86400)                         # forget markets and totals not seen for 40 days
    st["known"] = {k: v for k, v in known.items() if v[1] >= old}
    st["seenval"] = {k: v for k, v in seen.items() if v[1] >= old}
    st["last_t"] = now
    return added


def vol24(st, now, k=None):
    cut = now - 24 * 3600
    if k:
        return sum(p[1] for p in (st.get("recent") or {}).get(k, []) if p[0] > cut)
    return sum(r[1] for r in st.get("runs") or [] if r[0] > cut)


def addr(pk):
    """32-byte public key -> Algorand address."""
    return base64.b32encode(pk + hashlib.new("sha512_256", pk).digest()[-4:]).decode().rstrip("=")


def own_wallets():
    """Dec 19 (owner): the big-fills list must never show the owner's own fills. Addresses come from the TRADERS_EXCLUDE
    secret (same list Top Traders uses). With no address in it, the big-fills list stays off (privacy first)."""
    return set(re.findall(r"\b[A-Z2-7]{58}\b", (os.environ.get("TRADERS_EXCLUDE") or "") + "," + (os.environ.get("ALPHA_PULSE_EXCLUDE") or "")))


def fill_detail(t):
    """One fill transaction -> (taker order app, its global-state changes, every order app touched). Alpha orders are
    small apps; a taker order is created and matched in the same transaction, so its quantity_filled is the trade size."""
    apps, created = {}, set()
    def walk(x):
        at = x.get("application-transaction") or {}
        aid = x.get("created-application-index") or at.get("application-id")
        if x.get("created-application-index"):
            created.add(aid)
        for d in x.get("global-state-delta") or []:
            k = base64.b64decode(d.get("key") or "").decode("latin1")
            v = d.get("value") or {}
            apps.setdefault(aid, {})[k] = base64.b64decode(v["bytes"]) if v.get("action") == 1 and v.get("bytes") else v.get("uint", 0)
        for i in x.get("inner-txns") or []:
            walk(i)
    walk(t)
    return apps


def trades(st, now):
    """Fills in the last 24 h across every Alpha market that traded in the last 48 h (indexer). Also logs how many
    transactions were only order placements/changes/cancels, which is the owner test: fills vs everything."""
    after = datetime.fromtimestamp(now - 24 * 3600, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    fills, other, failed = set(), set(), 0
    big = []

    def has_fill(t):
        for d in t.get("global-state-delta") or []:
            if d.get("key") == QF and (d.get("value") or {}).get("uint", 0) > 0:
                return True
        return any(has_fill(i) for i in t.get("inner-txns") or [])
    apps = sorted(st.get("apps") or {}, key=lambda a: -st["apps"][a])[:300]   # first live run hit the old 120 cap: read them all (time budget still applies)
    t0 = time.time()
    for a in apps:
        if time.time() - t0 > 150:
            print("  Alpha Pulse: trades time budget hit after %d markets" % apps.index(a))
            failed += 1
            break
        nxt = ""
        for _ in range(10):
            try:
                d = get("%s/transactions?application-id=%s&after-time=%s&limit=1000%s" % (IDX, a, after, "&next=" + nxt if nxt else ""))
            except Exception as e:
                failed += 1
                print("  Alpha Pulse indexer failed:", a, str(e)[:80])
                break
            for t in d.get("transactions") or []:
                if t.get("id") not in fills and t.get("id") not in other:
                    big.append(t)
                (fills if has_fill(t) else other).add(t.get("id"))
            nxt = d.get("next-token") or ""
            if not nxt or len(d.get("transactions") or []) < 1000:
                break
        time.sleep(0.15)
    other -= fills
    print("Alpha Pulse trades (24h): %d fills, %d other transactions (orders placed/changed/cancelled), %d markets read%s"
          % (len(fills), len(other), len(apps), ", %d failures" % failed if failed else ""))
    if failed and not fills:
        return None
    bf = big_fills(big)
    return {"fills": len(fills), "other": len(other), "markets": len(apps), "at": round(now), "partial": bool(failed),
            "big": bf[:5] if bf else bf, "wire": [x for x in bf or [] if not x["sp"]][:8]}


def big_fills(txns):
    """Dec 19 (owner): the biggest Alpha fills of the last 24 h: market, side, price, size, when. No wallet, no
    transaction id is published. The owner's wallets (own_wallets) are left out as taker AND as maker."""
    mine = own_wallets()
    if not mine:
        print("  Alpha Pulse big fills: off (no wallet address in TRADERS_EXCLUDE)")
        return None
    opt = {}
    for m in load("alpha_live.json", {}).get("markets") or []:
        for o in m.get("options") or []:
            if o.get("marketAppId"):
                opt[o["marketAppId"]] = (m, o.get("label") if len(m.get("options") or []) > 1 else None)
    # Dec 19 fix: Alpha fills are separate transactions from order creation, so a fill's size = how much each order's
    # quantity_filled rose since we last saw it. Replaying every transaction of the last 24 h in chain order gives that
    # (orders created in the window start at 0; price, side and owner come from the creation).
    book, rows = {}, []
    for t in sorted(txns, key=lambda x: (x.get("confirmed-round", 0), x.get("intra-round-offset", 0))):
        try:
            apps = fill_detail(t)
        except Exception:
            continue
        hit = []
        for a, g in apps.items():
            o = book.setdefault(a, {})
            if "quantity_filled" in g and "qf" in o and g["quantity_filled"] > o["qf"]:
                hit.append((a, g["quantity_filled"] - o["qf"]))
            for k, v in g.items():
                o["qf" if k == "quantity_filled" else k] = v
        if not hit:
            continue
        known = [(a, dq) for a, dq in hit if book[a].get("price") and book[a].get("market_app_id")]
        if not known:
            continue
        a, dq = max(known, key=lambda x: x[0])           # the newest order in the match = the one that took the trade
        g = book[a]
        px, q = g["price"] / 1e6, max(x[1] for x in hit) / 1e6
        mk = opt.get(g.get("market_app_id"))
        if not mk or not (0 < px < 1):
            continue
        usd = q * px
        if usd < 25 or usd > 250000:
            continue
        own = {x: (addr(book[x]["owner"]) if isinstance(book[x].get("owner"), bytes) and len(book[x]["owner"]) == 32 else None) for x, _ in hit}
        rows.append({"usd": round(usd), "price": round(px * 100, 1), "yes": g.get("position") == 1, "buy": g.get("side") == 1,
                     "title": mk[0].get("title"), "outcome": mk[1], "url": "https://www.alphaarcade.com/market/" + (mk[0].get("slug") or ""),
                     "t": t.get("round-time"), "_own": own, "_snd": t.get("sender") or "", "_id": t.get("id")})
    rows.sort(key=lambda r: -r["usd"])
    out, plain, looked = [], 0, 0      # Dec 27 (owner): the 5 biggest of all, plus up to 8 non-sports ones for the Signal Wire
    for r in rows:
        r["sp"] = bool(SPORT.search(r["title"] or ""))
        if len(out) >= 5 and (r["sp"] or plain >= 8 or looked >= 30):
            continue
        looked += 1
        w, ok = {r["_snd"]}, True
        for a, ow in list(r["_own"].items())[:6]:          # every order in the fill: whose was it?
            if ow is None:                                 # created before the window: read it from the chain
                try:
                    ga = (get("%s/applications/%s?include-all=true" % (IDX, a)).get("application") or {}).get("params", {}).get("global-state") or []
                    ow = next((addr(base64.b64decode(kv["value"]["bytes"])) for kv in ga
                               if base64.b64decode(kv["key"]) == b"owner" and kv["value"].get("bytes")), None)
                except Exception:
                    ow = None
            if ow is None:
                ok = False                                 # can't confirm who it was: leave the fill out
                break
            w.add(ow)
        if not ok or w & mine:
            continue
        print("  Alpha Pulse big fill: %s $%s" % ((r["title"] or "")[:60], r["usd"]))   # Dec 19 (Cato): no transaction id in the public log
        out.append({k: v for k, v in r.items() if not k.startswith("_")})
        plain += not r["sp"]
    return out


def catch_up(now):
    """Dec 19 (owner): Alpha markets whose price is from a trade days ago while the same market on Polymarket/Kalshi
    keeps trading at a different price. An old Alpha price = room for a limit order, or a market nobody is watching."""
    import rules_check
    ver = rules_check.load()
    mt, lt = load("matches.json", {}), load("alpha_trades.json", {})
    live = {"https://www.alphaarcade.com/market/" + (m.get("slug") or ""): m for m in (load("alpha_live.json", {}).get("markets") or [])}
    rows = []
    for r in mt.get("matches") or []:
        a = (r.get("sites") or {}).get("alpha") or {}
        pr = r.get("prices") or {}
        if r.get("label") != "SAME" or (r.get("score") or 0) < 90 or pr.get("alpha") is None or not a.get("url"):
            continue
        if any("sport" in str(c).lower() for c in r.get("categories") or []):
            continue
        m = live.get(a["url"]) or {}
        ops = m.get("options") or []
        o = ops[0] if len(ops) == 1 else next((x for x in ops if x.get("label") == r.get("outcome")), None)
        # double-checked Dec 19: an outcome that never traded (option volume ~0) or sits on the 50/50 starting price has no
        # real Alpha price, so it can't be "behind"
        if not o or float(o.get("volume") or 0) < 50 or o.get("yesProb") == 500000:
            continue
        last = (lt.get(a["url"]) or {}).get("last")
        idle = (now - last) / 86400 if last else None
        if idle is None or not 2 <= idle <= 7:       # Dec 27 (owner): over a week without a trade is an abandoned price, not a gap
            continue
        best = None
        for s in ("polymarket", "kalshi"):
            o = (r.get("sites") or {}).get(s) or {}
            if pr.get(s) is None or float(o.get("volume24h") or 0) < 500:
                continue
            if not best or float(o.get("volume24h") or 0) > best[2]:
                best = (s, pr[s], float(o.get("volume24h") or 0), o.get("url"))
        if not best or abs(best[1] - pr["alpha"]) < 5:
            continue
        rows.append({"title": r.get("title"), "outcome": r.get("outcome"), "url": a["url"], "alpha": pr["alpha"], "idle": int(idle),
                     "site": best[0], "other": best[1], "other_vol24": round(best[2]), "other_url": best[3], "diff": round(abs(best[1] - pr["alpha"]), 1),
                     "checked": rules_check.confirmed(r.get("title"), r.get("outcome"), ["alpha", best[0]], ver)})
    rows.sort(key=lambda x: -x["diff"])
    return rows[:4]


def holders():
    n, nxt = 0, ""
    for _ in range(60):
        d = get("%s/assets/%d/balances?currency-greater-than=0&limit=1000%s" % (IDX, ALPHA_ASSET, "&next=" + nxt if nxt else ""), 30)
        n += len(d.get("balances") or [])
        nxt = d.get("next-token") or ""
        if not nxt:
            return n
    return None


def on_the_map(st, now):
    """Alpha markets tied to the heat-map areas, hottest area first, with the same market's price on Polymarket/Kalshi
    when the matcher calls it SAME. owner (Dec 8): a different price is "a lagging market or a leading market", nothing more."""
    w, mt, lt = load("warroom.json", {}), load("matches.json", {}), load("alpha_trades.json", {})
    live = {"https://www.alphaarcade.com/market/" + (m.get("slug") or ""): m for m in (load("alpha_live.json", {}).get("markets") or [])}
    other = {}
    for r in mt.get("matches") or []:
        a = (r.get("sites") or {}).get("alpha") or {}
        if a.get("url") and r.get("label") == "SAME":
            other.setdefault(a["url"], r)
    rows = []
    for h in sorted(w.get("hotspots") or [], key=lambda h: -(h.get("score") or 0)):
        ms = []
        for x in ((h.get("markets") or {}).get("alpha") or []):
            m = live.get(x.get("url"))
            if not m:
                continue
            ms.append((vol24(st, now, m.get("id")), x, m))
        ms.sort(key=lambda z: (-z[0], -(z[1].get("vol") or 0)))
        for v, x, m in ms[:2]:
            r = other.get(x["url"]) or {}
            pr = r.get("prices") or {}
            rows.append({"area": h.get("name"), "score": h.get("score"), "level": h.get("level"), "title": x.get("title"),
                         "url": x["url"], "vol24": round(v), "vol": x.get("vol"),
                         # days since the last trade (alpha_trades.json): an old Alpha price is not a real price difference
                         "idle_days": round((now - (lt.get(x["url"]) or {}).get("last", 0)) / 86400, 1) if (lt.get(x["url"]) or {}).get("last") else None,
                         "outcome": r.get("outcome") if r else None,
                         "alpha": pr.get("alpha") if r else x.get("price"), "move": x.get("move") or 0,
                         "polymarket": pr.get("polymarket"), "kalshi": pr.get("kalshi"),
                         "urls": {s: (r.get("sites") or {}).get(s, {}).get("url") for s in ("polymarket", "kalshi") if pr.get(s) is not None}})
    return rows[:3]


def main():
    now = time.time()
    st = load(OUT, {})
    state = load(STATE, {})
    markets = load("alpha_live.json", {}).get("markets") or []
    if not markets:
        print("Alpha Pulse: no Alpha feed, skipped")
        return
    step(state, markets, now)
    days = state["days"]
    today = nyday(now)
    ds = sorted(days)
    last7 = [d for d in ds if d <= today][-7:]
    prev7 = [d for d in ds if d < (last7[0] if last7 else today)][-7:]
    out = {"updated": datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "since": ds[0] if ds else today,
           "vol24": round(vol24(state, now)),
           "vol7": round(sum(days[d] for d in last7)),
           "vol7_prev": round(sum(days[d] for d in prev7)) if len(prev7) == 7 else None,
           "daily": [[d, round(days[d])] for d in ds[-30:]],
           "markets_live": sum(1 for m in markets if str(m.get("hidden")).lower() != "true"),
           "markets_traded24": sum(1 for k in state.get("recent") or {} if vol24(state, now, k) > 0)}
    by = {m.get("id"): m for m in markets}
    top = max(((vol24(state, now, k), k) for k in state.get("recent") or {} if k in by), default=None)
    if top and top[0] > 0:
        m = by[top[1]]
        out["top24"] = {"title": m.get("title"), "vol": round(top[0]), "url": "https://www.alphaarcade.com/market/" + (m.get("slug") or "")}
    tr = st.get("trades")
    if "--no-chain" not in sys.argv and (not tr or now - tr.get("at", 0) > 50 * 60):
        tr = trades(state, now) or tr
    out["trades"] = tr
    td = dict(st.get("trades_days") or {})
    if tr and nyday(tr["at"]) == today:
        td[today] = tr["fills"]                            # the day's last 24 h reading, as Most Traded does for volume
    out["trades_days"] = {d: v for d, v in td.items() if d >= nyday(now - 40 * 86400)}
    hd = st.get("holders") or {}
    if "--no-chain" not in sys.argv and now - hd.get("at", 0) > 6 * 3600:
        try:
            n = holders()
            if n:
                ser = [p for p in hd.get("series") or [] if p[0] != today] + [[today, n]]
                hd = {"n": n, "at": round(now), "series": ser[-60:]}
                print("Alpha Pulse: %d ALPHA holders" % n)
        except Exception as e:
            print("  Alpha Pulse holders failed:", str(e)[:80])
    out["holders"] = hd
    out["map"] = on_the_map(state, now)
    try:
        out["catch_up"] = catch_up(now)
    except Exception as e:
        print("  Alpha Pulse catch-up failed:", str(e)[:80])
    out["eco"] = st.get("eco") or {}
    if "--no-chain" not in sys.argv:
        try:                                               # Dec 23 (owner): token price + ecosystem (alpha_token.py)
            import alpha_token
            out["eco"] = alpha_token.build(st.get("eco"), get, now)
        except Exception as e:
            print("  Alpha token failed:", str(e)[:80])
    try:                                                   # USDC on Algorand: already read by warroom.py
        u = load("warroom.json", {}).get("usdc") or {}
        s30 = [x for x in u.get("series") or [] if x[0] >= nyday(now - 30 * 86400)]
        if u.get("supply"):
            out["eco"]["usdc"] = {"usd": u["supply"], "ch30": round((u["supply"] / s30[0][1] - 1) * 100, 1) if len(s30) >= 20 else None, "since": s30[0][0] if s30 else None, "series": s30}
    except Exception as e:
        print("  Alpha token usdc failed:", str(e)[:80])
    out["month"] = round(sum(days[d] for d in ds if d[:7] == today[:7]))
    json.dump(out, open(OUT, "w"), separators=(",", ":"))
    json.dump(state, open(STATE, "w"), separators=(",", ":"))
    print("Alpha Pulse: 24h $%s, 7d $%s (prev 7d %s), %d markets traded today, %d map rows" %
          (out["vol24"], out["vol7"], out["vol7_prev"], out["markets_traded24"], len(out["map"])))


if __name__ == "__main__":
    main()
