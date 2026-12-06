"""Charts for the Bitcoin price-history Dossier (No. 6, Dec 6, 2026; frozen: this is the receipt).

Data: Coin Metrics community data (github.com/coinmetrics/data, csv/btc.csv, PriceUSD, daily close UTC) from Jul 18, 2010
to May 23, 2026, sampled weekly; month-end closes Jun-Oct 2026 from SimianX's Coin Metrics table (cross-checked against
TheRightTrader's monthly returns, within 0.2 points); Nov-Dec 2026 from Alpha Intel Desk's own desk feed.
Cycle and seasonality numbers are computed from the same series (see the Dossier text for the figures).
Series is kept next to this script as _data_bitcoin-price-history.json.
"""
import json, math, sys, os, datetime as D

C = {"line": "#3fdbe6", "hot": "#ffb347", "red": "#ff6b6b", "green": "#4ade80", "muted": "#95a8bc", "text": "#e8eef5"}
HERE = os.path.dirname(os.path.abspath(__file__))
SER = json.load(open(os.path.join(HERE, "_data_bitcoin-price-history.json")))

HALVINGS = [("2012-11-28", "1st halving"), ("2016-07-09", "2nd"), ("2020-05-11", "3rd"), ("2024-04-20", "4th")]
MARKS = [  # (date, close, label, up?)  closes from the series (Coin Metrics), Dec 5, 2026 from our desk feed
    ("2011-06-08", 29.03, "$29", True), ("2011-11-18", 2.11, "$2", False),
    ("2013-12-04", 1135, "$1,135", True), ("2015-01-14", 176, "$176", False),
    ("2017-12-16", 19641, "$19,641", True), ("2018-12-15", 3185, "$3,185", False),
    ("2021-11-08", 67542, "$67,542", True), ("2022-11-09", 15758, "$15,758", False),
    ("2025-10-06", 124824, "$124,824", True), ("2026-12-05", 42896, "$42,896", False)]


def day(s):
    return D.date.fromisoformat(s).toordinal()


def history():
    W, H, L, R, T, B = 900, 430, 66, 24, 22, 40
    x0, x1 = day("2010-07-01"), day("2027-01-31")
    X = lambda s: L + (day(s) - x0) / (x1 - x0) * (W - L - R)
    lo, hi = math.log10(0.03), math.log10(300000)
    Y = lambda p: T + (hi - math.log10(p)) / (hi - lo) * (H - T - B)
    o = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Bitcoin price on a log scale from 2010 to December 2026: five boom and bust cycles, peaks of $29, $1,135, $19,641, $67,542 and $124,824, each followed by a crash, with the four halvings marked">']
    for p, lab in [(0.1, "10¢"), (1, "$1"), (10, "$10"), (100, "$100"), (1000, "$1K"), (10000, "$10K"), (100000, "$100K")]:
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(p):.1f}" y2="{Y(p):.1f}" class="g"/><text x="{L-8}" y="{Y(p)+4:.1f}" text-anchor="end" class="ax">{lab}</text>')
    for yr in range(2011, 2027, 1):
        if yr % 2:
            o.append(f'<text x="{X(f"{yr}-07-01"):.1f}" y="{H-14}" text-anchor="middle" class="ax">{yr}</text>')
    for s, lab in HALVINGS:
        o.append(f'<line x1="{X(s):.1f}" x2="{X(s):.1f}" y1="{T}" y2="{H-B}" stroke="{C["muted"]}" stroke-dasharray="3 4" opacity=".55"/>'
                 f'<text x="{X(s)+4:.1f}" y="{T+10}" class="ax" style="font-size:11px">{lab}</text>')
    pts = " ".join(f"{X(d):.1f},{Y(p):.1f}" for d, p in SER)
    o.append(f'<polyline points="{pts}" fill="none" stroke="{C["line"]}" stroke-width="2" stroke-linejoin="round"/>')
    for s, p, lab, up in MARKS:
        col = C["green"] if up else C["red"]
        ty = Y(p) - 10 if up else Y(p) + 18
        o.append(f'<circle cx="{X(s):.1f}" cy="{Y(p):.1f}" r="4" fill="{col}"/><text x="{X(s):.1f}" y="{ty:.1f}" text-anchor="middle" class="callt" style="fill:{col};font-size:12px">{lab}</text>')
    o.append(f'<text x="{X("2026-12-06")-14:.1f}" y="{Y(42896)+38:.1f}" text-anchor="end" class="callt" style="fill:{C["hot"]};font-size:12px">Now ~$46K</text>')
    o.append("</svg>")
    return "".join(o)


CYC = [  # cycle, boom (low close -> peak close), crash (peak close -> next low close)
    ("2010–11", 574, -92.7), ("2011–13", 539, -84.5), ("2015–17", 112, -83.8), ("2018–21", 21, -76.7), ("2022–25", 7.9, -65.6)]


