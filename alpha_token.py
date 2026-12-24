#!/usr/bin/env python3
"""Dec 23 (James): the Alpha box is about the ALPHA token and the ecosystem, not trades. Called by alpha_pulse.py, hourly.

ALPHA price: read on-chain from Tinyman v2's own pools (what's in the pool sets the price), so no price site is needed
(Vestige closes Dec 31, 2026). DefiLlama's price feed is the backup. Ecosystem: DefiLlama (free) + CoinGecko.
A reading that fails or looks wrong is left out and the last good one is kept with its own time: never a 0.
"""
import base64
import time

ALPHA, USDC = 2726252423, 31566704
TINYMAN_V2 = 1002541853
IDX = "https://mainnet-idx.algonode.cloud/v2"
MIN_LIQ = 1000           # a pool with less than this (both sides, USD) can't set the price


def pool_state(acct):
    """Tinyman v2 pool account -> {asset_1_id, asset_2_id, asset_1_reserves, asset_2_reserves, ...}"""
    for ls in acct.get("apps-local-state") or []:
        if ls.get("id") == TINYMAN_V2:
            return {base64.b64decode(kv["key"]).decode("utf-8", "ignore"): (kv.get("value") or {}).get("uint") for kv in ls.get("key-value") or []}
    return {}


def from_pools(accts, algo_usd, dec=6):
    """(price in USD from the deepest ALPHA/ALGO or ALPHA/USDC pool, USD in all of those pools) or None."""
    best, liq = None, 0.0
    for a in accts:
        s = pool_state(a)
        i1, i2 = s.get("asset_1_id"), s.get("asset_2_id") or 0
        r1, r2 = s.get("asset_1_reserves") or 0, s.get("asset_2_reserves") or 0
        if ALPHA not in (i1, i2) or not r1 or not r2:
            continue
        other, ra, ro = (i2, r1, r2) if i1 == ALPHA else (i1, r2, r1)
        usd = {0: algo_usd, USDC: 1.0}.get(other)
        if not usd:
            continue
        side = ro / 1e6 * usd                         # ALGO and USDC both have 6 decimals
        if side * 2 < MIN_LIQ:
            continue
        liq += side * 2
        if not best or side > best[0]:
            best = (side, side / (ra / 10 ** dec))
    return (best[1], liq) if best else None


def ago(series, now, secs, slack):
    """Reading closest to `secs` ago (within slack), or None."""
    c = [p for p in series if abs(now - secs - p[0]) <= slack]
    return min(c, key=lambda p: abs(now - secs - p[0]))[1] if c else None


def build(prev, get, now=None):
    now = now or time.time()
    prev = prev or {}
    out = {k: v for k, v in prev.items()}
    if now - prev.get("tried", 0) < 50 * 60:
        return out
    out["tried"] = round(now)

    def step(name, fn):
        try:
            v = fn()
            if v:
                out[name] = dict(v, at=round(now))
                return
            print("  Alpha token: %s no reading, keeping the last one" % name)
        except Exception as e:
            print("  Alpha token: %s failed: %s" % (name, str(e)[:90]))

    def algo():
        d = get("https://api.coingecko.com/api/v3/simple/price?ids=algorand&vs_currencies=usd&include_24hr_change=true&include_market_cap=true")["algorand"]
        return {"price": d["usd"], "ch24": round(d.get("usd_24h_change") or 0, 1), "cap": round(d.get("usd_market_cap") or 0)} if d.get("usd") else None
    step("algo", algo)

    def token():
        r, src = None, "pools"
        a = out.get("algo") or {}
        try:
            if a.get("price") and now - a.get("at", 0) < 7200:
                dec = ((get("%s/assets/%d" % (IDX, ALPHA)).get("asset") or {}).get("params") or {}).get("decimals", 6)
                accts = get("%s/accounts?application-id=%d&asset-id=%d&limit=100" % (IDX, TINYMAN_V2, ALPHA), 30).get("accounts") or []
                r = from_pools(accts, a["price"], dec)
        except Exception as e:
            print("  Alpha token: pools failed:", str(e)[:90])
        if not r:
            k = "algorand:%d" % ALPHA
            c = (get("https://coins.llama.fi/prices/current/" + k).get("coins") or {}).get(k) or {}
            if not c.get("price") or now - (c.get("timestamp") or 0) > 6 * 3600:
                return None
            r, src = (c["price"], None), "llama"
        ser = [p for p in (prev.get("token") or {}).get("series") or [] if now - p[0] < 45 * 86400]
        if ser and now - ser[-1][0] < 86400 and not 0.4 < r[0] / ser[-1][1] < 2.5:
            print("  Alpha token: %.5f is too far from the last reading %.5f, left out" % (r[0], ser[-1][1]))
            return None
        ser.append([round(now), round(r[0], 6)])
        return {"price": round(r[0], 6), "liq": round(r[1]) if r[1] else None, "src": src, "series": ser[-1100:],
                **{k: (round((r[0] / b - 1) * 100, 1) if b else None) for k, b in (("ch24", ago(ser, now, 86400, 7200)), ("ch7", ago(ser, now, 7 * 86400, 6 * 3600)))}}
    step("token", token)

    def locked():
        v = float(get("https://api.llama.fi/tvl/alpha-arcade"))
        return {"usd": round(v)} if v > 0 else None
    step("locked", locked)

    def defi():
        h = [x for x in get("https://api.llama.fi/v2/historicalChainTvl/Algorand", 30) if x.get("tvl")]
        if not h or now - h[-1]["date"] > 3 * 86400:
            return None
        m = ago([[x["date"], x["tvl"]] for x in h[-40:]], now, 30 * 86400, 2 * 86400)
        return {"usd": round(h[-1]["tvl"]), "ch30": round((h[-1]["tvl"] / m - 1) * 100, 1) if m else None}
    step("defi", defi)
    print("Alpha token:", {k: (v.get("price") or v.get("usd")) for k, v in out.items() if isinstance(v, dict)})
    return out
