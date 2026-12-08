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

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept": "text/csv,*/*"}
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="

# Events marked on the chart. Only the date and label are written here; the yield shown is read from the data.
EVENTS = [("1929-10", "1929 crash", "crash"), ("1937-05", "1937 recession", "crash"), ("1950-06", "Post-war boom", "boom"),
          ("1966-01", "Go-go '60s", "boom"), ("1974-09", "1973–74 crash", "crash"), ("1981-09", "Inflation peak", "crash"),
          ("1987-10", "Black Monday", "crash"), ("1998-01", "'90s boom", "boom"), ("2000-03", "Dot-com top", "crash"),
          ("2008-09", "Lehman / 2008", "crash"), ("2020-03", "Covid crash", "crash"), ("2021-11", "2021 boom", "boom")]


def get(url, timeout=30):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read().decode("utf-8", "replace")


# Official NBER business-cycle dates (peak month, trough month): fallback for recession shading when FRED is unreachable.
NBER = [("1926-10", "1927-11"), ("1929-08", "1933-03"), ("1937-05", "1938-06"), ("1945-02", "1945-10"), ("1948-11", "1949-10"),
        ("1953-07", "1954-05"), ("1957-08", "1958-04"), ("1960-04", "1961-02"), ("1969-12", "1970-11"), ("1973-11", "1975-03"),
        ("1980-01", "1980-07"), ("1981-07", "1982-11"), ("1990-07", "1991-03"), ("2001-03", "2001-11"), ("2007-12", "2009-06"),
        ("2020-02", "2020-04")]
FRED_OK = [True]          # Dec 3: FRED timed out from GitHub's servers; after one failure, skip it for the rest of the run


def fred(series):
    """[(YYYY-MM-DD, float)] from FRED's no-key CSV; missing values ('.') skipped."""
    if not FRED_OK[0]:
        raise IOError("FRED skipped (timed out earlier this run)")
    try:
        txt = get(FRED + series, timeout=45)
    except Exception:
        FRED_OK[0] = False
        raise
    out = []
    for row in list(csv.reader(io.StringIO(txt)))[1:]:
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


def shiller_csv():
    """Robert Shiller's monthly long-term government bond yield (1871-), via datahub.io's CSV copy."""
    rows = list(csv.DictReader(io.StringIO(get("https://datahub.io/core/s-and-p-500/r/data.csv", timeout=45))))
    out = {}
    for r in rows:
        try:
            v = float(r.get("Long Interest Rate") or "")
        except ValueError:
            continue
        if v > 0:
            out[r["Date"][:7]] = v
    return out


def shiller_xls():
    """Same series from Shiller's own spreadsheet (needs xlrd, installed by the workflow for gas.py)."""
    import xlrd
    raw = urllib.request.urlopen(urllib.request.Request("http://www.econ.yale.edu/~shiller/data/ie_data.xls", headers=UA), timeout=45).read()
    sh = xlrd.open_workbook(file_contents=raw).sheet_by_name("Data")
    out = {}
    for i in range(8, sh.nrows):
        d, v = sh.cell_value(i, 0), sh.cell_value(i, 6)
        try:
            y, m = str("%.2f" % float(d)).split(".")
            if float(v) > 0:
                out["%s-%s" % (y, "10" if m == "1" else m.zfill(2))] = float(v)
        except (ValueError, TypeError):
            continue
    return out


def yahoo_hist(sym, rng, iv):
    """[(YYYY-MM-DD, close)] from Yahoo's chart API."""
    s = urllib.request.quote(sym)
    for host in ("query1", "query2"):
        try:
            r = json.loads(get("https://%s.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=%s" % (host, s, rng, iv)))["chart"]["result"][0]
            out = []
            for ts, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]):
                if c is not None:
                    out.append((datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d"), c / 10 if c > 20 else c))
            return out
        except Exception as err:
            last = err
    raise IOError("Yahoo %s history failed: %s" % (sym, last))


def treasury():
    """Official Treasury daily par yield curve (this year + last): [(date, 3m, 2y, 10y)]."""
    out = []
    y0 = datetime.now(timezone.utc).year
    for y in (y0 - 1, y0):
        try:                                   # documented XML feed (home.treasury.gov/treasury-daily-interest-rate-xml-feed)
            x = get("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml"
                    "?data=daily_treasury_yield_curve&field_tdr_date_value=%d" % y, timeout=45)
            for e in re.findall(r"<m:properties>(.*?)</m:properties>", x, re.S):
                f = dict(re.findall(r"<d:(\w+)[^>]*>([^<]*)</d:\w+>", e))
                try:
                    out.append((f["NEW_DATE"][:10], float(f["BC_3MONTH"]), float(f["BC_2YEAR"]), float(f["BC_10YEAR"])))
                except (KeyError, ValueError):
                    continue
            continue
        except Exception as err:
            print("  Bonds: Treasury XML %d failed: %s" % (y, err))
        url = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/%d/all"
               "?type=daily_treasury_yield_curve&field_tdr_date_value=%d&submit=time+series+1" % (y, y))
        try:
            rows = list(csv.DictReader(io.StringIO(get(url, timeout=45))))
        except Exception as err:                # Dec 3: one missing year must not lose the other
            print("  Bonds: Treasury CSV %d failed: %s" % (y, err))
            continue
        for r in rows:
            try:
                mo, dd, yy = r["Date"].split("/")
                out.append(("%s-%s-%s" % (yy, mo, dd), float(r["3 Mo"]), float(r["2 Yr"]), float(r["10 Yr"])))
            except (KeyError, ValueError):
                continue
    if not out:
        raise IOError("no Treasury data")
    return sorted(set(out))


def cnbc(symbols):
    """Live-ish quotes from CNBC's public quote service: {symbol: float}. US10Y / US2Y / US3M are Treasury yields."""
    url = ("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=%s"
           "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json" % urllib.request.quote("|".join(symbols)))
    d = json.loads(get(url, timeout=30))
    out = {}
    for q in ((d.get("FormattedQuoteResult") or {}).get("FormattedQuote") or []):
        try:
            out[q["symbol"]] = float(str(q.get("last")).replace("%", "").replace(",", ""))
        except (KeyError, ValueError):
            pass
    return out


def treasury_months(n=3):
    """Official Treasury daily par yield curve, month files (newest n months): [(date, 3m, 2y, 10y)]."""
    out, d = [], datetime.now(timezone.utc)
    for i in range(n):
        y, m = d.year, d.month - i
        while m < 1:
            y, m = y - 1, m + 12
        ym = "%d%02d" % (y, m)
        url = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/all/%s"
               "?type=daily_treasury_yield_curve&field_tdr_date_value_month=%s&page&_format=csv" % (ym, ym))
        try:
            for r in csv.DictReader(io.StringIO(get(url, timeout=30))):
                try:
                    mo, dd, yy = r["Date"].split("/")
                    out.append(("%s-%s-%s" % (yy, mo, dd), float(r["3 Mo"]), float(r["2 Yr"]), float(r["10 Yr"])))
                except (KeyError, ValueError):
                    continue
        except Exception as err:
            print("  Bonds: Treasury month %s failed: %s" % (ym, err))
    if not out:
        raise IOError("no Treasury month data")
    return sorted(set(out))


def stooq(sym):
    """Daily closes from Stooq (free CSV, no key), e.g. 10usy.b / 2usy.b / 3musy.b: [(date, close)]."""
    rows = list(csv.DictReader(io.StringIO(get("https://stooq.com/q/d/l/?s=%s&i=d" % sym, timeout=30))))
    out = [(r["Date"], float(r["Close"])) for r in rows if r.get("Close") not in (None, "", "N/D")]
    if not out:
        raise IOError("Stooq %s: empty" % sym)
    return out[-200:]


def history(prev):
    """Monthly yields 1925-now + recession months. Cached; refetched when older than a day."""
    h = prev.get("hist") or {}
    if h.get("at") and time.time() - h["at"] < 86400 and h.get("v"):
        return h
    allm, note = {}, ""
    try:
        old = {d[:7]: v for d, v in fred("LTGOVTBD") if d[:7] < "1953-04"}
        new = {d[:7]: v for d, v in fred("GS10") if d[:7] >= "1953-04"}
        allm, note = {**old, **new}, "Before 1953 the line is long-term Treasury bonds (Federal Reserve); from 1953, the 10-year."
    except Exception as err:
        print("  Bonds: FRED history failed (%s), trying Shiller" % err)
        for fn in (shiller_csv, shiller_xls):
            try:
                allm = {k: v for k, v in fn().items() if k >= "1925-01"}
                if allm:
                    note = "Long-term US government bond yield: Robert Shiller's data (Yale) to its latest month."
                    break
            except Exception as e2:
                print("  Bonds:", fn.__name__, "failed:", e2)
    try:                                              # fill recent months (Shiller lags) or everything since 1962 if nothing else worked
        ym = {}
        for d, v in yahoo_hist("^TNX", "max", "1mo"):
            ym[d[:7]] = v
        last = max(allm) if allm else "0000"
        for k, v in ym.items():
            if k > last:
                allm[k] = v
        if note.startswith("Long-term US government bond yield: Robert Shiller") and any(k > last for k in ym):
            note = note[:-1] + ", then the 10-year from Yahoo Finance."     # Dec 8: credit Yahoo only when it filled months
        if not note:
            note = "The 10-year Treasury yield from Yahoo Finance (from 1962)."
    except Exception as err:
        print("  Bonds: Yahoo history failed:", err)
    if not allm:
        raise IOError("no history source worked")
    first, last = min(allm), max(allm)
    v, m = [], first
    while m <= last:
        v.append(allm.get(m))
        m = _next(m)
    try:
        rec = spans([d[:7] for d, x in fred("USREC") if x >= 1 and d >= "1925"])
    except Exception:
        rec = [[_add(a, 1), b] for a, b in NBER]     # NBER counts recession months from the month after the peak
    print("  Bonds: history %d months (%s to %s), %d recessions | %s" % (len(v), first, last, len(rec), note))
    return {"at": int(time.time()), "start": first, "v": v, "rec": rec, "note": note}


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
        out.append({"k": "speed", "lv": lv, "t": "10-year moved %+.2f points %s (%s)" % (ch, r.get("chg30_note") or "in 30 days", ["normal pace", "fast move", "very fast move"][lv])})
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
    if not any(x["k"] in ("speed", "curve") for x in out):     # Dec 3: no mood without the speed or the curve
        return "CHECKING", out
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
    # Dec 8: FRED times out from GitHub on every run (45 s wasted each time). After a timeout, skip it for 12 hours.
    if time.time() - (prev.get("fred_fail_at") or 0) < 12 * 3600:
        FRED_OK[0] = False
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
    tr = []
    if not r.get("c2"):
        for name, fn in (("Treasury month files", treasury_months), ("Treasury year files", treasury)):
            try:
                tr = fn()
                print("  Bonds: curve from %s (%d days, latest %s)" % (name, len(tr), tr[-1][0]))
                break
            except Exception as err:
                print("  Bonds: %s failed: %s" % (name, err))
    if not r.get("c2") and not tr:
        try:
            s10, s2, s3 = stooq("10usy.b"), dict(stooq("2usy.b")), dict(stooq("3musy.b"))
            tr = [(d, s3[d], s2[d], v) for d, v in s10 if d in s2 and d in s3]
            print("  Bonds: curve from Stooq (%d days, latest %s)" % (len(tr), tr[-1][0] if tr else None))
        except Exception as err:
            print("  Bonds: Stooq failed:", err)
    if not r.get("c2") and tr:
        r["d2"] = [(d, y2) for d, _, y2, _ in tr]
        r["c2"] = [(d, round(y10 - y2, 2)) for d, _, y2, y10 in tr]
        r["c3m"] = [(d, round(y10 - m3, 2)) for d, m3, _, y10 in tr]
    live = {}
    try:                                               # Dec 3: CNBC's quote service for today's yields (intraday)
        live = cnbc(["US10Y", "US2Y", "US3M", ".MOVE", "MOVE"])
        print("  Bonds: CNBC", live)
    except Exception as err:
        print("  Bonds: CNBC failed:", err)
    # Dec 8: Yahoo answers 429 to GitHub on every run; only ask it when CNBC didn't give us the number
    q10 = None if live.get("US10Y") else yahoo("^TNX")
    qm = None if (live.get(".MOVE") or live.get("MOVE")) else yahoo("^MOVE")
    if live.get("US10Y"):
        q10 = q10 or {"v": round(live["US10Y"], 3), "t": int(time.time())}
    if not qm and (live.get(".MOVE") or live.get("MOVE")):
        qm = {"v": live.get(".MOVE") or live.get("MOVE"), "t": int(time.time())}
    if not r.get("d10") and tr:                       # Treasury's own 10-year series when Yahoo is busy
        r["d10"] = [(d, y10) for d, _, _, y10 in tr]
    if not r.get("d10"):                               # Dec 8: Yahoo only after Treasury's own files (Yahoo 429s GitHub)
        try:
            r["d10"] = yahoo_hist("^TNX", "6mo", "1d")
        except Exception as err:
            print("  Bonds:", err)
    if not r.get("d10"):
        try:
            r["d10"] = stooq("10usy.b")
        except Exception as err:
            print("  Bonds: Stooq 10-year failed:", err)
    if not q10:                                        # Dec 3: Yahoo rate-limits GitHub at times; the morning desk read ^TNX minutes ago
        try:
            t = (json.load(open("desk.json")).get("quotes") or {}).get("tnx") or json.load(open("desk.json")).get("tnx")
            if t and t.get("price"):
                q10 = {"v": round(float(t["price"]), 3), "t": 0}
        except Exception:
            pass
    pn = prev.get("now") or {}
    d10 = r.get("d10") or []
    now10 = q10["v"] if q10 else (d10[-1][1] if d10 else pn.get("y10"))
    if not qm and pn.get("move") is not None:
        qm = {"v": pn["move"], "t": 0}
    read = {"y10": now10, "y10_t": q10["t"] if q10 else None,
            "y2": r["d2"][-1][1] if r.get("d2") else None, "y2_d": r["d2"][-1][0] if r.get("d2") else None,
            "curve": r["c2"][-1][1] if r.get("c2") else None, "curve_d": r["c2"][-1][0] if r.get("c2") else None,
            "curve3m": r["c3m"][-1][1] if r.get("c3m") else None,
            "curve_min6": min(v for _, v in r["c2"][-130:]) if r.get("c2") else None,
            "move": qm["v"] if qm else None}
    for k in ("y2", "y2_d", "curve", "curve_d", "curve3m", "curve_min6"):
        if read.get(k) is None and pn.get(k) is not None:
            read[k] = pn[k]
    if live.get("US10Y") and live.get("US2Y"):           # today's curve, not yesterday's close
        read["y2"], read["curve"], read["curve_d"] = live["US2Y"], round(live["US10Y"] - live["US2Y"], 2), datetime.now(timezone.utc).strftime("%Y-%m-%d")
        read["y2_d"] = read["curve_d"]
        if live.get("US3M"):
            read["curve3m"] = round(live["US10Y"] - live["US3M"], 2)
    own = [tuple(x) for x in (prev.get("own10") or [])]          # Dec 3: our own daily 10-year log (one reading a day), 120 days
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if now10 is not None:
        own = [x for x in own if x[0] != today] + [(today, now10)]
    own = own[-120:]
    if not d10 and len(own) > 22:
        d10 = own
    if d10 and now10 is not None and len(d10) > 22:
        read["chg30"] = round(now10 - d10[-22][1], 2)             # ~21 trading days back
        read["spark"] = [round(v, 3) for _, v in d10[-66:]]       # ~3 months, daily
    elif now10 is not None and h.get("v"):                       # until there is a month of daily readings: vs last month's average
        yl = unpack(h)[0]
        lm = _add(today[:7], -1)
        base = next((v for m, v in reversed(yl) if m <= lm), None)
        if base is not None:
            read["chg30"], read["chg30_note"] = round(now10 - base, 2), "vs last month's average"
    z, why = zone(read)
    out = {"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "zone": z, "why": why, "now": read, "own10": own,
           "hist": h, "events": [],
           "fred_fail_at": (prev.get("fred_fail_at") if not FRED_OK[0] and prev.get("fred_fail_at") and time.time() - prev["fred_fail_at"] < 12 * 3600
                            else (time.time() if not FRED_OK[0] else None)), "analogs": None, "markets": markets(),
           "sources": "History: " + (h.get("note") or "") + " Recessions: NBER. Curve: Federal Reserve (FRED) or US Treasury daily yield curve. "
                      "Live yields and MOVE index: CNBC / Yahoo Finance (delayed). Markets: Alpha Arcade, Polymarket, Kalshi."}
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
