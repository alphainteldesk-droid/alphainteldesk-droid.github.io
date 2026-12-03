#!/usr/bin/env python3
"""Dec 3, 2026 (James): BONDS tab in the Intel Hub -> warroom.json["bonds"].

What the bond market is saying, in plain English, plus "have we been here before?":
- Now: 10-year yield (Yahoo ^TNX, delayed), 2-year (FRED DGS2), 10y-2y and 10y-3m curve (FRED T10Y2Y / T10Y3M),
  bond fear gauge (Yahoo ^MOVE), 30-day change in the 10-year (FRED DGS10).
- History: monthly long-term Treasury yield since Jan 1925 (FRED LTGOVTBD, long-term bonds) joined to the
  10-year (FRED GS10) from Apr 1953; NBER recession months (FRED USREC). Event values are READ from this data,
  never typed in. History is refetched once a day (bonds_hist cached in bonds.json).
- Zone: Calm / Watch / Stress from speed of the 10-year, the curve and the MOVE index (rules below).
- Markets: yield, Fed and recession markets on all three sites, from matches.json.
Called by warroom.py each run; stored in warroom.json under "bonds" (already published by the workflow). Never fails the job: every feed is optional.
"""
import csv
import io
import json
import re
import time
import urllib.request
from datetime import datetime, timezone

UA = {"User-Agent": "Mozilla/5.0 (alphainteldesk.com data desk)"}
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="

# Events marked on the chart. Only the date and label are written here; the yield shown is read from the data.
EVENTS = [("1929-10", "1929 crash", "crash"), ("1937-05", "1937 recession", "crash"), ("1950-06", "Post-war boom", "boom"),
          ("1966-01", "Go-go '60s", "boom"), ("1974-09", "1973–74 crash", "crash"), ("1981-09", "Inflation peak", "crash"),
          ("1987-10", "Black Monday", "crash"), ("1998-01", "'90s boom", "boom"), ("2000-03", "Dot-com top", "crash"),
          ("2008-09", "Lehman / 2008", "crash"), ("2020-03", "Covid crash", "crash"), ("2021-11", "2021 boom", "boom")]


def get(url, timeout=30):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read().decode("utf-8", "replace")


def fred(series):
    """[(YYYY-MM-DD, float)] from FRED's no-key CSV; missing values ('.') skipped."""
    out = []
    for row in list(csv.reader(io.StringIO(get(FRED + series))))[1:]:
        try:
            out.append((row[0], float(row[1])))
        except (ValueError, IndexError):
            pass
    return out


def yahoo(sym):
    s = urllib.request.quote(sym)
    for host in ("query1", "query2"):
        try:
            m = json.loads(get("https://%s.finance.yahoo.com/v8/finance/chart/%s?range=5d&interval=1d" % (host, s)))["chart"]["result"][0]["meta"]
            p = float(m["regularMarketPrice"])
            if sym == "^TNX" and p > 20:
                p /= 10
            return {"v": round(p, 3), "t": int(m["regularMarketTime"])}
        except Exception as err:
            last = err
    print("  Bonds: Yahoo", sym, "failed:", last)
    return None


def history(prev):
    """Monthly yields 1925-now + recession months. Cached; refetched when older than a day."""
    h = prev.get("hist") or {}
    if h.get("at") and time.time() - h["at"] < 86400 and h.get("v"):
        return h
    old = {d[:7]: v for d, v in fred("LTGOVTBD") if d[:7] < "1953-04"}
    new = {d[:7]: v for d, v in fred("GS10") if d[:7] >= "1953-04"}
    allm = {**old, **new}
    first, last = min(allm), max(allm)
    v, m = [], first
    while m <= last:
        v.append(allm.get(m))
        m = _next(m)
    rec = spans([d[:7] for d, x in fred("USREC") if x >= 1 and d >= "1925"])
    print("  Bonds: history %d months (%s to %s), %d recessions" % (len(v), first, last, len(rec)))
    return {"at": int(time.time()), "start": first, "v": v, "rec": rec}


