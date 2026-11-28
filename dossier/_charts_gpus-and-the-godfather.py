"""Chart for Dossier No. 3 (GPUs and the godfather): what an hour on each Nvidia data-center GPU is expected to cost,
read from the prediction markets on Nov 28, 2026 (frozen: this is the receipt). Market-implied December 2026 average
rental price per GPU-hour (where each site's "Above $X" odds cross 50%), from gpu.json on the Intel Hub GPU PRICES tab.
Prints {"CHART": "<svg ...>"} for make_dossier.py.  Usage: python3 _charts_gpus-and-the-godfather.py > charts.json"""
import json

ROWS = [  # GPU, what it is, memory, Polymarket Dec 2026, Alpha Arcade Dec 2026 (None = no Alpha market that month)
    ("H100", "Hopper, 2022", "80 GB", 3.08, None),
    ("H200", "Hopper, 2024", "141 GB", 6.62, None),
    ("B200", "Blackwell, 2024", "192 GB", 9.44, 9.38),
]


def chart():
    W, H, L, R, T = 760, 250, 190, 90, 30
    bh, gap = 34, 30
    mx = 10.5
    X = lambda v: L + v / mx * (W - L - R)
    o = ['<svg viewBox="0 0 %d %d" class="chart" role="img" aria-label="Expected December 2026 average rental price per GPU-hour: '
         'H100 about $3.08, H200 about $6.62, B200 about $9.44 (Polymarket) and $9.38 (Alpha Arcade)">' % (W, H)]
    for v in (0, 2, 4, 6, 8, 10):
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="g"/><text x="%.1f" y="%d" text-anchor="middle" class="ax">$%d</text>'
                 % (X(v), X(v), T - 6, H - 30, X(v), H - 12, v))
    for i, (g, gen, mem, poly, alpha) in enumerate(ROWS):
        y = T + i * (bh + gap)
        o.append('<text x="%d" y="%.1f" class="lab" style="fill:#e8eef5" text-anchor="end">%s</text>' % (L - 14, y + 15, g))
        o.append('<text x="%d" y="%.1f" class="ax" text-anchor="end">%s · %s</text>' % (L - 14, y + 31, gen, mem))
        o.append('<rect x="%d" y="%d" width="%.1f" height="%d" rx="3" fill="#3fdbe6" opacity=".85"/>' % (L, y, X(poly) - L, bh))
        o.append('<text x="%.1f" y="%.1f" class="lab" style="fill:#e8eef5">$%.2f</text>' % (X(poly) + 8, y + 22, poly))
        if alpha is not None:
            o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="#ffb347" stroke-width="3"/>' % (X(alpha), X(alpha), y - 6, y + bh + 6))
            o.append('<text x="%.1f" y="%d" class="ax" text-anchor="middle" style="fill:#ffb347">Alpha $%.2f</text>' % (X(alpha), y - 10, alpha))
    o.append('</svg>')
    return "".join(o)


print(json.dumps({"CHART": chart()}))
