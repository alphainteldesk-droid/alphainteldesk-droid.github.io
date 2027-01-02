/* Dec 30, 2026 (owner): the four tool boxes are "connected by a single lit wire ... when the border does a complete border it transfers to the one next to it, as if it's all symbiotically connected".
   The light enters a box, fills its border both ways at once (cyan clockwise, orange the other way), meets on the far side and crosses the wire into the next box.
   At the last box it turns around: "when the borders meet up in the middle, then it just reverses and goes back the other way. So it just goes back and forth" (no line under the boxes).
   Four in a row, two by two (a snake: 1, 2, then down to 4, then 3) or stacked on phones. Measured from the page, so it fits any width. */
(function () {
  var row = document.querySelector('.t4'); if (!row || !row.animate) return;
  var NS = 'http://www.w3.org/2000/svg', still = window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches, svg = document.createElementNS(NS, 'svg'), old = '', on = [], t0 = performance.now(), seen = true, BOX = 2700, HOP = 420;      // milliseconds: round a box, across a wire
  svg.setAttribute('class', 'tw'); svg.setAttribute('aria-hidden', 'true'); row.appendChild(svg);
  var add = function (c, d) { var p = document.createElementNS(NS, 'path'); p.setAttribute('class', c); p.setAttribute('d', d); p.setAttribute('pathLength', 100); svg.appendChild(p); return p; };
  /* sides: 0 top, 1 right, 2 bottom, 3 left */
  function mid(b, s) { if (!s && b.px) return [b.px, b.y]; return [[b.x + b.w / 2, b.y], [b.x + b.w, b.y + b.h / 2], [b.x + b.w / 2, b.y + b.h], [b.x, b.y + b.h / 2]][s]; }
  function way(b, s, e, cw) { var r = b.r, x = b.x, y = b.y, X = x + b.w, Y = y + b.h, K = [[[X - r, y], [X, y + r]], [[X, Y - r], [X - r, Y]], [[x + r, Y], [x, Y - r]], [[x, y + r], [x + r, y]]], v = cw ? 1 : -1, d = !s && b.px ? 'M' + (b.px + v * 6) + ' ' + (y - 8) + 'Q' + (b.px + v * 6) + ' ' + y + ' ' + (b.px + v * 14) + ' ' + y : 'M' + mid(b, s);      // the piped box: the light comes down the two sides of the pipe's mouth
      // K[i] = the corner after side i, clockwise
    while (s !== e) { var c = cw ? K[s] : K[(s + 3) % 4].slice().reverse(); d += 'L' + c[0] + 'A' + r + ' ' + r + ' 0 0 ' + (cw ? 1 : 0) + ' ' + c[1]; s = (s + (cw ? 1 : 3)) % 4; } return d + 'L' + mid(b, e); }
  function build() { var o = row.getBoundingClientRect(), B = [].map.call(row.querySelectorAll('a'), function (a) { var c = a.getBoundingClientRect(); return { x: c.left - o.left + 1, y: c.top - o.top + 1, w: c.width - 2, h: c.height - 2, r: Math.max(2, (parseFloat(getComputedStyle(a).borderTopLeftRadius) || 12) - 1) }; });
    var pc = row.querySelector('.ld-p'), px = pc && pc.offsetParent && parseFloat(pc.style.left) ? parseFloat(pc.style.left) + 2 : 0, key = px + JSON.stringify(B.map(function (b) { return [b.x, b.y, b.w, b.h].map(Math.round); })); if (B.length < 2 || key === old) return; old = key;
    on.forEach(function (a) { a.cancel(); }); on = []; svg.textContent = '';
    /* Jan 1 (owner's drawing): the pipe from the animation lands in the Intel Hub box, so the light starts there: along the row, or round the four, or down the stack */
    var hb = row.querySelector('.t-h'), H = B[[].indexOf.call(row.querySelectorAll('a'), hb)], piped = px > 0, two = B.some(function (b) { return H && b !== H && Math.abs(b.y - H.y) < 4; }) && B.some(function (b) { return H && Math.abs(b.y - H.y) > 4; });
    if (H && piped) H.px = Math.min(H.x + H.w - H.r - 2, Math.max(H.x + H.r + 2, H.x - 1 + px));
    if (two) { var U = B.filter(function (b) { return Math.abs(b.y - H.y) < 4; }).sort(function (a, b) { return b.x - a.x; }), L = B.filter(function (b) { return U.indexOf(b) < 0; }).sort(function (a, b) { return a.x - b.x; }); B = U.concat(L); } else B.sort(function (a, b) { return Math.abs(a.y - b.y) > 4 ? a.y - b.y : b.x - a.x; });
    var last = B.length - 1, face = function (a, b) { return Math.abs(a.y - b.y) < 4 ? (b.x > a.x ? 1 : 3) : 2; }, out = [], into = [], i;
    for (i = 0; i < last; i++) { out[i] = face(B[i], B[i + 1]); into[i + 1] = (out[i] + 2) % 4; } into[0] = piped ? 0 : (out[0] + 2) % 4; out[last] = (into[last] + 2) % 4;
    var T = 2 * (B.length * BOX + last * HOP), f = function (x) { return Math.min(1, Math.max(0, x / T)); };
    var run = function (e, K, o) { on.push(e.animate(K, Object.assign({ duration: T, iterations: Infinity }, o))); };
    /* fill a line from its start (or, on the way back, from its end), stay lit until `stay`, then fade */
    function fill(p, a, b, back, stay, fade) { var z = back ? -100 : 100, A = f(a), S = f(b), Y = f(stay), G = f(stay + fade), K = [{ strokeDashoffset: z, opacity: 0, offset: 0 }], k = function (v, q, at) { K.push({ strokeDashoffset: v, opacity: q, offset: at }); };
      if (A > 0) k(z, 0, A); k(z, 1, Math.min(S, A + .0004)); k(0, 1, S); if (Y < 1) { k(0, 1, Y); k(0, 0, G); if (G < 1) k(0, 0, 1); } else k(0, 1, 1); run(p, K); }
    function tip(d, a, b, back) { var p = add('h', d), L = Math.min(50, 2200 / Math.max(1, p.getTotalLength())), u = back ? L - 100 : L, v = back ? L : L - 100, A = f(a), S = f(b), K = [{ strokeDashoffset: u, opacity: 0, offset: 0 }], k = function (w, q, at) { K.push({ strokeDashoffset: w, opacity: q, offset: at }); };      // the bright tip: 22 pixels on every line
      p.style.strokeDasharray = L + ' 200'; if (A > 0) k(u, 0, A); k(u, 1, Math.min(S, A + .0004)); k(v, 1, S); if (S < .999) { k(v, 0, Math.min(1, S + .0004)); k(v, 0, 1); } run(p, K); }
    var W = []; for (i = 0; i < last; i++) { W[i] = 'M' + mid(B[i], out[i]) + 'L' + mid(B[i + 1], into[i + 1]); add('r', W[i]); } if (still) return;
    B.forEach(function (b, i) { var t = i * (BOX + HOP), u = T - t - BOX;      // u = when the light comes back through this box
      [true, false].forEach(function (cw) { var d = way(b, into[i], out[i], cw), c = 'f ' + (cw ? 'c' : 'o');
        fill(add(c, d), t, t + BOX, false, i === last ? u + BOX + 300 : t + BOX + 350, 750); if (i !== last) fill(add(c, d), u, u + BOX, true, u + BOX + 350, 750);
        if (!i) run(add(c, d), [{ opacity: 1, offset: 0 }, { opacity: 1, offset: f(BOX + 300) }, { opacity: 0, offset: f(BOX + 1050) }, { opacity: 0, offset: 1 }], { delay: T });      // the first box stays lit while the light turns around in it (from the second lap on)
        tip(d, t, t + BOX, false); tip(d, u, u + BOX, true); });
      if (i < last) { var a = t + BOX, z = u - HOP; fill(add('f w', W[i]), a, a + HOP, false, a + HOP + 250, 450); fill(add('f w', W[i]), z, z + HOP, true, z + HOP + 250, 450); tip(W[i], a, a + HOP, false); tip(W[i], z, z + HOP, true); } });
    on.forEach(function (a) { a.currentTime = performance.now() - t0; if (!seen) a.pause(); }); }
  row.addEventListener('pipe', build); build(); if (window.ResizeObserver) new ResizeObserver(build).observe(row); else addEventListener('resize', build);
  if (window.IntersectionObserver) new IntersectionObserver(function (e) { seen = e[0].isIntersecting; on.forEach(function (a) { if (seen) a.play(); else a.pause(); }); }).observe(row);
})();
