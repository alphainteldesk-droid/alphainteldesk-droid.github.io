"""Chart for the 'future arriving faster' Dossier (Dec 3, 2026; frozen: this is the receipt).
METR task-completion time horizon doubling time: ~7 months 2019-2024 (Kwa et al. 2025, METR);
~4.3 months for models since 2023 (METR Time Horizon 1.1, Jan 2026: 130.8 days);
~3.6 months / ~110 days (METR TH1.1 + TH2 update, Nov 20, 2026)."""
import json, sys

C = {"bar": "#3fdbe6", "hot": "#ffb347", "muted": "#95a8bc"}
ROWS = [("2019–2024", "METR, March 2025", 7.0), ("Since 2023", "METR, January 2026", 4.3), ("Latest", "METR, November 2026", 3.6)]


def pace():
    W, H, L, R, T = 760, 250, 150, 70, 30
    rh, gap = 46, 22
    X = lambda v: L + v / 8.0 * (W - L - R)
    o = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="How long it takes the length of task an AI agent can finish to double: about 7 months in 2019 to 2024, about 4.3 months since 2023, about 3.6 months in the latest update">']
    for v in (0, 2, 4, 6, 8):
        o.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T-6}" y2="{H-34}" class="g"/><text x="{X(v):.1f}" y="{H-14}" text-anchor="middle" class="ax">{v} mo</text>')
    for i, (lab, src, v) in enumerate(ROWS):
        y = T + i * (rh + gap)
        col = C["hot"] if i == len(ROWS) - 1 else C["bar"]
        o.append(f'<text x="{L-12}" y="{y+rh/2-2:.1f}" text-anchor="end" class="ax" style="font-size:15px;fill:#e8eef5">{lab}</text>')
        o.append(f'<text x="{L-12}" y="{y+rh/2+15:.1f}" text-anchor="end" class="ax">{src}</text>')
        o.append(f'<rect x="{L}" y="{y}" width="{X(v)-L:.1f}" height="{rh}" rx="4" fill="{col}" opacity=".85"/>')
        o.append(f'<text x="{X(v)+8:.1f}" y="{y+rh/2+6:.1f}" class="callt" style="fill:{col}">{v:g} months</text>')
    o.append("</svg>")
    return "".join(o)


if __name__ == "__main__":
    json.dump({"pace": pace()}, open(sys.argv[1] if len(sys.argv) > 1 else "/tmp/charts.json", "w"))
