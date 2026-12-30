/* Dec 29, 2026 (James): the live flow at the top of the homepage. "Use the same animation as the Intel Hub page, but add a new section to it, the front part ... the times and frequency
   we collect the data from our news sources, and then that transfers into the feeds part". So: where we look and how often (24 hours, one mark per collection) -> the logo, Collect Check Update -> the feeds.
   The Intel Hub page carries on from the feeds: Sort Filter Score is ITS middle, never used here (James). The orange lines are the checks we run on every update. Every pulse is a real collection from desk_log.json (desk_log.py adds a row per update). It loops: 24 hours in 16 seconds, then rests on the totals.
   A pick stays 5 seconds, then the overall view comes back. Computers and tablets only. Loads before home.js. */
(function () {
  var A = window.AID, box = document.getElementById('ld'); if (!A) return;
  /* home.js reads many of the same files: share one download for 30 seconds (each reader gets its own copy) */
  var C = {}; A.get = function (f) { var n = Date.now(); if (!C[f] || n - C[f].t > 3e4) { C[f] = { t: n, p: fetch(f + '?v=' + n).then(function (r) { if (!r.ok) throw new Error(f + ' ' + r.status); return r.text(); }) }; C[f].p.catch(function () { delete C[f]; }); } return C[f].p.then(JSON.parse); };
  if (!box || innerWidth < 760) return;
  var E = A.esc, D = {}, R = [], NOTE = {}, feed = '', run = -1, play = 0, still = window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches;
  var FILE = { desk: 'desk', war: 'warroom', gap: 'gaps', dz: 'expiry' }, NS = 'http://www.w3.org/2000/svg', $ = function (q) { return box.querySelector(q); };
  var say = function (m) { return m < 1 ? 'just now' : m <= 90 ? m + ' min ago' : Math.round(m / 60) + ' h ago'; }, ok = function (k) { return D[k] && A.mins(D[k].updated) <= 90 ? D[k] : null; };
  var n0 = function (v) { return Math.round(v).toLocaleString('en-US'); }, big = function (v) { return v >= 1e6 ? (v / 1e6).toFixed(2) + ' million' : n0(v); }, clock = function (t) { return A.time(t * 1000).replace(' ET', ''); };
  var sum = function (l, f) { return l.reduce(function (t, r) { return t + (f(r) || 0); }, 0); }, col = function (i) { return function (r) { return r[i]; }; };
  /* the six feeds, in the order and words of the Intel Hub's own list. In front of each: how many times it was checked in 24 hours, counting only updates that brought new data (James: "the amount of time we check the data for these Feeds in"). n = what one collection brought in; add = counts add up over the day (0 = it is a reading, the newest one counts); w = its words */
  var F = [
    { k: 'al', n: col(16), add: 1, w: 'odds changes' }, { k: 'pk', n: function (r) { return r[17] == null ? null : r[17] + r[18]; }, add: 1, w: 'odds changes' }, { k: 'nw', n: col(4), add: 0, w: 'war stories' },
    { k: 'air', n: col(5), add: 0, w: 'in the air' }, { k: 'sat', n: col(6), add: 0, w: 'heat spots' }, { k: 'mk', n: col(7), add: 0, w: 'prices' }];
  var C = [['odds', col(10)], ['gap', col(19)], ['gr', col(12)], ['ru', col(15)]];
  var top = function (d, f) { return d && d.hotspots.slice().sort(function (a, b) { return f(b) - f(a); })[0]; }, day = function (h) { return (h.news || {}).day || 0; }, fly = function (h) { return (h.flights || {}).n || 0; };
  var SAY = {
    al: function (z) { return ['Alpha Arcade', '<b>' + n0(z[1]) + '</b> markets checked each time. <b>' + n0(sum(R, col(16))) + '</b> odds changed in 24 hours, on the markets we compare']; },
    pk: function (z) { return ['Polymarket and Kalshi', '<b>' + n0(z[2] + z[3]) + '</b> markets checked each time. Odds changed in 24 hours: Polymarket <b>' + n0(sum(R, col(17))) + '</b>, Kalshi <b>' + n0(sum(R, col(18))) + '</b>']; },
    nw: function (z) { var h = top(ok('war'), day); return ['World news', '<b>' + n0(z[4]) + '</b> war stories in 24 hours count toward the heat map' + (h && day(h) ? '. Most: ' + E(h.name) + ', <b>' + n0(day(h)) + '</b>' : '')]; },
    air: function (z) { var h = top(ok('war'), fly); return ['Military flights', '<b>' + n0(z[5]) + '</b> aircraft in the air at the last look' + (h && fly(h) ? '. Most near an area we watch: ' + E(h.name) + ', <b>' + fly(h) + '</b>' : '')]; },
    sat: function (z) { return ['Satellite heat spots', '<b>' + n0(z[6]) + '</b> fires, flares or strikes seen from space in 24 hours, in the areas we watch']; },
    mk: function () { return ['Stocks, oil, gold, crypto', 'Read with every update. Oil and gold can lift the conflict scores']; } };
  /* since your last visit: kept in this browser only. A visit ends after 20 quiet minutes */
  var seenAt = 0; try { var now0 = Date.now(), lv = +localStorage.getItem('aid_seen') || 0; if (lv && now0 - lv > 12e5) sessionStorage.setItem('aid_prev', lv); seenAt = (+sessionStorage.getItem('aid_prev') || 0) / 1000;
    var stamp = function () { try { if (!document.hidden) localStorage.setItem('aid_seen', Date.now()); } catch (e) { } }; stamp(); setInterval(stamp, 60000); } catch (e) { }
  var strip = $('.lf-t'), wires = $('.lf-w'), out = $('.ld-r'), nx = $('.ld-n'), hub = $('.lf-h'), W1 = [], W2 = [], W3 = [];
  var span = function () { var z = R[R.length - 1][0]; return [z - 86400, z]; }, X = function (t) { var s = span(); return Math.max(.4, Math.min(99.6, (t - s[0]) / 864)); };
  /* ---- wires: measured from the page, so they meet the words at any width ---- */
  function wire() { var o = wires.getBoundingClientRect(), at = function (e) { var b = e.getBoundingClientRect(); return { l: b.left - o.left, r: b.right - o.left, t: b.top - o.top, b: b.bottom - o.top, x: (b.left + b.right) / 2 - o.left, y: (b.top + b.bottom) / 2 - o.top }; }, h = at($('.lf-h img')), rows = box.querySelectorAll('.lf-r'), cells = box.querySelectorAll('.lf-c a'), low = at($('.lf-h span')).b + 5; W1 = []; W2 = []; W3 = [];
    rows.forEach(function (r) { var s = at(r.querySelector('.lf-l')), f = at(r.querySelector('button')), m = s.r + 4 + (h.l - s.r) / 2, k = h.r + (f.l - h.r) / 2; W1.push('M' + (s.r + 4) + ' ' + s.y + 'C' + m + ' ' + s.y + ' ' + m + ' ' + h.y + ' ' + (h.l - 2) + ' ' + h.y); W2.push('M' + (h.r + 2) + ' ' + h.y + 'C' + k + ' ' + h.y + ' ' + k + ' ' + f.y + ' ' + f.l + ' ' + f.y); });
    cells.forEach(function (c) { var q = at(c), y = q.t - 12, g = q.x < h.x ? -1 : 1, e = Math.min(8, Math.abs(h.x - q.x) / 2); W3.push('M' + h.x + ' ' + low + 'V' + (y - e) + 'Q' + h.x + ' ' + y + ' ' + (h.x + g * e) + ' ' + y + 'H' + (q.x - g * e) + 'Q' + q.x + ' ' + y + ' ' + q.x + ' ' + (y + e) + 'V' + q.t); });
    wires.innerHTML = W1.concat(W2).map(function (d) { return '<path d="' + d + '"/>'; }).join('') + W3.map(function (d) { return '<path class="o" d="' + d + '"/>'; }).join('') + '<g></g>'; }
  function pulse(d, ms, wait, orange) { if (still || document.hidden || !d) return; var p = document.createElementNS(NS, 'path'); p.setAttribute('d', d); p.setAttribute('pathLength', 100); p.setAttribute('class', orange ? 'zp o' : 'zp'); wires.lastChild.appendChild(p); if (!p.animate) { p.remove(); return; }
    var a = p.animate([{ strokeDashoffset: 26, opacity: 1 }, { strokeDashoffset: -100, opacity: 1 }], { duration: ms, delay: wait, fill: 'both' }); a.onfinish = a.oncancel = function () { p.remove(); }; }
  function send(r, i) { if (!(r[8] >> i & 1)) return; pulse(W1[i], 560, 0); pulse(W2[i], 560, 500); }
  /* ---- the marks: one per collection, taller = more came in ---- */
  function marks() { F.forEach(function (f, i) { var l = R.filter(function (r) { return r[8] >> i & 1; }), mx = Math.max.apply(null, l.map(function (r) { return f.n(r) || 0; }).concat(1)), o = '', w = ''; l.forEach(function (r) { var x = X(r[0]).toFixed(2), h = 5 + 19 * (f.n(r) || 0) / mx, d = 'M' + x + ' 25V' + (25 - h).toFixed(1); if (seenAt ? r[0] > seenAt : r === R[R.length - 1]) w += d; else o += d; });
      box.querySelector('.lf-r[data-i="' + i + '"] .lf-s').innerHTML = '<svg viewBox="0 0 100 26" preserveAspectRatio="none" aria-hidden="true"><path d="' + o + '"/><path class="n" d="' + w + '"/></svg>'; }); }
  function head() { var t = play || (run >= 0 ? R[run][0] : R[R.length - 1][0]); strip.style.setProperty('--x', X(t) + '%'); strip.classList.toggle('mv', !!play || run >= 0); }
  /* ---- words ---- */
  function text() { if (!R.length) return; var z = R[R.length - 1], cur = run >= 0 ? R[run] : null, l = play ? R.filter(function (r) { return r[0] <= play; }) : R, up = [];
    ['gap', 'dz', 'war', 'desk'].forEach(function (k) { if (D[k] && D[k].updated) up.push(A.mins(D[k].updated)); }); var age = Math.round(Date.now() / 60000 - z[0] / 60);      // the log itself has gone quiet: say so, never look live
    nx.textContent = age > 90 ? 'Last update ' + say(age) : (up.length ? 'Updated ' + say(Math.min.apply(null, up)) + ', ' : '') + R.length + ' times in 24 hours';
    F.forEach(function (f, i) { var b = box.querySelector('[data-k="' + f.k + '"]'), q = l.filter(function (r) { return f.n(r) != null; }).pop(), v = cur ? f.n(cur) : f.add ? sum(l, f.n) : q ? f.n(q) : null; b.setAttribute('aria-pressed', f.k === feed); box.querySelector('.lf-r[data-i="' + i + '"] .lf-n').innerHTML = cur ? (cur[8] >> i & 1 ? '✓' : '–') : l.filter(function (r) { return r[8] >> i & 1; }).length + '<i> times</i>'; b.querySelector('small').innerHTML = v == null ? '' : '<b>' + n0(v) + '</b> ' + f.w; });
    C.forEach(function (c) { box.querySelector('[data-c="' + c[0] + '"]').textContent = n0(cur ? c[1](cur) || 0 : sum(l, c[1])); });
    var h, i = F.map(function (f) { return f.k; }).indexOf(feed);
    if (cur) h = ['The ' + clock(cur[0]) + ' ET update', '<b>' + n0(cur[1] + cur[2] + cur[3]) + '</b> markets checked' + (cur[13] != null ? ', <b>' + cur[13] + '</b> grades new or changed' : '') + (cur[20] != null ? ', <b>' + cur[20] + '</b> new headline' + (cur[20] === 1 ? '' : 's') : '')];
    else if (i >= 0) h = SAY[feed](z);
    else { var nw = seenAt ? R.filter(function (r) { return r[0] > seenAt; }) : [], mm = Math.round(Date.now() / 60000 - seenAt / 60);
      if (nw.length) h = ['<span class="or">Since your last visit, ' + (mm < 90 ? mm + ' min ago' : mm < 2880 ? Math.round(mm / 60) + ' h ago' : Math.round(mm / 1440) + ' days ago') + '</span>', '<b>' + n0(sum(nw, col(10))) + '</b> odds changed, <b>' + n0(sum(nw, col(13))) + '</b> grades new or changed, <b>' + n0(sum(nw, col(20))) + '</b> new headlines' + (z[14] ? '. Top gap <b>' + z[14].toFixed(1) + '¢</b>' : '')];
      else h = ['Where does it all go?', '<b>' + big(sum(R, function (r) { return r[1] + r[2] + r[3]; })) + '</b> market checks in 24 hours. Next stop: sorted, filtered and scored on the Intel Hub']; }
    var html = '<p><strong>' + h[0] + '</strong>' + h[1] + '</p><a href="/intel-hub.html">Intel Hub →</a>'; if (out.getAttribute('data-h') !== html) { out.setAttribute('data-h', html); out.innerHTML = html; }
    var y = cur || z; strip.setAttribute('aria-valuemax', R.length); strip.setAttribute('aria-valuenow', (run < 0 ? R.length - 1 : run) + 1); strip.setAttribute('aria-valuetext', 'Update at ' + clock(y[0]) + ': ' + n0(y[1] + y[2] + y[3]) + ' markets checked'); }
  function draw() { if (R.length) { head(); text(); } }
  /* ---- touch it ---- */
  var over = false, seen = !('IntersectionObserver' in window), wait = Date.now() + 1200, back = 0, drag = false, reading = false, id = 0;
  function hit(e) { var b = $('.lf-s').getBoundingClientRect(), x = (e.clientX - b.left) / b.width, s = span(), t = s[0] + x * 86400, best = -1, m = 1e9; if (x < -.03 || x > 1.03) return -1; R.forEach(function (r, j) { var g = Math.abs(r[0] - t); if (g < m) { m = g; best = j; } }); return best; }
  function halt() { id++; play = 0; }
  function pick(j) { if (j === run) return; run = j; if (j >= 0) F.forEach(function (f, i) { send(R[j], i); }); draw(); }
  strip.addEventListener('pointerdown', function (e) { if (e.target.closest('button,a') || !R.length) return; var j = hit(e); if (j < 0) return; halt(); feed = ''; drag = true; try { strip.setPointerCapture(e.pointerId); } catch (x) { } pick(j); });
  strip.addEventListener('pointermove', function (e) { if (!R.length || !drag && (back || e.pointerType === 'touch' || e.target.closest('button,a'))) return; var j = hit(e); if (j < 0) { if (!drag && run >= 0) pick(-1); return; } halt(); feed = ''; pick(j); });
  ['pointerup', 'pointercancel'].forEach(function (n) { strip.addEventListener(n, function () { if (drag) { drag = false; back = Date.now() + 5000; } }); });
  strip.addEventListener('pointerleave', function () { if (!drag && !back && run >= 0) pick(-1); });
  strip.addEventListener('keydown', function (e) { if (e.target !== strip) return; var d = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1 }[e.key]; if (e.key === 'Escape') { back = 0; pick(-1); return; } if (!d || !R.length) return; e.preventDefault(); halt(); feed = ''; pick(Math.max(0, Math.min(R.length - 1, (run < 0 ? R.length : run) + d))); back = Date.now() + 5000; });
  box.addEventListener('click', function (e) { var b = e.target.closest('[data-k]'); if (!b || !R.length) return; var k = b.getAttribute('data-k'); halt(); run = -1; feed = feed === k ? '' : k; back = feed ? Date.now() + 5000 : 0; draw(); if (window.gtag) gtag('event', 'live_desk', { pick: k }); });
  box.addEventListener('pointerenter', function (e) { if (e.pointerType !== 'touch') over = true; }); box.addEventListener('pointerleave', function () { over = false; });
  box.addEventListener('focusin', function () { if ($(':focus-visible')) over = true; }); box.addEventListener('focusout', function () { over = false; });
  out.addEventListener('pointerenter', function (e) { reading = e.pointerType !== 'touch'; }); out.addEventListener('pointerleave', function () { reading = false; });
  if (!seen) new IntersectionObserver(function (e) { seen = e[0].isIntersecting; if (!seen && play) { halt(); draw(); } }).observe(box);
  /* ---- the loop: 24 hours in 16 seconds, 7 seconds of rest. While it rests, feeds take turns sending the newest reading ---- */
  function sweep() { var my = ++id, t0 = performance.now(), s = span(), n = 0; feed = ''; run = -1; play = s[0]; text();
    (function step(t) { if (my !== id) return; var q = Math.max(0, (t - t0) / 16000); if (q >= 1 || document.hidden) { halt(); wait = Date.now() + 7000; draw(); return; } play = s[0] + 86400 * q; var ch = false;
      while (n < R.length && R[n][0] <= play) { F.forEach(function (f, i) { send(R[n], i); }); pulse(W3[n % 4], 700, 540, true); n++; ch = true; } head(); if (ch) text(); requestAnimationFrame(step); })(t0); }
  var tick = 0; setInterval(function () { var n = Date.now(); if (back) { if (n >= back && !drag && !reading) { back = 0; feed = ''; run = -1; over = false; wait = n + 2500; draw(); } return; }
    if (still || !seen || document.hidden || R.length < 2 || play) return; if (++tick % 3 === 0 && run < 0) { var i = tick / 3 % 6; send(R[R.length - 1], i); if (i % 2) pulse(W3[(i - 1) / 2 + (tick / 18 | 0) % 2], 700, 540, true); }
    if (!over && n >= wait) sweep(); }, 200);
  /* ---- data ---- */
  function load() { A.get('/desk_log.json').then(function (d) { var l = d.rows || [], end = l.length ? l[l.length - 1][0] : 0, was = run >= 0 && R[run][0]; NOTE = d; R = l.filter(function (r) { return r[0] > end - 86400; }); run = was ? R.map(function (r) { return r[0]; }).indexOf(was) : -1; marks(); wire(); if (!play) draw(); }).catch(function (e) { if (window.console) console.warn('desk log', e); });
    Object.keys(FILE).forEach(function (k) { A.get('/' + FILE[k] + '.json').then(function (d) { D[k] = d; if (!play) text(); }).catch(function (e) { if (window.console) console.warn('live desk', k, e); }); }); }
  load(); setInterval(load, 2 * 60000); setInterval(function () { if (!document.hidden && !play) draw(); }, 30000);
  var rs; addEventListener('resize', function () { clearTimeout(rs); rs = setTimeout(wire, 200); }); if (document.fonts && document.fonts.ready) document.fonts.ready.then(wire);
})();