def cycles():
    W, H, L, M, R, T = 900, 300, 92, 450, 20, 34
    rh, gap = 34, 14
    o = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Each Bitcoin boom has been smaller than the last: 574 times, 539, 112, 21, then about 8 times. Each crash has been slightly shallower: minus 93, 85, 84, 77 and about 66 percent so far">']
    o.append(f'<text x="{L}" y="18" class="ax" style="fill:{C["green"]};font-size:13px">BOOM: low to peak (times)</text>')
    o.append(f'<text x="{M+40}" y="18" class="ax" style="fill:{C["red"]};font-size:13px">CRASH: peak to low</text>')
    BX = lambda v: L + math.log10(v) / math.log10(1000) * (M - L - 50)
    CX = lambda v: M + 40 + (-v) / 100 * (W - R - M - 120)
    for i, (lab, boom, crash) in enumerate(CYC):
        y = T + i * (rh + gap)
        last = i == len(CYC) - 1
        o.append(f'<text x="{L-12}" y="{y+rh/2+5:.1f}" text-anchor="end" class="ax" style="font-size:14px;fill:{C["text"]}">{lab}</text>')
        o.append(f'<rect x="{L}" y="{y}" width="{BX(boom)-L:.1f}" height="{rh}" rx="4" fill="{C["green"]}" opacity=".8"/>'
                 f'<text x="{BX(boom)+8:.1f}" y="{y+rh/2+5:.1f}" class="callt" style="fill:{C["green"]}">{boom:g}×</text>')
        o.append(f'<rect x="{M+40}" y="{y}" width="{CX(crash)-M-40:.1f}" height="{rh}" rx="4" fill="{C["red"]}" opacity="{".45" if last else ".8"}"/>'
                 f'<text x="{CX(crash)+8:.1f}" y="{y+rh/2+5:.1f}" class="callt" style="fill:{C["red"]}">{math.floor(crash + 0.5) if crash > 0 else -math.floor(-crash + 0.5)}%{" so far" if last else ""}</text>')
    o.append(f'<text x="{L}" y="{H-8}" class="ax" style="font-size:11px">Daily closing prices. Boom bars on a log scale. 2022–25 crash runs from the Oct 6, 2025 peak to the Dec 5, 2026 close.</text>')
    o.append("</svg>")
    return "".join(o)


SEAS = [("Jan", 0.4, 50), ("Feb", 11.7, 71), ("Mar", -0.1, 50), ("Apr", 10.0, 64), ("May", 3.1, 50), ("Jun", -0.7, 50),
        ("Jul", 8.0, 71), ("Aug", -7.5, 36), ("Sep", -2.4, 43), ("Oct", 13.0, 71), ("Nov", 7.5, 57), ("Dec", -3.4, 38)]


def seasons():
    W, H, L, R, T, B = 900, 300, 50, 20, 30, 62
    bw = (W - L - R) / 12
    Y = lambda v: T + (15 - v) / 30 * (H - T - B)
    o = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Bitcoin median return by calendar month, 2013 to 2026: strongest February, April, July and October; weakest August, September and December">']
    for v in (-15, -10, -5, 0, 5, 10, 15):
        lab = "0%" if v == 0 else f"{v:+d}%"
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="g"/><text x="{L-8}" y="{Y(v)+4:.1f}" text-anchor="end" class="ax">{lab}</text>')
    for i, (m, med, up) in enumerate(SEAS):
        x = L + i * bw + bw * 0.18
        w = bw * 0.64
        col = C["green"] if med > 0 else C["red"]
        y0, y1 = sorted((Y(0), Y(med)))
        o.append(f'<rect x="{x:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{max(1.5, y1-y0):.1f}" rx="3" fill="{col}" opacity=".82"/>')
        o.append(f'<text x="{x+w/2:.1f}" y="{(Y(med)-6) if med > 0 else (Y(med)+15):.1f}" text-anchor="middle" class="callt" style="fill:{col};font-size:12px">{med:+.1f}%</text>')
        o.append(f'<text x="{x+w/2:.1f}" y="{H-B+20:.1f}" text-anchor="middle" class="ax" style="font-size:13px;fill:{C["text"]}">{m}</text>')
        o.append(f'<text x="{x+w/2:.1f}" y="{H-B+38:.1f}" text-anchor="middle" class="ax" style="font-size:11px">{up}% up</text>')
    o.append("</svg>")
    return "".join(o)


if __name__ == "__main__":
    json.dump({"history": history(), "cycles": cycles(), "seasons": seasons()}, open(sys.argv[1] if len(sys.argv) > 1 else "/tmp/charts.json", "w"))
