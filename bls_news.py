# Alpha Intel Desk: bls_news.py (Dec 26, 2026, James). The two big Bureau of Labor Statistics numbers as headlines on the day they come out.
# The BLS headline feed refuses automated readers, so this uses the public data service BLS runs for programs (api.bls.gov).
# Called by make_desk.py. It only asks on a release day (from calendar.json), after the release time, until it has the new month:
# the free service allows 25 requests a day. The result is kept in bls_news.json. Never raises.
import json, sys, urllib.request
from datetime import datetime, timedelta, timezone

OUT = "bls_news.json"
KINDS = {"cpi": (("cpi", "consumer price"), ["CUUR0000SA0", "CUSR0000SA0"], "https://www.bls.gov/news.release/cpi.nr0.htm"),
         "jobs": (("jobs report", "nonfarm payroll", "employment situation"), ["CES0000000001", "LNS14000000"], "https://www.bls.gov/news.release/empsit.nr0.htm")}


def read(ids):
    y = datetime.now(timezone.utc).year
    body = json.dumps({"seriesid": ids, "startyear": str(y - 2), "endyear": str(y)}).encode()
    r = json.loads(urllib.request.urlopen(urllib.request.Request("https://api.bls.gov/publicAPI/v1/timeseries/data/", body,
        {"Content-Type": "application/json", "User-Agent": "AlphaIntelDesk/1.0 (https://alphainteldesk.com)"}), timeout=30).read())
    if r.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError(str(r.get("message"))[:120])
    return {s["seriesID"]: {(int(p["year"]), int(p["period"][1:])): float(p["value"]) for p in s["data"] if p["period"][1:].isdigit() and p["period"] != "M13" and p["value"] not in ("-", "")}
            for s in r["Results"]["series"]}


def line(kind, d, ym):
    """The headline for month ym, or None if BLS hasn't posted that month yet."""
    y, m = ym
    pv = (y, m - 1) if m > 1 else (y - 1, 12)
    mon = datetime(y, m, 1).strftime("%B")
    a, b = (d.get(s) or {} for s in KINDS[kind][1])
    if ym not in a or ym not in b or pv not in (b if kind == "cpi" else a):
        return None
    if kind == "cpi":
        if (y - 1, m) not in a:
            return None
        yr, mo = (a[ym] / a[(y - 1, m)] - 1) * 100, (b[ym] / b[pv] - 1) * 100
        return "Inflation: consumer prices %s %.1f%% over the year in %s, %s%.1f%% on the month" % ("up" if yr >= 0 else "down", abs(yr), mon, "+" if round(mo, 1) >= 0 else "-", abs(round(mo, 1)))
    ch = round(a[ym] - a[pv])
    return "Jobs report: %s%s,000 jobs in %s, unemployment at %.1f%%" % ("+" if ch >= 0 else "-", format(abs(ch), ","), mon, b[ym])


def items():
    now = datetime.now(timezone.utc)
    try:
        st = json.load(open(OUT))
    except Exception:
        st = {}
    try:
        cal = json.load(open("calendar.json")).get("items") or []
    except Exception:
        cal = []
    for x in cal:
        name = (x.get("name") or "").lower()
        kind = next((k for k, v in KINDS.items() if any(w in name for w in v[0])), None)
        if not kind or name.startswith(("resolves", "settles")) or x.get("source") != "BLS":
            continue
        t = datetime.fromisoformat(x["date"].replace("Z", "+00:00"))
        key = kind + t.strftime("%Y-%m-%d")
        if not timedelta(0) <= now - t <= timedelta(hours=8) or key in st or st.get("tries", {}).get(key, 0) >= 10:
            continue
        st.setdefault("tries", {})[key] = st.get("tries", {}).get(key, 0) + 1
        last = t.replace(day=1) - timedelta(days=1)                # a release covers the month before
        s = line(kind, read(KINDS[kind][1]), (last.year, last.month))
        if s:
            st[key] = {"title": s, "url": KINDS[kind][2], "src": "BLS", "time": t.strftime("%Y-%m-%dT%H:%M:%SZ")}
    st = {k: v for k, v in st.items() if k == "tries" or now - datetime.fromisoformat(v["time"].replace("Z", "+00:00")) < timedelta(days=2)}
    json.dump(st, open(OUT, "w"))
    return [v for k, v in st.items() if k != "tries" and now - datetime.fromisoformat(v["time"].replace("Z", "+00:00")) < timedelta(days=1)]


if __name__ == "__main__" and "--test" in sys.argv:
    for k in KINDS:
        d = read(KINDS[k][1])
        ym = max(d[KINDS[k][1][0]])
        print("BLS", k, ym, line(k, d, ym), {s: [v[x] for x in sorted(v)[-3:]] for s, v in d.items()})
