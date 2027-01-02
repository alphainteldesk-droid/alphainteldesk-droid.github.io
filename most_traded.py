"""Most traded today (Nov 24, 2026, owner): the 10 busiest non-sports markets on Polymarket and Kalshi by 24 h volume.
Alpha Arcade's list (Dec 6) is built here too, with a true 24 h volume (see alpha_tot below). Writes most_traded.json; refreshes at most every 50 min."""
import gzip, json, re, time, urllib.parse, urllib.request
from datetime import datetime, timezone

NOW = time.time()
UA = {"User-Agent": "Mozilla/5.0 (compatible; AlphaIntelDesk/1.0; +https://alphainteldesk.com)"}
SPORTS = re.compile(r"\b(nfl|nba|wnba|nhl|mlb|mls|ncaa\w*|ufc|epl|premier league|champions league|la liga|serie a|bundesliga|"
                    r"ligue 1|fifa|world cup|super bowl|stanley cup|world series|grand prix|f1|nascar|pga|golf|tennis|atp|wta|"
                    r"cricket|ipl|t20|boxing|esports|dota|cs2|valorant|league of legends|olympic|heisman|mvp|vs\.?|@)\b", re.I)


def get(url, timeout=30, tries=3):
    for t in range(tries):
        try:
            # Dec 8: Polymarket refuses /events lists over 50 unless we accept gzip (HTTP 406); same headers as polyapi.py
            h = dict(UA, **{"Accept": "application/json", "Accept-Encoding": "gzip"}) if "polymarket.com" in url else UA
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                body = r.read()
                if body[:2] == b"\x1f\x8b":
                    body = gzip.decompress(body)
                return json.loads(body)
        except Exception as e:
            # Dec 6: Kalshi answers 429 when the matcher has just paged it; wait and retry instead of stopping
            if "429" in str(e) and t < tries - 1:
                time.sleep(5 * (t + 1))
                continue
            print("  MT feed failed:", url[:90], str(e)[:80])
            return None


try:
    prev = json.load(open("most_traded.json"))
except Exception:
    prev = {}
if NOW - prev.get("at", 0) < 50 * 60:
    print("Most traded: fresh, skipped")
    raise SystemExit
out = {"at": NOW, "polymarket": prev.get("polymarket") or [], "kalshi": prev.get("kalshi") or []}

# Polymarket: events sorted by 24 h volume (sports tags and titles left out)
d = None
for q in ({"active": "true", "closed": "false", "order": "volume24hr", "ascending": "false", "limit": 80},
          {"closed": "false", "order": "volume24hr", "ascending": "false", "limit": 80},
          {"closed": "false", "order": "volume24hr", "limit": 80}):
    d = get("https://gamma-api.polymarket.com/events?" + urllib.parse.urlencode(q))
    if d:
        break
if not d:                                          # fallback: busiest markets, grouped into their events
    ms = get("https://gamma-api.polymarket.com/markets?" + urllib.parse.urlencode(
        {"closed": "false", "order": "volume24hr", "ascending": "false", "limit": 200})) or []
    by = {}
    for m in ms:
        ev = (m.get("events") or [{}])[0]
        e = by.setdefault(ev.get("slug") or m.get("slug"), {"title": ev.get("title") or m.get("question"), "slug": ev.get("slug") or m.get("slug"),
                                                            "tags": ev.get("tags") or [], "volume24hr": 0, "markets": []})
        e["volume24hr"] += float(m.get("volume24hr") or 0); e["markets"].append(m)
    d = sorted(by.values(), key=lambda e: -e["volume24hr"]) or None
    print("  Polymarket via markets fallback:", len(by))
if d:
    rows = []
    for ev in d:
        tags = " ".join((t.get("slug") or "") + " " + (t.get("label") or "") for t in ev.get("tags") or [])
        if re.search(r"sport|soccer|football|basketball|baseball|hockey|tennis|golf|esports|mma|cricket|(?<![a-z])(?:nfl|nba|mlb|nhl)(?![a-z])", tags, re.I) \
                or SPORTS.search(ev.get("title") or ""):
            continue
        best, bp = None, -1
        for m in ev.get("markets") or []:
            if m.get("closed"):
                continue
            try:
                yes = float(json.loads(m.get("outcomePrices") or "[]")[0]) * 100
            except Exception:
                continue
            if yes > bp:
                best, bp = m, yes
        if not best:
            continue
        multi = len([m for m in ev.get("markets") or [] if not m.get("closed")]) > 1
        rows.append({"title": ev.get("title"), "lead": (best.get("groupItemTitle") or "Yes") if multi else "Yes", "price": round(bp, 1),
                     "vol24": round(float(ev.get("volume24hr") or 0)), "url": "https://polymarket.com/event/" + (ev.get("slug") or "")})
        if len(rows) == 10:
            break
    if rows:
        out["polymarket"] = rows

