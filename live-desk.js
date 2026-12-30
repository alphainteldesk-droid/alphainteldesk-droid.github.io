/* Dec 29, 2026 (James): the activity dial at the top of the homepage: "something with the amount and frequency of updates", and a different design from the Intel Hub's.
   A 24-hour clock (Eastern time). Every mark is one real update of the site, from desk_log.json (desk_log.py adds a line at the end of each run).
   Six rings = six feeds. Pick a feed: its ring becomes bars (longer = more came in) and the box shows its newest reading. Point at any mark, or use the arrow keys: that update's own numbers.
   It loops by itself. Computers and tablets only. Loads before home.js. */
(function () {
  var A = window.AID, box = document.getElementById('ld'); if (!A) return;
  /* home.js reads many of the same files: share one download for 30 seconds (each reader gets its own copy) */
  var C = {}; A.get = function (f) { var n = Date.now(); if (!C[f] || n - C[f].t > 3e4) { C[f] = { t: n, p: fetch(f + '?v=' + n).then(function (r) { if (!r.ok) throw new Error(f + ' ' + r.status); return r.text(); }) }; C[f].p.catch(function () { delete C[f]; }); } return C[f].p.then(JSON.parse); };
  if (!box || innerWidth < 760) return;
  var E = A.esc, D = {}, R = [], feed = '', run = -1, lock = false, play = 0, still = window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches;
  var FILE = { mt: 'most_traded', desk: 'desk', war: 'warroom', gap: 'gaps', pulse: 'alpha_pulse' };
  /* "min ago" (James, Dec 29: like THE DESK IS OPEN sign). The same file and clock as the sign, so the two always agree */
  var FROM = { al: 'pulse', pk: 'gap', nw: 'desk', air: 'war', sat: 'war', mk: 'desk' };
  var mins = function (k) { var d = D[FROM[k]]; return d && d.updated ? A.mins(d.updated) : null; }, say = function (m) { return m < 1 ? 'just now' : m <= 90 ? m + ' min ago' : Math.round(m / 60) + ' h ago'; };
  var ok = function (k) { return D[k] && A.mins(D[k].updated) <= 90 ? D[k] : null; };
  var ago = function (t) { var m = A.mins(t); return m < 1 ? 'just now' : m < 60 ? m + ' min ago' : Math.round(m / 60) + ' h ago'; };
  var pct = function (v) { return '<span class="' + (v < 0 ? 'dn' : 'up') + '">' + (v < 0 ? '−' : '+') + Math.abs(v).toFixed(1) + '%</span>'; };
  var ask = function (t, o) { t = String(t || ''); o = o && String(o).replace(/^(Above|Below|At least|Between|Over|Under)\b/, function (m) { return m.toLowerCase(); }); return /_{2,}/.test(t) && o ? t.replace(/_{2,}/, o) : t.replace(/\s*(by|before|on|in)?\s*\.\.\.\??$/i, function (m, w) { return w ? ' ' + w : ''; }) + (o && !/^yes$/i.test(o) ? (/\.\.\.\??$/.test(t) ? ' ' : /\?$/.test(t) ? ' ' : ', ') + o : ''); };
  var utm = function (u) { return /alphaarcade\.com/.test(u) ? u + (u.indexOf('?') < 0 ? '?' : '&') + 'utm_source=alphainteldesk&utm_medium=homepage' : u; };
  var sats = function () { var w = ok('war'); return w ? w.hotspots.map(function (h) { var y = (h.why || []).filter(function (x) { return x.k === 'fires'; })[0], m = y && /^(\d+) .*normally ~(\d+)/.exec(y.t); return m && { h: h, n: +m[1], u: +m[2], on: (h.parts || {}).fires || 0 }; }).filter(Boolean) : []; };
  /* each feed: its count in a row of the log, the unit, and the tools that use it */
  var GAP = '<a href="/gap-scanner.html">Price gaps</a>', LAG = '<a href="/intel-hub.html#k-alp">Lag Radar</a>', DZ = '<a href="/expiry-returns.html">Danger Zone</a>', HEAT = '<a href="/intel-hub.html#heat-map">Conflict heat</a>';
  var F = [['al', function (r) { return r[1]; }, 'Alpha Arcade markets', [GAP, LAG, DZ], 'markets'], ['pk', function (r) { return r[2] + r[3]; }, 'Polymarket and Kalshi listings', [GAP, LAG, HEAT], 'listings'], ['nw', function (r) { return r[4]; }, 'conflict stories in 24 h', [HEAT], 'stories'],
    ['air', function (r) { return r[5]; }, 'military aircraft', [HEAT], 'aircraft'], ['sat', function (r) { return r[6]; }, 'heat spots in 24 h', [HEAT], 'heat spots'], ['mk', function (r) { return r[7]; }, 'market prices', [HEAT], 'prices']];
  var K = F.map(function (f) { return f[0]; }), n0 = function (v) { return Math.round(v).toLocaleString('en-US'); }, checks = function (r) { return r[1] + r[2] + r[3]; };
  var OFF = ['This feed is updating', 'The last reading is more than 90 minutes old, so we don’t show it.', '', '', ''];
  var SAY = {
    al: function () { var d = ok('mt'), m = d && (d.alpha || [])[0]; return m && ['Busiest on Alpha Arcade today', E(ask(m.title, /_{2,}/.test(m.title) ? m.lead : '')) + ' <b>' + A.c(m.price) + '</b>', A.usd(m.vol24) + ' traded in 24 hours', utm(m.url), 'Open on Alpha Arcade']; },
    pk: function () { var d = ok('mt'); if (!d) return; var s = (((d.polymarket || [])[0] || {}).vol24 || 0) >= (((d.kalshi || [])[0] || {}).vol24 || 0) ? 'polymarket' : 'kalshi', m = (d[s] || [])[0]; return m && ['Busiest on the big two today', E(m.title) + (m.lead ? ' <b>' + E(m.lead) + ', ' + A.c(m.price) + '</b>' : ''), A.usd(m.vol24) + ' traded in 24 hours', m.url, 'Open on ' + A.NM[s]]; },
    nw: function () { var d = ok('desk'), n = d && (d.news || [])[0]; return n && ['Newest headline', E(n.title), E(n.src) + ', ' + ago(n.time), n.url, 'Read the story']; },
    air: function () { var d = ok('war'); if (!d || d.aircraft == null) return; var h = d.hotspots.slice().sort(function (a, b) { return ((b.flights || {}).n || 0) - ((a.flights || {}).n || 0); })[0], n = h && (h.flights || {}).n; return ['Military aircraft right now', '<b>' + d.aircraft + '</b> tracked worldwide', n ? 'Most near a watched area: ' + E(h.name) + ', ' + n : 'None near the areas we watch', '/intel-hub.html#heat-map', 'See the areas']; },
    sat: function () { var s = sats(), x = s.filter(function (y) { return y.on > 0 && y.n > y.u; }).sort(function (a, b) { return b.on - a.on; })[0]; if (!s.length) return; return x ? ['Furthest above normal from space', E(x.h.name) + ': <b>' + x.n.toLocaleString('en-US') + '</b> heat spots in 24 hours', 'Normally about ' + x.u.toLocaleString('en-US') + '. Many are ordinary fires', '/intel-hub.html#heat-map', 'See the areas'] : ['Heat spots seen from space', 'No area we watch is counting above normal', 'Last 24 hours, NASA satellites', '/intel-hub.html#heat-map', 'See the areas']; },
    mk: function () { var d = ok('desk'); if (!d) return; var q = d.quotes || {}, c = d.crypto || {}, r = []; if (q.sp500) r.push('S&amp;P 500 ' + pct(q.sp500.change)); if (q.brent) r.push('Brent oil <b>$' + q.brent.price.toFixed(2) + '</b>'); if (q.gold) r.push('Gold ' + pct(q.gold.change)); if (c.btc) r.push('Bitcoin ' + pct(c.btc.change)); return r.length && ['Markets, change on the day', r.join(' <i>·</i> '), 'Oil and the VIX fear gauge can lift the conflict scores', '/intel-hub.html', 'Open the Intel Hub']; } };
  var svg = box.querySelector('.ld-d'), out = box.querySelector('.ld-r'), nx = box.querySelector('.ld-n'), G = {};
  ['rings', 'bars', 'hand', 'c1', 'c2', 'c3'].forEach(function (k) { G[k] = svg.querySelector('.' + k); });
  var day = function (t) { var p = new Date(t * 1000).toLocaleTimeString('en-GB', { timeZone: 'America/New_York', hour12: false }).split(':'); return (p[0] % 24) * 3600 + p[1] * 60 + +p[2]; };
  var ang = function (t) { return day(t) / 86400 * 2 * Math.PI; }, P = function (a, r) { return (r * Math.sin(a)).toFixed(2) + ' ' + (-r * Math.cos(a)).toFixed(2); };
  var clock = function (t) { return A.time(t * 1000).replace(' ET', ''); };
  var fresh = function (i) { return R.filter(function (r) { return r[8] >> i & 1; }); };
  /* ---- the dial ---- */
  function dial() { var L = R.length - 1, end = play ? play : Infinity;
    G.rings.innerHTML = F.map(function (f, i) { var r = 97 - i * 7.2, old = '', now = ''; R.forEach(function (x, j) { if (!(x[8] >> i & 1) || x[0] > end) return; var a = ang(x[0]), d = 'M' + P(a - .021, r) + 'A' + r + ' ' + r + ' 0 0 1 ' + P(a + .021, r); if (j === L || j === run) now += d; else old += d; });
      return '<circle r="' + r + '"/><path d="' + old + '"/><path class="n" d="' + now + '"/>'; }).join('');
    var i = K.indexOf(feed); svg.classList.toggle('one', i >= 0);
    if (i >= 0) { var l = fresh(i), mx = Math.max.apply(null, l.map(F[i][1]).concat(1)), o = '', w = ''; l.forEach(function (x) { if (x[0] > end) return; var a = ang(x[0]), d = 'M' + P(a, 58) + 'L' + P(a, 58 + 42 * F[i][1](x) / mx); if (x === R[L] || x === R[run]) w += d; else o += d; }); G.bars.innerHTML = '<circle r="58"/><path d="' + o + '"/><path class="n" d="' + w + '"/>'; }
    hand(); }
  function hand() { var a = ang(play || (run >= 0 ? R[run][0] : Date.now() / 1000)); G.hand.setAttribute('d', 'M' + P(a, 50) + 'L' + P(a, 104)); }
  function mid(a, b, c) { G.c1.textContent = a; G.c2.textContent = b; G.c3.textContent = c; }
  /* ---- words ---- */
  function text() {
    if (!R.length) { mid('–', '', ''); return; }
    var l = R.filter(function (r) { return !play || r[0] <= play; }), tot = l.reduce(function (s, r) { return s + checks(r); }, 0), i = K.indexOf(feed), h;
    K.forEach(function (k, j) { var b = box.querySelector('[data-k="' + k + '"]'), f = fresh(j), last = f.filter(function (r) { return r[0] <= (play || (run >= 0 ? R[run][0] : Infinity)); }).pop(); b.setAttribute('aria-pressed', k === feed); b.querySelector('strong').textContent = last ? n0(F[j][1](last)) : '–'; var mi = mins(k); b.querySelector('small').textContent = mi == null ? '' : say(mi); });
    var up = K.map(function (k) { return mins(k); }).filter(function (m) { return m != null; }); nx.textContent = up.length ? 'Updated ' + say(Math.min.apply(null, up)) : '';
    if (run >= 0 && !play) { var x = R[run], ex = i >= 0; mid(ex ? n0(F[i][1](x)) : n0(checks(x)), ex ? F[i][4] : 'market checks', clock(x[0]));
      h = ['Update at ' + clock(x[0]) + ' ET' + (run === R.length - 1 ? ', the newest' : ''), '<b>' + n0(x[2] + x[3]) + '</b> Polymarket and Kalshi, <b>' + n0(x[1]) + '</b> Alpha Arcade', n0(x[4]) + ' stories <i>·</i> ' + n0(x[5]) + ' aircraft <i>·</i> ' + n0(x[6]) + ' heat spots', '', '']; }
    else if (i >= 0) { var ff = fresh(i), z = ff[ff.length - 1], s = SAY[feed]() || OFF; mid(z ? n0(F[i][1](z)) : '–', F[i][4], 'right now'); h = s.slice(); h[5] = 'Used in ' + F[i][3].slice(0, 3).join(', '); }
    else { mid(String(l.length), 'updates', 'in 24 hours');
      h = ['<span class="ld-big">' + (tot >= 1e6 ? (tot / 1e6).toFixed(2) + ' million' : n0(tot)) + '</span> market checks in 24 hours', (up.length === 6 ? 'All six feeds updated in the last ' + Math.max(1, Math.max.apply(null, up)) + (Math.max.apply(null, up) > 1 ? ' minutes' : ' minute') : ''), 'Point at any mark on the dial to see that update', '', '']; }
    var ext = /^http/.test(h[3]), html = '<h2>' + h[0] + '</h2><p>' + h[1] + '</p><div><span>' + h[2] + '</span>' + (h[3] ? '<a href="' + (ext ? A.url(h[3]) : E(h[3])) + '"' + (ext ? ' target="_blank" rel="noopener"' : '') + '>' + h[4] + ' →</a>' : '') + '</div>' + (h[5] ? '<div class="u"><span>' + h[5] + '</span></div>' : '');
    if (out.getAttribute('data-h') !== html) { out.setAttribute('data-h', html); out.innerHTML = html; }
    svg.setAttribute('aria-valuemax', R.length); svg.setAttribute('aria-valuenow', run < 0 ? R.length : run + 1); svg.setAttribute('aria-valuetext', run < 0 ? R.length + ' updates in the last 24 hours' : 'Update at ' + clock(R[run][0]) + ', ' + n0(checks(R[run])) + ' market checks'); }
  function draw() { dial(); text(); }
  /* ---- touch it ---- */
  function hit(e) { var b = svg.getBoundingClientRect(), x = e.clientX - b.left - b.width / 2, y = e.clientY - b.top - b.height / 2, d = Math.hypot(x, y) / (Math.min(b.width, b.height) / 220); if (d < 46 || d > 110 || !R.length) return -1;
    var a = (Math.atan2(x, -y) + 2 * Math.PI) % (2 * Math.PI), best = -1, m = .16; R.forEach(function (r, j) { var g = Math.abs(ang(r[0]) - a); g = Math.min(g, 2 * Math.PI - g); if (g <= m) { m = g; best = j; } }); return best; }
  svg.addEventListener('pointermove', function (e) { if (play || lock || e.pointerType === 'touch') return; var j = hit(e); if (j !== run) { run = j; draw(); } });
  svg.addEventListener('pointerleave', function () { if (!lock && !play && run >= 0) { run = -1; draw(); } });
  svg.addEventListener('click', function (e) { if (play) return; var j = hit(e); lock = j >= 0 && !(lock && j === run); run = lock ? j : -1; draw(); });
  svg.addEventListener('keydown', function (e) { var d = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1 }[e.key]; if (e.key === 'Escape') { run = -1; lock = false; draw(); return; } if (!d || !R.length || play) return; e.preventDefault(); run = Math.max(0, Math.min(R.length - 1, (run < 0 ? R.length : run) + d)); lock = true; draw(); });
  box.addEventListener('click', function (e) { var b = e.target.closest('[data-k]'); if (!b || play) return; var k = b.getAttribute('data-k'); feed = feed === k ? '' : k; run = -1; lock = false; draw(); if (window.gtag) gtag('event', 'live_desk', { pick: k }); });
  /* ---- the loop (James, Dec 29: "make it on a loop no replay"): 24 hours in 8 s, 6 s of rest on the live numbers, again.
     It waits while someone points at it and when it is off screen. A pick (a feed or a mark) shows for 5 seconds, then the overall numbers come back (James);
     only a mouse resting on the reading itself keeps it open, so its links can be clicked. With "less motion" set it stays still ---- */
  var over = false, seen = !('IntersectionObserver' in window), wait = Date.now() + 300, SWEEP = 8000, REST = 6000;
  if (!seen) new IntersectionObserver(function (e) { seen = e[0].isIntersecting; if (!seen) stop(); }).observe(svg);
  function stop() { if (play) { play = 0; draw(); } wait = Date.now() + REST; }
  box.addEventListener('pointerenter', function (e) { if (e.pointerType !== 'touch') { over = true; stop(); } }); box.addEventListener('pointerleave', function () { over = false; wait = Date.now() + 2500; });
  box.addEventListener('focusin', function () { if (box.querySelector(':focus-visible')) { over = true; stop(); } }); box.addEventListener('focusout', function () { over = false; });
  var back = 0, reading = false; out.addEventListener('pointerenter', function (e) { reading = e.pointerType !== 'touch'; }); out.addEventListener('pointerleave', function () { reading = false; if (back) back = Math.max(back, Date.now() + 1000); });
  box.addEventListener('pointerdown', function () { stop(); }, true); box.addEventListener('click', function () { back = feed || lock ? Date.now() + 5000 : 0; }); svg.addEventListener('keydown', function () { back = lock ? Date.now() + 5000 : 0; });
  setInterval(function () { if (!back || Date.now() < back || reading || out.contains(document.activeElement)) return; back = 0; feed = ''; run = -1; lock = false; over = false; wait = Date.now() + 2500; draw(); }, 200);
  function sweep() { var t0 = performance.now(), a = R[0][0] - 60, z = R[R.length - 1][0], n = -1; feed = ''; run = -1; lock = false; play = a;
    (function step(t) { if (!play) return; var q = (t - t0) / SWEEP; if (q >= 1 || document.hidden) { stop(); return; } play = a + (z - a) * Math.max(0, q);
      var c = 0; while (c < R.length && R[c][0] <= play) c++; if (c !== n) { n = c; draw(); } else hand(); requestAnimationFrame(step); })(t0); }
  setInterval(function () { if (!still && !play && !over && seen && !document.hidden && !back && R.length > 1 && Date.now() >= wait) sweep(); }, 250);
  /* ---- data ---- */
  function load() { A.get('/desk_log.json').then(function (d) { var l = d.rows || [], end = l.length ? l[l.length - 1][0] : 0; R = l.filter(function (r) { return r[0] > end - 86400; }); if (!lock) run = -1; else if (run >= R.length) { run = -1; lock = false; }
      if (!play) draw(); }).catch(function (e) { if (window.console) console.warn('desk log', e); });
    Object.keys(FILE).forEach(function (k) { A.get('/' + FILE[k] + '.json').then(function (d) { D[k] = d; if (!play) text(); }).catch(function (e) { if (window.console) console.warn('live desk', k, e); }); }); }
  load(); setInterval(load, 2 * 60000); setInterval(function () { if (!play && !document.hidden) draw(); }, 30000);
})();
