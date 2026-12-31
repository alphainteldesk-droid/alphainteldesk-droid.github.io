"""Dec 27, 2026 (James): the data behind "Alpha Arcade live" at the top of the Intel Hub (alpha_desk.json).

  lag  - Information-Lag Radar: every non-sports Alpha market that is the SAME question on Polymarket or Kalshi, with both
         prices and when Alpha last traded. Prices are before fees. Alpha prices reach us about every 20 minutes, so each
         row carries its own age. Left out: no trade in 7 days (James: "hide old ones"), Alpha's 50.0c placeholder, and
         differences over 30c (a dead price or a bad match, not a lag).
  flow - money traded per market, hour by hour, for the last 24 hours (the replay bars). Market totals only: no wallets,
         no single trades. Hourly amounts are rounded to $5.
  need - Dec 31 (James): "Needs a trader". Trades on a bigger site, rules read on both, and nobody has had an order in on Alpha for WAIT days
         (alpha_books.py keeps the clock in alpha_empty.json). With how far the bigger site's price moved this week: calm or jumpy.
  Dec 31 (James): every lag row also says how far both prices moved in 24 h ("Who moved") and when the question closes. "Did Alpha catch up?"
  is only being collected so far (lag_track.json), nothing on the page shows it yet.
Reads files the other jobs already made. Never touches the network."""
import json
import re
import time
from datetime import datetime, timezone

from zoneinfo import ZoneInfo

import alpha_books
import private_topics
import rules_check
import settle_date

OUT, HIST, TRACK = "alpha_desk.json", "alpha_desk_hist.json", "lag_track.json"
WAIT = 3 * 86400          # an empty market is listed only after this long without an order (project rule: no best markets live). James can change it
SPORTS = re.compile(r"\b(nfl|nba|wnba|nhl|mlb|mls|ncaa\w*|ufc|epl|premier league|champions league|la liga|serie a|bundesliga|ligue 1|fifa|world cup|super bowl|stanley cup|world series|"
                    r"grand prix|f1|nascar|pga|golf|tennis|atp|wta|cricket|ipl|t20|boxing|esports|dota|cs2|valorant|league of legends|olympic|heisman|mvp|spreads?|vs\.?|@)\b|: O/U", re.I)
GROUPS = [("World", re.compile(r"geopolit|world|iran|ukrain|israel|middle east|cuba|china|foreign|war", re.I)), ("Politics", re.compile(r"politic|elect|trump|congress|court", re.I)),
          ("Tech & AI", re.compile(r"tech|\bai\b|science|gpu|quantum", re.I)), ("Money", re.compile(r"financ|econ|crypto|bitcoin|compan|fed\b|business", re.I))]


def load(f, d):
    try:
        return json.load(open(f))
    except Exception:
        return d


def group(cats, title):
    s = " ".join(c or "" for c in cats)
    for text in (s, title):
        for name, rx in GROUPS:
            if rx.search(text):
                return name
    return "Other"


def closes(title, outcome, close):
    """When the question itself is over. The feeds add hours or days to "by end of 2026"."""
    end = settle_date.settle(title, outcome, close)
    m = re.search(r"\b(?:by|before) (?:the )?end of (20\d\d)|\b(?:by|before|on) (December 31), (20\d\d)|\bbefore (20\d\d)\b", title or "", re.I)
    if m:
        y = int(m[1] or m[3] or int(m[4]) - 1)
        t = datetime(y, 12, 31, 23, 59, tzinfo=ZoneInfo("America/New_York")).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        end = min(end, t) if end else t
    return end


def doubled(site, outcome):
    """True when two answers point at the same contract on the other site ("P = NP" and "P \u2260 NP"): one of them is a wrong match."""
    b = {o: str(i) for o, i in (site.get("book") or {}).items()}
    return outcome in b and list(b.values()).count(b[outcome]) > 1


def pairs():
    """every Alpha answer we compare: (match, answer, Alpha app id)"""
    for r in load("matches.json", {}).get("matches") or []:
        if r.get("label") != "SAME" or re.search("sport", " ".join(r.get("categories") or []), re.I):
            continue
        for o, app in ((r["sites"].get("alpha") or {}).get("apps") or {}).items():
            if app:
                yield r, o, str(app)


def remember(now):
    """alpha_desk_hist.json: {app id: [[minute, Alpha, Polymarket, Kalshi], ...]}, hourly for 26 hours, then every 6 hours, 8 days."""
    h, m = load(HIST, {}), round(now / 60)
    for r, o, app in pairs():
        q = [((r["sites"].get(s) or {}).get("outcomes") or {}).get(o) for s in ("alpha", "polymarket", "kalshi")]
        p = h.setdefault(app, [])
        if any(x is not None for x in q) and (not p or m - p[-1][0] >= 50):
            p.append([m] + q)
    out, now_on = {}, {app for _, _, app in pairs()}
    for app, p in h.items():
        if app not in now_on and m - p[-1][0] > 2880:      # not compared any more
            continue
        keep, last = [], None
        for x in p:
            if m - x[0] > 8 * 1440:
                continue
            if m - x[0] <= 26 * 60 or last is None or x[0] - last >= 355:
                keep.append(x)
                last = x[0]
        if keep:
            out[app] = keep
    json.dump(out, open(HIST, "w"), separators=(",", ":"))
    return out