# Kalshi: open events with their markets, grouped, non-sports categories, by 24 h volume
evs, cur, k_partial = [], None, False
for _ in range(70):
    q = {"status": "open", "with_nested_markets": "true", "limit": 200}
    if cur:
        q["cursor"] = cur
    d = get("https://api.elections.kalshi.com/trade-api/v2/events?" + urllib.parse.urlencode(q))
    if not d:
        k_partial = bool(cur) or not evs                   # Dec 6: stopped mid-list (429) = an incomplete read
        break
    evs += d.get("events") or []
    cur = d.get("cursor")
    if not cur:
        break
    time.sleep(0.33)                                       # Dec 31 (owner): no bursts at Kalshi
print("Kalshi events read:", len(evs))


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


rows = []
for ev in evs:
    if re.search(r"sport", ev.get("category") or "", re.I) or SPORTS.search(ev.get("title") or ""):
        continue
    ms = ev.get("markets") or []
    vol = sum(num(m.get("volume_24h_fp") or m.get("volume_24h")) for m in ms)
    if vol <= 0:
        continue
    def px(m):
        for k in ("last_price_dollars", "yes_bid_dollars"):
            if num(m.get(k)) > 0:
                return num(m[k]) * 100
        return num(m.get("last_price"))
    best = max(ms, key=px)
    rows.append({"title": ev.get("title"), "lead": (best.get("yes_sub_title") or "Yes") if len(ms) > 1 else "Yes", "price": round(px(best), 1),
                 "vol24": round(vol), "url": "https://kalshi.com/markets/" + (ev.get("series_ticker") or "").lower()})
rows.sort(key=lambda r: -r["vol24"])
if rows and k_partial and prev.get("kalshi"):
    # Dec 6: a cut-off read (4,400 of ~18,600 events) put tiny markets on top and dropped the Fed decision. Keep the last
    # full list and try again on the next run (~20 min) instead of waiting the usual 50.
    print("  MT Kalshi read incomplete (%d events): kept the last full list" % len(evs))
    out["at"] = NOW - 35 * 60
elif rows:
    out["kalshi"] = rows[:10]

# Dec 3 (owner): "this month" card at the top of each site's tab: the most traded market of the month (sum of each day's
# last 24 h reading, New York days) and the biggest single trade (from traders.json, Top Traders' tracker).
# Dec 6 (owner: "same numbers for a few days"): Alpha's own twentyFourHrVolume is only recalculated now and then, so a
# market with no trades can show the same "24 h" figure for days (US recession: $3,068 for 2 days, all-time total unchanged).
# We now measure it ourselves: all-time volume now minus all-time volume 24 h ago, from a small tracker kept in this file
# ("alpha_tot": slug -> [[time, total], ...], a point only when the total changes, pruned to the last 24 h + 1 point).
def alpha_pick(m):
    """Dec 27 (owner): the option to show for an Alpha market: the busiest one with a real price. Exactly 50.0c is Alpha's
    placeholder when nobody is quoting, and an option whose own date has passed is over. None = no price to show."""
    end, best = float(m.get("endTs") or 0) / 1000 or NOW, None
    for o in m.get("options") or []:
        if not isinstance(o.get("yesProb"), (int, float)) or o["yesProb"] == 500000:
            continue
        lab, day = str(o.get("label") or "").strip(), None
        for txt in (lab, "%s, %d" % (lab, datetime.fromtimestamp(end, timezone.utc).year)):      # "November 30" has no year: the market's own
            try:
                day = datetime.strptime(txt, "%B %d, %Y").replace(tzinfo=timezone.utc).timestamp() + 29 * 3600     # 11:59 PM ET
                break
            except ValueError:
                pass
        if day and day < NOW:
            continue
        if best is None or float(o.get("volume") or 0) > float(best.get("volume") or 0):
            best = o
    return best


def alpha_total(m):
    return max(float(m.get("volume") or 0), sum(float(o.get("volume") or 0) for o in m.get("options") or []))