def unpack(h):
    """compact history -> ([(month, yield)], [recession months])"""
    y, m = [], h.get("start")
    for x in h.get("v") or []:
        if x is not None:
            y.append((m, x))
        m = _next(m)
    rec = []
    for a, b in h.get("rec") or []:
        while a <= b:
            rec.append(a)
            a = _next(a)
    return y, rec


def spans(months):
    """['1929-09', '1929-10', ...] -> [['1929-09', '1933-03'], ...]"""
    out = []
    for m in sorted(months):
        if out and _next(out[-1][1]) == m:
            out[-1][1] = m
        else:
            out.append([m, m])
    return out


def _next(m):
    y, mo = int(m[:4]), int(m[5:7]) + 1
    return "%d-%02d" % (y + (mo > 12), 1 if mo > 12 else mo)


def _add(m, k):
    y, mo = int(m[:4]), int(m[5:7]) - 1 + k
    return "%d-%02d" % (y + mo // 12, mo % 12 + 1)


def analogs(y, rec, now, band=0.25):
    """Episodes when the yield was within +-band of now; did a recession start within 12 months?"""
    recset, starts = set(rec), [s for s, _ in spans(rec)]
    last = y[-1][0]
    eps = spans([m for m, v in y if abs(v - now) <= band and m <= _add(last, -12)])     # leave out the last 12 months: no outcome yet
    out, hit, n_mo, n_hit = [], 0, 0, 0
    for a, b in eps:
        months = [m for m, v in y if a <= m <= b]
        n_mo += len(months)
        n_hit += sum(1 for m in months if any(m < s <= _add(m, 12) for s in starts) or m in recset)
        nxt = next((s for s in starts if a < s <= _add(b, 12)), None)
        inside = any(a <= m <= b for m in recset)
        ev = [lab for d, lab, _ in EVENTS if a <= d <= _add(b, 12)]
        out.append({"from": a, "to": b, "rec": nxt or (a if inside else None), "events": ev})
        hit += bool(nxt or inside)
    base_hit = sum(1 for m, v in y if m <= _add(last, -12) and (any(m < s <= _add(m, 12) for s in starts) or m in recset))
    base_n = sum(1 for m, v in y if m <= _add(last, -12))
    return {"band": band, "episodes": out[-12:], "n_episodes": len(eps), "ep_hit": hit,
            "month_rate": round(100 * n_hit / n_mo) if n_mo else None, "base_rate": round(100 * base_hit / base_n) if base_n else None}


def zone(r):
    """Calm / Watch / Stress. Each reading gets a level; the headline is the worst one."""
    out = []
    ch = r.get("chg30")
    if ch is not None:
        a = abs(ch)
        lv = 2 if a >= 0.75 else 1 if a >= 0.40 else 0
        out.append({"k": "speed", "lv": lv, "t": "10-year moved %+.2f points in 30 days (%s)" % (ch, ["normal pace", "fast move", "very fast move"][lv])})
    c = r.get("curve")
    if c is not None:
        was_inv = r.get("curve_min6") is not None and r["curve_min6"] < 0
        lv = 1 if c < 0 or (was_inv and c >= 0) else 0
        t = ("curve upside down (%+.2f): long-term rates below short-term, a classic early recession warning" % c if c < 0 else
             "curve turned positive again after being upside down: historically that has often come close to a downturn" if was_inv else
             "curve normal (%+.2f): long-term rates above short-term" % c)
        out.append({"k": "curve", "lv": lv, "t": t})
    mv = r.get("move")
    if mv is not None:
        lv = 2 if mv >= 130 else 1 if mv >= 100 else 0
        out.append({"k": "move", "lv": lv, "t": "bond fear gauge (MOVE) at %.0f (%s)" % (mv, ["calm", "jumpy", "stressed"][lv])})
    top = max([x["lv"] for x in out] or [0])
    return ["CALM", "WATCH", "STRESS"][top], out


MK = [("Fed", re.compile(r"\bfed (decision|rate|emergency)|rate (cut|hike)s?\b", re.I)),
      ("Yields", re.compile(r"treasury yield|\b(10|5|2|30)-year\b.*yield", re.I)),
      ("Recession", re.compile(r"\brecession\b", re.I))]


def markets():
    try:
        rows = json.load(open("matches.json")).get("matches") or []
    except Exception:
        return []
    out, now = [], datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for m in rows:
        t = m.get("title") or ""
        kind = next((k for k, rx in MK if rx.search(t)), None)
        if not kind or (m.get("close") or "") < now:
            continue
        s = {}
        for site, d in (m.get("sites") or {}).items():
            oc = {k: v for k, v in (d.get("outcomes") or {}).items() if v is not None}
            if not oc or not d.get("url"):
                continue
            top = max(oc, key=oc.get)
            s[site] = {"url": d["url"], "top": top, "p": round(oc[top], 1), "vol": d.get("volume") or 0}
        if s:
            out.append({"kind": kind, "title": t, "close": m.get("close"), "sites": s, "vol": sum(x["vol"] for x in s.values())})
    out.sort(key=lambda x: ("decision" not in x["title"].lower(), x["close"] or "9", -x["vol"]))   # next Fed decisions first
    pick = []
    for k, _ in MK:                       # soonest few of each kind
        pick += [x for x in out if x["kind"] == k][:3]
    return pick


def build(prev=None):
    """Returns the BONDS block (warroom.py stores it in warroom.json under "bonds"; warroom.json is already published)."""
    prev = prev or {}
    r, src = {}, []
    try:
        h = history(prev)
    except Exception as err:
        print("  Bonds: history failed:", err)
        h = prev.get("hist") or {}
    for key, ser in (("d10", "DGS10"), ("d2", "DGS2"), ("c2", "T10Y2Y"), ("c3m", "T10Y3M")):
        try:
            r[key] = fred(ser)[-200:]
        except Exception as err:
            print("  Bonds: FRED", ser, "failed:", err)
    q10, qm = yahoo("^TNX"), yahoo("^MOVE")
    d10 = r.get("d10") or []
    now10 = q10["v"] if q10 else (d10[-1][1] if d10 else None)
    read = {"y10": now10, "y10_t": q10["t"] if q10 else None,
            "y2": r["d2"][-1][1] if r.get("d2") else None, "y2_d": r["d2"][-1][0] if r.get("d2") else None,
            "curve": r["c2"][-1][1] if r.get("c2") else None, "curve_d": r["c2"][-1][0] if r.get("c2") else None,
            "curve3m": r["c3m"][-1][1] if r.get("c3m") else None,
            "curve_min6": min(v for _, v in r["c2"][-130:]) if r.get("c2") else None,
            "move": qm["v"] if qm else None}
    if d10 and now10 is not None and len(d10) > 22:
        read["chg30"] = round(now10 - d10[-22][1], 2)             # ~21 trading days back
        read["spark"] = [round(v, 3) for _, v in d10[-66:]]       # ~3 months, daily
    z, why = zone(read)
    out = {"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "zone": z, "why": why, "now": read,
           "hist": h, "events": [], "analogs": None, "markets": markets(),
           "sources": "Yields, curve and recessions: Federal Reserve via FRED (St. Louis Fed); 1925-1953 long-term Treasury bonds (LTGOVTBD), "
                      "10-year from 1953 (GS10); recession months: NBER (USREC) · Live 10-year and MOVE index: Yahoo Finance (delayed) · Markets: Alpha Arcade, Polymarket, Kalshi"}
    yl, recm = unpack(h) if h.get("v") else ([], [])
    ym = dict(yl)
    out["events"] = [{"m": d, "label": lab, "kind": k, "y": ym.get(d)} for d, lab, k in EVENTS if ym.get(d) is not None]
    if ym and now10 is not None:
        out["analogs"] = analogs(yl, recm, now10)
    a = out["analogs"] or {}
    print("  Bonds: zone %s | 10y %s (30d %s) | curve %s | MOVE %s | %d markets | analog episodes %s, recession-within-12m %s%% vs base %s%%"
          % (z, now10, read.get("chg30"), read["curve"], read["move"], len(out["markets"]), a.get("n_episodes"), a.get("month_rate"), a.get("base_rate")))
    return out


if __name__ == "__main__":
    try:
        p = json.load(open("warroom.json")).get("bonds") or {}
    except Exception:
        p = {}
    json.dump(build(p), open("/tmp/bonds.json", "w"), separators=(",", ":"))
