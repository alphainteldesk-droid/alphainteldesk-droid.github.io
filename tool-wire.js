/* Dec 30, 2026 (James): the four tool boxes are "connected by a single lit wire ... when the border does a complete border it transfers to the one next to it, as if it's all symbiotically connected".
   The light enters a box, fills its border both ways at once (cyan over the top, orange under), meets on the far side and crosses the wire into the next box.
   Four in a row: it runs back under the boxes to the first one, a closed circuit. Two by two and phones: it starts again at the first box. Measured from the page, so it fits any width. */
(function () {
  var row = document.querySelector('.t4'); if (!row || !row.animate) return;
  var NS = 'http://www.w3.org/2000/svg', still = window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches, svg = document.createElementNS(NS, 'svg'), old = '', on = [], t0 = performance.now(), seen = true;
  svg.setAttribute('class', 'tw'); svg.setAttribute('aria-hidden', 'true'); row.appendChild(svg);
  var add = function (c, d) { var p = document.createElementNS(NS, 'path'); p.setAttribute('class', c); p.setAttribute('d', d); p.setAttribute('pathLength', 100); svg.appendChild(p); return p; };
  /* the two ways round a box, from side a to side b ('l' to 'r' across, 't' to 'b' down) */
  function ways(b, down) { var r = b.r, x = b.x, y = b.y, X = x + b.w, Y = y + b.h, mx = (x + X) / 2, my = (y + Y) / 2, q = 'A' + r + ' ' + r + ' 0 0 ';
    return down ? ['M' + mx + ' ' + y + 'H' + (X - r) + q + '1 ' + X + ' ' + (y + r) + 'V' + (Y - r) + q + '1 ' + (X - r) + ' ' + Y + 'H' + mx, 'M' + mx + ' ' + y + 'H' + (x + r) + q + '0 ' + x + ' ' + (y + r) + 'V' + (Y - r) + q + '0 ' + (x + r) + ' ' + Y + 'H' + mx]
      : ['M' + x + ' ' + my + 'V' + (y + r) + q + '1 ' + (x + r) + ' ' + y + 'H' + (X - r) + q + '1 ' + X + ' ' + (y + r) + 'V' + my, 'M' + x + ' ' + my + 'V' + (Y - r) + q + '0 ' + (x + r) + ' ' + Y + 'H' + (X - r) + q + '0 ' + X + ' ' + (Y - r) + 'V' + my]; }
  /* a wire that leaves the right side of a, goes down to height y, back left, and into the left side of b */
  function back(a, b, y) { var g = 8, e = 5, s = a.x + a.w, m = a.y + a.h / 2, n = b.y + b.h / 2, up = n < y ? -1 : 1, q = function (cx, cy, x, z) { return 'Q' + cx + ' ' + cy + ' ' + x + ' ' + z; };
    return 'M' + s + ' ' + m + 'H' + (s + g - e) + q(s + g, m, s + g, m + e) + 'V' + (y - e) + q(s + g, y, s + g - e, y) + 'H' + (b.x - g + e) + q(b.x - g, y, b.x - g, y + up * e) + 'V' + (n - up * e) + q(b.x - g, n, b.x - g + e, n) + 'H' + b.x; }
  function build() { var o = row.getBoundingClientRect(), B = [].map.call(row.querySelectorAll('a'), function (a) { var c = a.getBoundingClientRect(); return { x: c.left - o.left + 1, y: c.top - o.top + 1, w: c.width - 2, h: c.height - 2, r: Math.max(2, (parseFloat(getComputedStyle(a).borderTopLeftRadius) || 12) - 1) }; });
    var key = JSON.stringify(B.map(function (b) { return [b.x, b.y, b.w, b.h].map(Math.round); })); if (B.length < 2 || key === old) return; old = key;
    on.forEach(function (a) { a.cancel(); }); on = []; svg.textContent = '';
    var cols = B.filter(function (b) { return Math.abs(b.y - B[0].y) < 4; }).length, down = cols === 1, S = [], t = 0, BOX = 3000, HOP = 420;      // milliseconds: round a box, across a wire
    B.forEach(function (b, i) { var n = B[i + 1], w = ways(b, down); S.push([t, t + BOX, w[0], 'c'], [t, t + BOX, w[1], 'o']); t += BOX; var d, ms = HOP;
      if (n && down) d = 'M' + (b.x + b.w / 2) + ' ' + (b.y + b.h) + 'V' + n.y; else if (n && Math.abs(n.y - b.y) < 4) d = 'M' + (b.x + b.w) + ' ' + (b.y + b.h / 2) + 'H' + n.x;
      else if (n) { d = back(b, n, (b.y + b.h + n.y) / 2); ms = 1100; } else if (cols === B.length) { d = back(b, B[0], b.y + b.h + 8); ms = 1700; }
      if (d) { S.push([t, t + ms, d, 'w']); t += ms; } else t += 900; });
    var T = t, f = function (x) { return Math.min(1, Math.max(0, x / T)); }, ends = function (d) { return d.match(/^M([\d.]+) ([\d.]+)/); };
    S.forEach(function (s) { if (s[3] === 'w') add('r', s[2]); });
    if (!still) S.forEach(function (s) { var a = f(s[0]), b = f(s[1]), wire = s[3] === 'w', stay = f(s[1] + (wire ? 250 : 350)), gone = f(s[1] + (wire ? 700 : 1100)), K = [{ strokeDashoffset: 100, opacity: 0, offset: 0 }], k = function (v, p, at) { K.push({ strokeDashoffset: v, opacity: p, offset: at }); };
      if (a > 0) k(100, 0, a); k(100, 1, Math.min(b, a + .0005)); k(0, 1, b);
      if (gone < 1) { k(0, 1, stay); k(0, 0, gone); k(0, 0, 1); } else k(0, wire ? 1 : 0, 1);
      on.push(add('f ' + s[3], s[2]).animate(K, { duration: T, iterations: Infinity }));
      var tip = add('h', s[2]), L = Math.min(50, 2200 / Math.max(1, tip.getTotalLength())); tip.style.strokeDasharray = L + ' 200';      // the bright tip: 22 pixels on every line
      var H = [{ strokeDashoffset: L, opacity: 0, offset: 0 }], h = function (v, p, at) { H.push({ strokeDashoffset: v, opacity: p, offset: at }); }; if (a > 0) h(L, 0, a); h(L, 1, Math.min(b, a + .0005)); h(L - 100, 1, b); if (b < .999) { h(L - 100, 0, Math.min(1, b + .0005)); h(L - 100, 0, 1); }
      on.push(tip.animate(H, { duration: T, iterations: Infinity })); });
    on.forEach(function (a) { a.currentTime = performance.now() - t0; if (!seen) a.pause(); }); }
  build(); if (window.ResizeObserver) new ResizeObserver(build).observe(row); else addEventListener('resize', build);
  if (window.IntersectionObserver) new IntersectionObserver(function (e) { seen = e[0].isIntersecting; on.forEach(function (a) { if (seen) a.play(); else a.pause(); }); }).observe(row);
})();