try:
    am = json.load(open("alpha_live.json")).get("markets") or []
    tot, cut = prev.get("alpha_tot") or {}, NOW - 24 * 3600
    for m in am:
        k, v = str(m.get("slug") or ""), round(alpha_total(m), 2)
        if not k:
            continue
        pts = tot.setdefault(k, [])
        if not pts or v > pts[-1][1] + 0.5 or v < pts[-1][1] - 0.5:
            pts.append([round(NOW), v])
        old = [p for p in pts if p[0] <= cut]
        tot[k] = old[-1:] + [p for p in pts if p[0] > cut]
    live = {str(m.get("slug") or "") for m in am}
    out["alpha_tot"] = {k: p for k, p in tot.items() if k in live}

    def vol24(m):
        pts = out["alpha_tot"].get(str(m.get("slug") or "")) or []
        if not pts:
            return 0.0
        base = [p for p in pts if p[0] <= cut]
        if base:
            start = base[-1][1]
        elif float(m.get("createdAt") or 0) / 1000 > cut:
            start = 0.0                      # market opened in the last 24 h: everything traded counts
        else:
            start = pts[0][1]                # first seen inside the window (only right after this change)
        return max(0.0, pts[-1][1] - start)

    al = [m for m in am if str(m.get("hidden")).lower() != "true" and not SPORTS.search(m.get("title") or "")
          and not re.search(r"\bcombo\b|\blegs?\b|\bbeat the\b|\bO/U\b|^(CFB|CBB)\b", m.get("title") or "", re.I)]
    al = sorted(((vol24(m), m) for m in al), key=lambda x: -x[0])
    alpha_rows = []
    for v, m in al:
        if v < 1 or len(alpha_rows) >= 10:
            continue
        o = alpha_pick(m)
        alpha_rows.append({"title": m.get("title"), "vol24": round(v),
                           "lead": (o.get("label") if len(m.get("options") or []) > 1 else "Yes") if o else "",
                           "price": round(o["yesProb"] / 1e4, 1) if o else None,
                           "url": "https://www.alphaarcade.com/market/" + urllib.parse.quote(str(m.get("slug") or ""))})
    out["alpha"] = alpha_rows
except Exception as e:
    print("  MT Alpha list failed:", e)
    alpha_rows = []
    out["alpha_tot"] = prev.get("alpha_tot") or {}     # never lose the volume tracker on a bad read
    out["alpha"] = prev.get("alpha") or []
try:
    from zoneinfo import ZoneInfo
    day = datetime.fromtimestamp(NOW, ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
except Exception:
    day = datetime.fromtimestamp(NOW - 5 * 3600, timezone.utc).strftime("%Y-%m-%d")
month = day[:7]
days = {d: v for d, v in (prev.get("days") or {}).items() if d[:7] == month}     # one entry per day: that day's last reading
days[day] = {site: {r["url"]: [r["title"], r["vol24"]] for r in rows_} for site, rows_ in
             (("alpha", alpha_rows), ("polymarket", out["polymarket"]), ("kalshi", out["kalshi"])) if rows_}
mo = {"month": month, "since": min(days), "days": len(days)}
for site in ("alpha", "polymarket", "kalshi"):
    tot = {}
    for d in days.values():
        for url, (title, v) in (d.get(site) or {}).items():
            t = tot.setdefault(url, [title, 0])
            t[1] += v
    if tot:
        url, (title, v) = max(tot.items(), key=lambda kv: kv[1][1])
        mo[site] = {"title": title, "vol": round(v), "url": url}
try:
    mb = json.load(open("traders.json")).get("month_big") or {}
    if mb.get("month") == month:
        for site in ("alpha", "polymarket", "kalshi"):
            if mb.get(site):
                mo.setdefault(site, {})["big"] = {k: mb[site].get(k) for k in ("usd", "side", "outcome", "price", "title", "when", "url")}
except Exception as e:
    print("  MT month biggest trade failed:", e)
if prev.get("month", {}).get("month") and prev["month"]["month"] != month:     # keep each finished month (Alpha growth story)
    hist = dict(prev.get("month_hist") or {})
    hist[prev["month"]["month"]] = {k: v for k, v in prev["month"].items() if k in ("alpha", "polymarket", "kalshi")}
    out["month_hist"] = hist
else:
    out["month_hist"] = prev.get("month_hist") or {}
out["days"], out["month"] = days, mo
print("Most traded this month:", {k: (v.get("vol"), (v.get("big") or {}).get("usd")) for k, v in mo.items() if isinstance(v, dict)})

out["updated"] = datetime.fromtimestamp(NOW, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
print("Most traded:", {k: len(out.get(k) or []) for k in ("alpha", "polymarket", "kalshi")}, [r["title"][:40] for r in out["kalshi"][:3]])
json.dump(out, open("most_traded.json", "w"), separators=(",", ":"))
