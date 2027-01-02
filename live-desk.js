/* Dec 29, 2026 (owner): the live flow at the top of the homepage. "Use the same animation as the Intel Hub page, but add a new section to it, the front part ... the times and frequency
   we collect the data from our news sources, and then that transfers into the feeds part". So: where we look and how often (how much in 24 hours) -> the logo, Collect Check Update -> the feeds.
   The Intel Hub page carries on from the feeds: Sort Filter Score is ITS middle, never used here (owner). The orange lines are the checks we run on every update. The numbers are real collections from desk_log.json (desk_log.py adds a row per update). It loops: 24 hours in 32 seconds, then rests on the totals.
   The lights on the lines run exactly like the Intel Hub's: one per line, 3.2 seconds to cross (owner, Dec 30: "slow down the animation to the same speed as the one in the Intel hub page").
   Dec 30 (owner): the little graph lines are gone ("you cant really tell what they are"): an icon and how much we checked instead.
   A pick stays 5 seconds, then the overall view comes back. Computers and tablets only. Loads before home.js. */
(function () {
  var A = window.AID, box = document.getElementById('ld'); if (!A) return;
  /* home.js reads many of the same files: share one download for 30 seconds (each reader gets its own copy) */
  var C = {}; A.get = function (f) { var n = Date.now(); if (!C[f] || n - C[f].t > 3e4) { C[f] = { t: n, p: fetch(f + '?v=' + n).then(function (r) { if (!r.ok) throw new Error(f + ' ' + r.status); return r.text(); }) }; C[f].p.catch(function () { delete C[f]; }); } return C[f].p.then(JSON.parse); };
  if (!box || innerWidth < 760) return;
  var E = A.esc, D = {}, R = [], feed = '', play = 0, still = window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches;
  var FILE = { desk: 'desk', war: 'warroom', gap: 'gaps', dz: 'expiry' }, $ = function (q) { return box.querySelector(q); };
  var say = function (m) { return m < 1 ? 'just now' : m <= 90 ? m + ' min ago' : Math.round(m / 60) + ' h ago'; }, ok = function (k) { return D[k] && A.mins(D[k].updated) <= 90 ? D[k] : null; };
  var n0 = function (v) { return Math.round(v).toLocaleString('en-US'); }, big = function (v) { return v >= 1e6 ? (v / 1e6).toFixed(2) + ' million' : n0(v); }, clock = function (t) { return A.time(t * 1000).replace(' ET', ''); };
  var sum = function (l, f) { return l.reduce(function (t, r) { return t + (f(r) || 0); }, 0); }, col = function (i) { return function (r) { return r[i]; }; };
  /* the six feeds, in the order and words of the Intel Hub's own list. In front of each: how many times it was checked in 24 hours, counting only updates that brought new data (owner: "the amount of time we check the data for these Feeds in"). n = what one collection brought in; add = counts add up over the day (0 = it is a reading, the newest one counts); w = its words */
  var F = [
    { k: 'al', n: col(16), add: 1, w: 'odds changes' }, { k: 'pk', n: function (r) { return r[17] == null ? null : r[17] + r[18]; }, add: 1, w: 'odds changes' }, { k: 'nw', n: col(4), add: 0, w: 'war stories' },
    { k: 'air', n: col(5), add: 0, w: 'in the air' }, { k: 'sat', n: col(6), add: 0, w: 'spotted' }, { k: 'mk', n: col(7), add: 0, w: 'prices' }];
  /* the left side: how much we checked in 24 hours, added up over the collections that brought new data (owner, Dec 30: times a day and "min ago" don't do anything, "they are all the same"). 27 = the heat map's areas, set from warroom.json */
  var AREAS = 27, one = function () { return 1; }, mk = '<span class="lg-l">market </span>checks';
  var GOT = [[col(1), mk], [function (r) { return r[2] + r[3]; }, mk], [function () { return AREAS; }, '<span class="lg-l">area </span>checks'], [col(5), 'planes<span class="lg-l"> logged</span>'], [one, '<span class="lg-l">satellite </span>readings'], [col(7), '<span class="lg-l">price </span>checks']];
  var C = [['odds', col(10)], ['gap', col(19)], ['gr', col(12)], ['ru', col(15)]];
  var top = function (d, f) { return d && d.hotspots.slice().sort(function (a, b) { return f(b) - f(a); })[0]; }, day = function (h) { return (h.news || {}).day || 0; }, fly = function (h) { return (h.flights || {}).n || 0; };
  var SAY = {
    al: function (z) { return ['Alpha Arcade', '<b>' + n0(z[1]) + '</b> markets checked each time. <b>' + n0(sum(R, col(16))) + '</b> odds changed in 24 hours, on the markets we compare']; },
    pk: function (z) { return ['Polymarket and Kalshi', '<b>' + n0(z[2] + z[3]) + '</b> markets checked each time. Odds changed in 24 hours: Polymarket <b>' + n0(sum(R, col(17))) + '</b>, Kalshi <b>' + n0(sum(R, col(18))) + '</b>']; },
    nw: function (z) { var h = top(ok('war'), day); return ['World news', '<b>' + n0(z[4]) + '</b> war stories in 24 hours count toward the heat map' + (h && day(h) ? '. Most: ' + E(h.name) + ', <b>' + n0(day(h)) + '</b>' : '')]; },
    air: function (z) { var h = top(ok('war'), fly); return ['Military flights', '<b>' + n0(z[5]) + '</b> aircraft in the air at the last look' + (h && fly(h) ? '. Most near an area we watch: ' + E(h.name) + ', <b>' + fly(h) + '</b>' : '')]; },
    sat: function (z) { return ['Fires & heat signatures', '<b>' + n0(z[6]) + '</b> fires, flares, strikes and other heat signatures NASA satellites saw in 24 hours, in the areas we watch']; },
    mk: function () { return ['Stocks, oil, gold, crypto', 'Read with every update. Oil and gold can lift the conflict scores']; } };
  /* since your last visit: kept in this browser only. A visit ends after 20 quiet minutes */
  var seenAt = 0; try { var now0 = Date.now(), lv = +localStorage.getItem('aid_seen') || 0; if (lv && now0 - lv > 12e5) sessionStorage.setItem('aid_prev', lv); seenAt = (+sessionStorage.getItem('aid_prev') || 0) / 1000;
    var stamp = function () { try { if (!document.hidden) localStorage.setItem('aid_seen', Date.now()); } catch (e) { } }; stamp(); setInterval(stamp, 60000); } catch (e) { }
  var seen = !('IntersectionObserver' in window), wires = $('.lf-w'), out = $('.ld-r'), say1 = $('.ld-r p'), door = document.querySelector('.t-h'), pipe = door.querySelector('.ld-p'), W4 = [], nx = $('.ld-n'), hub = $('.lf-h'), W1 = [], W2 = [], W3 = [];
  var span = function () { var z = R[R.length - 1][0]; return [z - 86400, z]; };
  /* ---- wires: measured from the page, so they meet the words at any width ---- */
  function wire() { var o = wires.getBoundingClientRect(), at = function (e) { var b = e.getBoundingClientRect(); return { l: b.left - o.left, r: b.right - o.left, t: b.top - o.top, b: b.bottom - o.top, x: (b.left + b.right) / 2 - o.left, y: (b.top + b.bottom) / 2 - o.top }; }, h = at($('.lf-h img')), rows = box.querySelectorAll('.lf-r'), cells = box.querySelectorAll('.lf-c > span'), low = at($('.lf-h span')).b + 5; W1 = []; W2 = []; W3 = []; W4 = [];
    rows.forEach(function (r) { var s = at(r.querySelector('.lf-l')), f = at(r.querySelector('button')), m = s.r + 4 + (h.l - s.r) / 2, k = h.r + (f.l - h.r) / 2; W1.push('M' + (s.r + 4) + ' ' + s.y + 'C' + m + ' ' + s.y + ' ' + m + ' ' + h.y + ' ' + (h.l - 2) + ' ' + h.y); W2.push('M' + (h.r + 2) + ' ' + h.y + 'C' + k + ' ' + h.y + ' ' + k + ' ' + f.y + ' ' + f.l + ' ' + f.y); });
    cells.forEach(function (c) { var q = at(c), y = low + 5; W3.push('M' + h.x + ' ' + low + 'V' + y + 'C' + h.x + ' ' + (y + (q.t - y) * .9) + ' ' + q.x + ' ' + (y + (q.t - y) * .42) + ' ' + q.x + ' ' + q.t); });
    /* Jan 1 (owner's drawing): one line fans out into the four boxes, and the pipe runs from the last one down into the Intel Hub tool box below (the button is gone) */
    fit();
    var late = [0, 1.37, 2.74, .91, 2.28, .45], line = function (d, n, o) { return '<path' + (o ? ' class="o"' : '') + ' d="' + d + '"/><path class="zp' + (o ? ' o' : '') + '" pathLength="100" style="animation-delay:-' + late[n] + 's" d="' + d + '"/>'; };      // the Hub's own stagger
    var html = W1.concat(W2).map(function (d, n) { return line(d, n % 6); }).join('') + W3.map(function (d, n) { return line(d, n, true); }).join('') + W4.map(function (d, n) { return line(d, n, true).replace('class="zp o"', 'class="zp o ln"').replace(/-[\d.]+s/, (n * .5 - 3.2) + 's'); }).join(''); if (wires.getAttribute('data-n') !== '' + html.length + html.slice(0, 80)) { wires.setAttribute('data-n', '' + html.length + html.slice(0, 80)); wires.innerHTML = html; } }      // same lines: leave the lights running
  /* ---- the pipe: light pouring down into the Intel Hub button, and code raining inside the button (owner, Dec 31: "like the movie Matrix"). For looks only: random, never real data ---- */
  var PW = 60, PN = 6, PR = 8, PE = 26, PH = 0, neck = door.querySelector('.ld-k'), x2 = null, MW = 0, MH = 0, x3 = null, DR = [], tick = 0, at0 = 0, rain = door.querySelector('.ld-m'), ABC = '0123456789ABCDEFGHJKLMNPRSTVXYZ#$%&@+=<>/', pick = function () { return ABC.charAt(Math.random() * ABC.length | 0); };
  function size(c, w, h) { var k = Math.min(2, window.devicePixelRatio || 1), x; c.width = w * k; c.height = h * k; c.style.height = h + 'px'; x = c.getContext('2d'); x.scale(k, k); return x; }
  function flow(hi, x) { if (hi < 12) { pipe.style.display = 'none'; return; } pipe.style.display = ''; if (pipe.style.left !== x + 'px') { pipe.style.left = x + 'px'; door.parentNode.dispatchEvent(new Event('pipe')); } if (hi !== PH) { PH = hi; x2 = size(pipe, PW, PH + PE); }
    var w = door.clientWidth, h = door.clientHeight; if (rain && (w !== MW || h !== MH)) { MW = w; MH = h; x3 = size(rain, w, h); DR = []; for (var c = 0; c < w / 9; c++) DR.push({ y: Math.random() * 14 - 7, v: 5 + Math.random() * 6, s: Array.apply(null, Array(Math.ceil(h / 10) + 1)).map(pick) }); }
    join(hi, x); ink(0); }
  /* Jan 1 (owner: "it just goes through the border ... so it looks like it flows into"): both borders open up. The panel's bottom border curves down into the pipe's sides, and the sides curve out into the Intel Hub box's top border. Same colors as the two borders at that spot */
  function tint(r, X, Y) { var t = ((X - r.left - r.width / 2) * .866 + (Y - r.top - r.height / 2) * .5) / (r.width * .866 + r.height * .5) + .5, S = [[0, 44, 199, 242], [.45, 63, 111, 216], [1, 255, 138, 51]], i = t < .45 ? 0 : 1, q = Math.max(0, Math.min(1, (t - S[i][0]) / (S[i + 1][0] - S[i][0]))); return 'rgb(' + [1, 2, 3].map(function (k) { return Math.round(S[i][k] + (S[i + 1][k] - S[i][k]) * q); }) + ')'; }
  function join(hi, x) { var d = door.getBoundingClientRect(), p = box.closest('.hero').getBoundingClientRect(), t = -1, h = p.bottom - d.top - 3, c = -hi - 2, X = d.left + 2 + x, r = Math.min(PR, (t - h) / 2), L = function (g) { var a = x + g * PN, o = x + g * (PN + r); return 'M' + o + ' ' + h + 'Q' + a + ' ' + h + ' ' + a + ' ' + (h + r) + 'V' + (t - r) + 'Q' + a + ' ' + t + ' ' + o + ' ' + t; }, l = x - PN - r, R_ = x + PN + r, a = x - PN, b = x + PN;
    var k = [hi, x, h].map(Math.round).join(); if (r < 2 || neck.getAttribute('data-k') === k) return; neck.setAttribute('data-k', k); var A = tint(p, X, p.bottom), B = tint(d, X, d.top);
    neck.innerHTML = '<defs><linearGradient id="nk" gradientUnits="userSpaceOnUse" x1="0" y1="' + c + '" x2="0" y2="' + t + '"><stop offset="0" stop-color="#4a3a33"/><stop offset=".25" stop-color="' + A + '"/><stop offset="' + ((h - c) / (t - c)).toFixed(3) + '" stop-color="' + A + '"/><stop offset="1" stop-color="' + B + '"/></linearGradient></defs>' +
      '<path class="k" d="M' + l + ' ' + (h - 1.2) + 'V' + h + 'Q' + a + ' ' + h + ' ' + a + ' ' + (h + r) + 'V' + (t - r) + 'Q' + a + ' ' + t + ' ' + l + ' ' + t + 'V' + (t + 1.2) + 'H' + R_ + 'V' + t + 'Q' + b + ' ' + t + ' ' + b + ' ' + (t - r) + 'V' + (h + r) + 'Q' + b + ' ' + h + ' ' + R_ + ' ' + h + 'V' + (h - 1.2) + 'Z"/>' +
      [-1, 1].map(function (g) { var w = x + g * PN; return '<path d="' + L(g) + '"/><path d="M' + (w + g * 5) + ' ' + c + 'Q' + w + ' ' + c + ' ' + w + ' ' + (c + 5) + 'V' + (h + r) + '"/>'; }).join(''); }
  function ink(dt) { at0 += dt; if (x2) { x2.clearRect(0, 0, PW, PH + PE); for (var y = 0; y < PH; y += 1) { var m = ((at0 * 52 - y) % 26 + 26) % 26, a = Math.max(0, 1 - m / 20), q = y / PH; if (a < .02) continue;
      x2.fillStyle = m < 2 ? 'rgba(255,255,255,' + a + ')' : 'rgba(' + Math.round(255 - 211 * q) + ',' + Math.round(138 + 61 * q) + ',' + Math.round(51 + 191 * q) + ',' + a.toFixed(3) + ')'; x2.fillRect(PW / 2 - PN + 2, y, PN * 2 - 4, 1.05); }
      var u = ((at0 * 52 - PH) % 26 + 26) % 26 / 26, g = x2.createRadialGradient(PW / 2, PH - 2, 0, PW / 2, PH - 2, 14 + 12 * u); g.addColorStop(0, 'rgba(155,232,251,' + (.75 * (1 - u) + .15).toFixed(3) + ')'); g.addColorStop(.4, 'rgba(44,199,242,' + (.4 * (1 - u) + .1).toFixed(3) + ')'); g.addColorStop(1, 'rgba(44,199,242,0)'); x2.fillStyle = g; x2.fillRect(0, PH - 1, PW, PE + 1); }      // each drop lands as a soft glow that spreads into the box
    if (x3) { x3.clearRect(0, 0, MW, MH); x3.font = '700 10px "JetBrains Mono",Menlo,monospace'; x3.textAlign = 'center'; DR.forEach(function (d, c) { d.y += d.v * dt; if (d.y > d.s.length + 7) { d.y = -Math.random() * 4; d.v = 5 + Math.random() * 6; } if (dt && Math.random() < .12) d.s[Math.random() * d.s.length | 0] = pick();
      d.s.forEach(function (t, r) { var a = d.y - r; if (a < 0 || a > 7) return; x3.fillStyle = a < 1 ? 'rgba(232,251,255,.85)' : 'rgba(44,199,242,' + (.6 * (1 - a / 7)).toFixed(2) + ')'; x3.fillText(t, c * 9 + 5, r * 10 + 9); }); }); } }
  if (!still) (function run(t) { if (seen && !document.hidden && t - tick > 32) { ink(Math.min(.1, (t - tick) / 1000)); tick = t; } requestAnimationFrame(run); })(0);
  function fit() { var c = $('.lf-c > span:last-child').getBoundingClientRect(), d = door.getBoundingClientRect(); flow(Math.round(d.top - c.bottom), Math.round((c.left + c.right) / 2 - d.left - door.clientLeft)); }
  /* ---- words ---- */
  function text() { if (!R.length) return; var z = R[R.length - 1], l = play ? R.filter(function (r) { return r[0] <= play; }) : R, up = [];
    ['gap', 'dz', 'war', 'desk'].forEach(function (k) { if (D[k] && D[k].updated) up.push(A.mins(D[k].updated)); }); var age = Math.round(Date.now() / 60000 - z[0] / 60);      // the log itself has gone quiet: say so, never look live
    nx.textContent = age > 90 ? 'Last update ' + say(age) : (up.length ? 'Updated ' + say(Math.min.apply(null, up)) + ', ' : '') + R.length + ' times in 24 hours';
    F.forEach(function (f, i) { var b = box.querySelector('[data-k="' + f.k + '"]'), q = l.filter(function (r) { return f.n(r) != null; }).pop(), v = f.add ? sum(l, f.n) : q ? f.n(q) : null; b.setAttribute('aria-pressed', f.k === feed); var g = GOT[i]; box.querySelector('.lf-r[data-i="' + i + '"] .lf-n').innerHTML = '<b>' + n0(sum(l.filter(function (r) { return r[8] >> i & 1; }), g[0])) + '</b> ' + g[1]; b.querySelector('small').innerHTML = v == null ? '' : '<b>' + n0(v) + '</b> ' + f.w; });
    C.forEach(function (c) { box.querySelector('[data-c="' + c[0] + '"]').textContent = n0(sum(l, c[1])); });
    var h, i = F.map(function (f) { return f.k; }).indexOf(feed);
    if (i >= 0) h = SAY[feed](z);
    else { var nw = seenAt ? R.filter(function (r) { return r[0] > seenAt; }) : [], mm = Math.round(Date.now() / 60000 - seenAt / 60);
      if (nw.length) h = ['<span class="or">Since your last visit, ' + (mm < 90 ? mm + ' min ago' : mm < 2880 ? Math.round(mm / 60) + ' h ago' : Math.round(mm / 1440) + ' days ago') + '</span>', '<b>' + n0(sum(nw, col(10))) + '</b> odds changed, <b>' + n0(sum(nw, col(13))) + '</b> grades new or changed, <b>' + n0(sum(nw, col(20))) + '</b> new headlines' + (z[14] ? '. Top gap <b>' + z[14].toFixed(1) + '¢</b>' : '')];
      else h = ['Where does it all go?', '<b>' + big(sum(R, function (r) { return r[1] + r[2] + r[3]; })) + '</b> market checks in 24 hours. Next stop: sorted, filtered and scored on the Intel Hub']; }
    var html = '<strong>' + h[0] + '</strong>' + h[1]; if (out.getAttribute('data-h') !== html) { out.setAttribute('data-h', html); say1.innerHTML = html; }
    fit();
 }
  function draw() { if (R.length) { text(); } }
  /* ---- touch it ---- */
  var over = false, wait = Date.now() + 1200, back = 0, reading = false, id = 0;
  function halt() { id++; play = 0; }
  box.addEventListener('click', function (e) { var b = e.target.closest('[data-k]'); if (!b || !R.length) return; var k = b.getAttribute('data-k'); halt(); feed = feed === k ? '' : k; back = feed ? Date.now() + 5000 : 0; draw(); if (window.gtag) gtag('event', 'live_desk', { pick: k }); });
  box.addEventListener('pointerenter', function (e) { if (e.pointerType !== 'touch') over = true; }); box.addEventListener('pointerleave', function () { over = false; });
  box.addEventListener('focusin', function () { if ($(':focus-visible')) over = true; }); box.addEventListener('focusout', function () { over = false; });
  out.addEventListener('pointerenter', function (e) { reading = e.pointerType !== 'touch'; }); out.addEventListener('pointerleave', function () { reading = false; });
  if (!seen) new IntersectionObserver(function (e) { seen = e[0].isIntersecting; if (!seen && play) { halt(); draw(); } }).observe(box);
  /* ---- the loop: 24 hours in 32 seconds, 7 seconds of rest ---- */
  function sweep() { var my = ++id, t0 = performance.now(), s = span(), n = 0; feed = ''; play = s[0]; text();
    (function step(t) { if (my !== id) return; var q = Math.max(0, (t - t0) / 32000); if (q >= 1 || document.hidden) { halt(); wait = Date.now() + 7000; draw(); return; } play = s[0] + 86400 * q; var ch = false;
      while (n < R.length && R[n][0] <= play) { n++; ch = true; } if (ch) text(); requestAnimationFrame(step); })(t0); }
  setInterval(function () { var n = Date.now(); if (back) { if (n >= back && !reading) { back = 0; feed = ''; over = false; wait = n + 2500; draw(); } return; }
    if (still || !seen || document.hidden || R.length < 2 || play) return;
    if (!over && n >= wait) sweep(); }, 200);
  /* ---- data ---- */
  function load() { A.get('/desk_log.json').then(function (d) { var l = d.rows || [], end = l.length ? l[l.length - 1][0] : 0; R = l.filter(function (r) { return r[0] > end - 86400; }); wire(); if (!play) draw(); }).catch(function (e) { if (window.console) console.warn('desk log', e); });
    Object.keys(FILE).forEach(function (k) { A.get('/' + FILE[k] + '.json').then(function (d) { D[k] = d; if (k === 'war' && d.hotspots) AREAS = d.hotspots.length; if (!play) text(); }).catch(function (e) { if (window.console) console.warn('live desk', k, e); }); }); }
  load(); setInterval(load, 2 * 60000); setInterval(function () { if (!document.hidden && !play) draw(); }, 30000);
  if (window.ResizeObserver) new ResizeObserver(function () { wire(); }).observe(out);      // the words under the boxes grew or shrank: measure the pipe again
  var rs; addEventListener('resize', function () { clearTimeout(rs); rs = setTimeout(wire, 200); }); if (document.fonts && document.fonts.ready) document.fonts.ready.then(wire);
})();