def moved(pts, i, price, now):
    """cents this price moved in the last 24 hours, or None when we have no price from 21 to 27 hours ago"""
    m = now / 60
    old = [x for x in pts or [] if x[i] is not None and 21 * 60 <= m - x[0] <= 27 * 60]
    return None if not old or price is None else round(price - min(old, key=lambda x: abs(m - x[0] - 1440))[i], 1)


def week(pts, i, price, now):
    """how far apart this price's highest and lowest points of the last 7 days are, or None with under 5 days of prices"""
    m = now / 60
    v = [x for x in pts or [] if x[i] is not None and m - x[0] <= 7 * 1440]
    return None if len(v) < 8 or m - v[0][0] < 5 * 1440 else round(max([x[i] for x in v] + [price]) - min([x[i] for x in v] + [price]), 1)


def behind(x):
    """the bigger site moved 2c+ in 24 h, Alpha followed less than half of it, and that move is the reason they are apart"""
    return x["dp"] is not None and x["da"] is not None and abs(x["dp"]) >= 2 and abs(x["d"]) >= 2 and x["dp"] * x["d"] > 0 and x["da"] * (1 if x["dp"] > 0 else -1) < abs(x["dp"]) / 2


def track(rows, now):
    """lag_track.json, "Did Alpha catch up?": one entry each time Alpha falls behind. Ends when the prices are within 2c again (by: who moved),
    after 7 days ("still"), at the close ("closed"), or when a price is gone for a day ("gone")."""
    d = load(TRACK, {"v": 1, "since": datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d"), "open": {}, "done": []})
    by = {x["k"]: x for x in rows}
    for k, e in list(d["open"].items()):
        x, res = by.get(k), None
        if x:
            e["seen"] = round(now)
            if abs(x["d"]) < 2:
                res = "alpha" if abs(x["a"] - e["a0"]) >= abs(x["p"] - e["p0"]) else "other"
            e["a1"], e["p1"] = x["a"], x["p"]
        if not res and e.get("end") and datetime.strptime(e["end"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() < now:
            res = "closed"
        if not res and now - e["t0"] > 7 * 86400:
            res = "still"
        if not res and now - e["seen"] > 86400:
            res = "gone"
        if res:
            d["done"].append(dict(e, k=k, by=res, t1=round(now)))
            del d["open"][k]
    recent = {e["k"] for e in d["done"] if now - e["t1"] < 86400}
    for x in rows:
        if x["ok"] and behind(x) and x["k"] not in d["open"] and x["k"] not in recent:
            d["open"][x["k"]] = {"t": x["t"], "o": x["o"], "s": x["s"], "t0": round(now), "seen": round(now), "a0": x["a"], "p0": x["p"], "dp": x["dp"], "end": x["end"]}
    d["done"] = d["done"][-1500:]
    json.dump(d, open(TRACK, "w"), ensure_ascii=False, separators=(",", ":"))
    return d


def need(now, hist):
    e = load(alpha_books.EMPTY, {})
    if now - (e.get("t") or 0) > 6 * 3600:          # no fresh look at the order books: better no list than an old one
        return []
    since, last, ver, best = e.get("e") or {}, load("alpha_trades.json", {}), rules_check.load(), {}
    for r, o, app in pairs():
        a, t = r["sites"]["alpha"], r["title"]
        if now - since.get(alpha_books.key(app), now) < WAIT or r.get("label") != "SAME" or SPORTS.search(t.replace(" vs ", " ")) or re.search("sport", " ".join(r.get("categories") or []), re.I) or private_topics.is_private(t, o):
            continue
        end = closes(t, o, r.get("close"))
        if not end or datetime.strptime(end, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() < now + 3 * 86400:
            continue
        q = [(x.get("volume24h") or 0, x["outcomes"][o], s, x) for s, x in r["sites"].items() if s != "alpha" and x.get("label") == "SAME" and not x.get("flags") and (x.get("outcomes") or {}).get(o) is not None and not doubled(x, o)]
        if not q:
            continue
        v, p, s, x = max(q, key=lambda z: z[0])
        if not 5 <= p <= 95 or v < 250 or not rules_check.confirmed(t, o, ["alpha", s], ver):
            continue
        lt = (last.get(a.get("url")) or {}).get("last")
        row = {"t": t, "o": o, "s": s, "p": p, "v": round(v), "u": a.get("url"), "pu": x.get("url"), "days": round((now - lt) / 86400) if lt else None,
               "wk": week(hist.get(app), 2 if s == "polymarket" else 3, p, now), "end": end}
        if t not in best or abs(p - 50) < abs(best[t]["p"] - 50):      # one answer per market: the one closest to even
            best[t] = row
    return sorted(best.values(), key=lambda z: -z["v"])[:12]


def lag(now, hist):
    last = load("alpha_trades.json", {})
    st = load("alpha_pulse_state.json", {})       # the time a market's volume last rose: closer than alpha_trades.json, which says "now" for anything traded today
    seen = {"https://www.alphaarcade.com/market/" + (m.get("slug") or ""): max((p[0] for p in (st.get("recent") or {}).get(m.get("id")) or []), default=None)
            for m in load("alpha_live.json", {}).get("markets") or []}
    g = load("gaps.json", {})
    checked = {(x["title"], x.get("outcome")): x.get("checked") for x in (g.get("gaps") or []) + (g.get("alpha_side") or [])}
    grade = {(x["title"], x.get("outcome")): x.get("grade") for x in (g.get("gaps") or []) + (g.get("alpha_side") or [])}
    ver = rules_check.load()
    rows = []
    for r in load("matches.json", {}).get("matches") or []:
        a, ps = r["sites"].get("alpha") or {}, r.get("prices") or {}
        al = ps.get("alpha")
        if not a or al is None or al == 50 or SPORTS.search(r["title"]) or re.search("sport", " ".join(r.get("categories") or []), re.I):
            continue
        idle = now - (seen.get(a.get("url")) or (last.get(a.get("url")) or {}).get("last", 0))
        if idle > 7 * 86400:
            continue
        end = closes(r["title"], r.get("outcome"), r.get("close"))
        if end and end < datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"):
            continue
        oth = [(k, ps[k]) for k in ("polymarket", "kalshi") if ps.get(k) is not None and (r["sites"].get(k) or {}).get("label") == "SAME" and not (r["sites"].get(k) or {}).get("flags") and not doubled(r["sites"][k], r.get("outcome"))]
        if not oth:
            continue
        k, p = max(oth, key=lambda x: (r["sites"][x[0]].get("volume24h") or 0, x[0] == "polymarket"))      # the busier site is the benchmark
        d = round(p - al, 1)
        if abs(d) > 30:
            continue
        key = (r["title"], r.get("outcome"))
        app = str((a.get("apps") or {}).get(r.get("outcome")))
        rows.append({"k": app, "da": moved(hist.get(app), 1, al, now), "dp": moved(hist.get(app), 2 if k == "polymarket" else 3, p, now),
                     "t": r["title"], "o": r.get("outcome"), "a": al, "s": k, "p": p, "d": d, "idle": round(idle / 60), "v": round(a.get("volume24h") or 0),
                     "u": a.get("url"), "pu": r["sites"][k].get("url"), "ok": bool(checked.get(key) or rules_check.confirmed(r["title"], r.get("outcome"), ["alpha", k], ver)), "g": grade.get(key), "c": group(r.get("categories") or [], r["title"]), "end": end})
    track(rows, now)
    for x in rows:
        x["bh"] = behind(x)
        del x["k"]
    best = {}                                     # one row per market: the option furthest apart, traded ones first
    for x in sorted(rows, key=lambda x: (x["idle"] > 1440, -abs(x["d"]))):
        best.setdefault(x["t"], x)
    return sorted(best.values(), key=lambda x: -abs(x["d"]))[:40]


def flow(now):
    st = load("alpha_pulse_state.json", {})
    by = {m.get("id"): m for m in load("alpha_live.json", {}).get("markets") or []}
    end = int(now // 3600) + 1
    rows = []
    for k, pts in (st.get("recent") or {}).items():
        m = by.get(k)
        if not m or SPORTS.search(m.get("title") or "") or re.search("sport", " ".join(m.get("categories") or []), re.I):
            continue
        v = [0.0] * 24
        for t, x in pts:
            i = 23 - (end - 1 - int(t // 3600))
            if 0 <= i < 24:
                v[i] += x
        v = [int(5 * round(x / 5)) for x in v]
        if sum(v) >= 5:
            rows.append({"t": m["title"], "u": "https://www.alphaarcade.com/market/" + (m.get("slug") or ""), "v": v, "c": group((m.get("primaryCategories") or []) + (m.get("categories") or []), m["title"])})
    rows.sort(key=lambda r: -sum(r["v"]))
    return {"start": (end - 24) * 3600, "rows": rows[:14]}


def main():
    now = time.time()
    hist = remember(now)
    out = {"updated": datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "lag": lag(now, hist), "need": need(now, hist), "flow": flow(now)}
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("Alpha desk: %d lag rows (%d apart by 2c+, %d with Alpha behind), %d need a trader, %d markets with money today" % (len(out["lag"]), sum(abs(x["d"]) >= 2 for x in out["lag"]), sum(x["bh"] for x in out["lag"]), len(out["need"]), len(out["flow"]["rows"])))


if __name__ == "__main__":
    main()
