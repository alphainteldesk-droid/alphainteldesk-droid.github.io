"""Map + price chart for the Cuba Dossier (frozen Dec 25, 2026: this is the receipt).
Map: Natural Earth 10m via world-atlas (public domain). Prices: our saved matches.json, one reading a day at about 4:45 PM ET,
Polymarket "US strike on Cuba by...?" (earlier title "US military action against Cuba by...?"), December 31 outcome."""
import json, math, sys
TOPO = sys.argv[1]                                   # world-atlas countries-10m.json
P = [(8,4.8),(9,3.6),(10,2.8),(11,3.9),(12,17.4),(13,9.8),(14,9.2),(15,8.7),(16,7.0),(17,7.1),(18,16.6),(19,12.6),(20,11.6),(21,9.6),(22,9.6),(23,10.4),(24,8.9),(25,14.4)]
NOW = (25.27, 19.4)


def rings():
    d = json.load(open(TOPO)); tr = d["transform"]; (sx, sy), (tx, ty) = tr["scale"], tr["translate"]
    arcs = []
    for a in d["arcs"]:
        x = y = 0; o = []
        for dx, dy in a:
            x += dx; y += dy; o.append((x * sx + tx, y * sy + ty))
        arcs.append(o)
    def ring(ix):
        o = []
        for i in ix:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            o += a if not o else a[1:]
        return o
    for g in d["objects"]["countries"]["geometries"]:
        for poly in ([g["arcs"]] if g["type"] == "Polygon" else g.get("arcs") or []):
            yield g["properties"]["name"], ring(poly[0])


def cmap():
    L0, L1, B0, B1 = -86.2, -72.6, 18.5, 26.2
    W = 760; k = math.cos(math.radians(23)); s = W / ((L1 - L0) * k); H = round((B1 - B0) * s)
    X = lambda lo: (lo - L0) * k * s
    Y = lambda la: (B1 - la) * s
    o = ['<svg viewBox="0 0 %d %d" class="chart" role="img" aria-label="Map of Cuba and Florida: Key West, Havana, the Navy ship sighting off northern Cuba on December 24, and the US base at Guantanamo Bay"><rect width="%d" height="%d" fill="#0f1217"/>' % (W, H, W, H)]
    for name, r in rings():
        xs, ys = [p[0] for p in r], [p[1] for p in r]
        if max(xs) < L0 or min(xs) > L1 or max(ys) < B0 or min(ys) > B1:
            continue
        pts, last = [], None
        for lo, la in r:
            q = (max(-60, min(W + 60, X(lo))), max(-60, min(H + 60, Y(la))))
            if last is None or abs(q[0] - last[0]) + abs(q[1] - last[1]) > 1.1:
                pts.append(q); last = q
        if len(pts) > 2:
            o.append('<path d="M%sZ" fill="%s" stroke="#ffb347" stroke-width="%s"/>' % ("L".join("%.1f,%.1f" % p for p in pts), "#3a4352" if name == "Cuba" else "#232933", "1.2" if name == "Cuba" else ".7"))
    kx, ky, hx, hy = X(-81.78), Y(24.55), X(-82.36), Y(23.14)
    o.append('<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="#e7eaf0" stroke-dasharray="4 5"/>' % (kx, ky, hx, hy))
    T = lambda x, y, t, c="#e7eaf0", a="start", z=22: '<text x="%.0f" y="%.0f" text-anchor="%s" style="font:700 %dpx Space Grotesk,system-ui,sans-serif;fill:%s;paint-order:stroke;stroke:#0f1217;stroke-width:4px">%s</text>' % (x, y, a, z, c, t)
    dot = lambda x, y, c, r=6: '<circle cx="%.0f" cy="%.0f" r="%d" fill="%s" opacity=".25"/><circle cx="%.0f" cy="%.0f" r="%d" fill="%s" stroke="#0f1217" stroke-width="2"/>' % (x, y, r * 3, c, x, y, r, c)
    o += [dot(kx, ky, "#5aa9ff"), T(kx - 14, ky - 10, "Key West", a="end"), T((kx + hx) / 2 + 14, (ky + hy) / 2 + 6, "about 90 miles", "#c5ccd8", z=20),
          dot(hx, hy, "#e7eaf0", 5), T(hx - 14, hy + 4, "Havana", a="end")]
    wx, wy = X(-76.55), Y(21.36)
    o += [dot(wx, wy, "#ff2f3f"), T(W - 8, wy - 54, "Dec 24: Navy sea base with", "#ff8a92", "end"), T(W - 8, wy - 28, "helicopters, ~12 km offshore", "#ff8a92", "end")]
    gx, gy = X(-75.14), Y(19.9)
    o += [dot(gx, gy, "#ff2f3f"), T(gx - 6, gy + 34, "Guantánamo Bay: Marines", "#ff8a92", "middle"), T(gx - 6, gy + 60, "arriving, drills under way", "#ff8a92", "middle")]
    return "".join(o) + "</svg>"


def prices():
    W, H, L, R, TT, B = 560, 270, 44, 84, 22, 36
    X = lambda d: L + (d - 8) / (25.4 - 8) * (W - L - R)
    Y = lambda v: TT + (24 - v) / 24 * (H - TT - B)
    o = ['<svg viewBox="0 0 %d %d" class="chart" role="img" aria-label="Polymarket price of a US strike on Cuba by December 31: 4.8 cents on December 8, 8.9 on December 24, 19.4 on the night of December 25">' % (W, H)]
    for v in (0, 5, 10, 15, 20):
        o.append('<line x1="%d" x2="%d" y1="%.0f" y2="%.0f" class="g"/><text x="%d" y="%.0f" text-anchor="end" class="ax">%d¢</text>' % (L, W - R, Y(v), Y(v), L - 8, Y(v) + 4, v))
    for d in (8, 12, 16, 20, 24):
        o.append('<text x="%.0f" y="%d" text-anchor="middle" class="ax">Dec %d</text>' % (X(d), H - 10, d))
    pts = P + [NOW]
    o.append('<polyline points="%s" fill="none" stroke="#5aa9ff" stroke-width="2.6" stroke-linejoin="round"/>' % " ".join("%.1f,%.1f" % (X(d), Y(v)) for d, v in pts))
    for d, v, t, dy, a in ((12, 17.4, "17¢", -12, "middle"), (18, 16.6, "17¢", -12, "middle"), (24, 8.9, "9¢", 22, "middle")):
        o.append('<circle cx="%.1f" cy="%.1f" r="4" fill="#5aa9ff"/><text x="%.1f" y="%.1f" text-anchor="%s" class="evt">%s</text>' % (X(d), Y(v), X(d), Y(v) + dy, a, t))
    o.append('<circle cx="%.1f" cy="%.1f" r="6" fill="#ff2f3f"/><text x="%.1f" y="%.1f" style="font:700 22px Space Grotesk,sans-serif;fill:#ff8a92">19¢</text><text x="%.1f" y="%.1f" class="ax">Dec 25</text>' % (X(NOW[0]), Y(NOW[1]), X(NOW[0]) + 13, Y(NOW[1]) + 6, X(NOW[0]) + 13, Y(NOW[1]) + 24))
    return "".join(o) + "</svg>"


json.dump({"map": cmap(), "prices": prices()}, open(sys.argv[2], "w"), ensure_ascii=False)
