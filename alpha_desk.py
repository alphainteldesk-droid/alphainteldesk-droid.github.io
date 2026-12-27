"""Dec 27, 2026 (James): the data behind "Alpha Arcade live" at the top of the Intel Hub (alpha_desk.json).

  lag  - Information-Lag Radar: every non-sports Alpha market that is the SAME question on Polymarket or Kalshi, with both
         prices and when Alpha last traded. Prices are before fees. Alpha prices reach us about every 20 minutes, so each
         row carries its own age. Left out: no trade in 7 days (James: "hide old ones"), Alpha's 50.0c placeholder, and
         differences over 30c (a dead price or a bad match, not a lag).
  flow - money traded per market, hour by hour, for the last 24 hours (the replay bars). Market totals only: no wallets,
         no single trades. Hourly amounts are rounded to $5.
Reads files the other jobs already made. Never touches the network."""
import json
import re
import time
from datetime import datetime, timezone

import rules_check
import settle_date

OUT = "alpha_desk.json"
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


def lag(now):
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
        end = settle_date.settle(r["title"], r.get("outcome"), r.get("close"))
        if end and end < datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"):
            continue
        oth = [(k, ps[k]) for k in ("polymarket", "kalshi") if ps.get(k) is not None and (r["sites"].get(k) or {}).get("label") == "SAME" and not (r["sites"].get(k) or {}).get("flags")]
        if not oth:
            continue
        k, p = max(oth, key=lambda x: (r["sites"][x[0]].get("volume24h") or 0, x[0] == "polymarket"))      # the busier site is the benchmark
        d = round(p - al, 1)
        if abs(d) > 30:
            continue
        key = (r["title"], r.get("outcome"))
        rows.append({"t": r["title"], "o": r.get("outcome"), "a": al, "s": k, "p": p, "d": d, "idle": round(idle / 60), "v": round(a.get("volume24h") or 0),
                     "u": a.get("url"), "pu": r["sites"][k].get("url"), "ok": bool(checked.get(key) or rules_check.confirmed(r["title"], r.get("outcome"), ["alpha", k], ver)), "g": grade.get(key), "c": group(r.get("categories") or [], r["title"]), "end": end})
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
    out = {"updated": datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "lag": lag(now), "flow": flow(now)}
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("Alpha desk: %d lag rows (%d apart by 2c+), %d markets with money today" % (len(out["lag"]), sum(abs(x["d"]) >= 2 for x in out["lag"]), len(out["flow"]["rows"])))


if __name__ == "__main__":
    main()
