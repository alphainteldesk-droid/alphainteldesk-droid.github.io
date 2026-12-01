"""Charts for the Anthropic December unlock Dossier, drawn from Dec 1, 2026 data (frozen: this is the receipt).
Closes: StockAnalysis ANT history. Unlock-day moves: Fortune (FB), CNBC (Uber), Bloomberg (Rivian, intraday), Reuters (Arm).
Share prices: valuation / ~13.22B total outstanding common shares (CNBC), the count the market rules use."""
import json, datetime as dt

SHARES = 13.22e9
CLOSES = [("2026-11-19", 97.17), ("2026-11-20", 88.91), ("2026-11-23", 87.64), ("2026-11-24", 81.91),
          ("2026-11-25", 82.79), ("2026-11-27", 91.88), ("2026-11-30", 106.45)]
C = {"line": "#3fdbe6", "amber": "#ffb347", "red": "#ff6b6b", "green": "#3ee88a", "muted": "#95a8bc"}


def px(t):
    return t * 1e12 / SHARES


def path():
    W, H, L, Rm, T, B = 760, 320, 52, 18, 30, 36
    a, z = dt.date(2026, 11, 18), dt.date(2027, 1, 1)
    lo, hi = 70, 170
    X = lambda d: L + (d - a).days / (z - a).days * (W - L - Rm)
    Y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)
    o = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Anthropic daily closes since the Nov 19 IPO, with the December unlock, index and deadline dates and the $2 trillion share price">']
    for v in (80, 100, 120, 140, 160):
        o.append(f'<line x1="{L}" x2="{W-Rm}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="g"/><text x="{L-8}" y="{Y(v)+4:.1f}" text-anchor="end" class="ax">${v}</text>')
    for d, lab in ((dt.date(2026, 11, 19), "Nov 19"), (dt.date(2026, 12, 1), "Dec 1"), (dt.date(2026, 12, 15), "Dec 15"), (dt.date(2026, 12, 31), "Dec 31")):
        o.append(f'<text x="{X(d):.1f}" y="{H-12}" text-anchor="middle" class="ax">{lab}</text>')
    for d, lab in ((dt.date(2026, 12, 15), "Unlock"), (dt.date(2026, 12, 21), "Nasdaq-100"), (dt.date(2026, 12, 31), "Deadline")):
        o.append(f'<line x1="{X(d):.1f}" x2="{X(d):.1f}" y1="{T}" y2="{H-B}" class="ev"/><text x="{X(d)-5:.1f}" y="{H-B-8}" text-anchor="end" class="evt">{lab}</text>')
    p2 = px(2.0)
    o.append(f'<line x1="{L}" x2="{W-Rm}" y1="{Y(p2):.1f}" y2="{Y(p2):.1f}" class="call"/><text x="{L+6}" y="{Y(p2)-7:.1f}" class="callt">Our call: stays under $2T (about ${p2:.0f} a share)</text>')
    o.append(f'<line x1="{L}" x2="{W-Rm}" y1="{Y(83):.1f}" y2="{Y(83):.1f}" stroke="{C["muted"]}" stroke-dasharray="2 4"/><text x="{L+6}" y="{Y(83)+15:.1f}" class="evt">IPO price $83</text>')
    pts = [(X(dt.date.fromisoformat(d)), Y(v)) for d, v in CLOSES]
    o.append('<polyline points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f'" fill="none" stroke="{C["line"]}" stroke-width="2.6" stroke-linejoin="round"/>')
    for (x, y), (d, v) in zip(pts, CLOSES):
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.8" fill="{C["line"]}"><title>{d}: ${v:.2f}</title></circle>')
    x, y = pts[-1]
    o.append(f'<text x="{x+8:.1f}" y="{y+4:.1f}" class="lab" fill="{C["line"]}">$106.45</text>')
    o.append("</svg>")
    return "".join(o)


def unlocks():
    rows = [("Facebook, Aug 2012", -6.3, "close"), ("Uber, Nov 2019", -3.8, "close"), ("Rivian, May 2022", -20.0, "intraday, Ford selling"),
            ("Arm, Mar 2024", 2.1, "close"), ("Typical (studies)", -2.0, "1% to 3% drop")]
    W, H, L, Rm, T = 760, 250, 170, 150, 14
    rh = (H - T - 10) / len(rows)
    zero = L + (W - L - Rm) * 20 / 23
    sc = (W - L - Rm) / 23
    o = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Share price move on lockup expiry day: Facebook, Uber, Rivian, Arm and the study average">']
    o.append(f'<line x1="{zero:.1f}" x2="{zero:.1f}" y1="{T-4}" y2="{H-6}" class="g"/>')
    for i, (lab, v, note) in enumerate(rows):
        y = T + i * rh + rh * 0.2
        h = rh * 0.6
        col = C["green"] if v > 0 else (C["amber"] if "Typical" in lab else C["red"])
        x0 = zero if v > 0 else zero + v * sc
        o.append(f'<text x="{L-10}" y="{y+h/2+4:.1f}" text-anchor="end" class="ax">{lab}</text>')
        o.append(f'<rect x="{x0:.1f}" y="{y:.1f}" width="{abs(v)*sc:.1f}" height="{h:.1f}" rx="3" fill="{col}"/>')
        tx = (zero + v * sc + 8) if v > 0 else (zero + 8)
        o.append(f'<text x="{tx:.1f}" y="{y+h/2+4:.1f}" class="lab" fill="{col}">{"+" if v > 0 else "−"}{abs(v):.1f}%</text>')
        o.append(f'<text x="{tx+52:.1f}" y="{y+h/2+4:.1f}" class="evt">{note}</text>')
    o.append("</svg>")
    return "".join(o)


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/dossier4/charts.json"
    json.dump({"path": path(), "unlocks": unlocks()}, open(out, "w"))
    for t in (1.5, 1.6, 1.75, 2.0, 2.25, 2.5, 3.0):
        print("↑$%sT  $%.2f  %+.1f%%" % (t, px(t), (px(t) / 106.45 - 1) * 100))
