/* Dec 29, 2026 (James): the live desk at the top of the homepage, in place of the office photo. Computers and tablets only.
   Feeds on the left, our indicators on the right, every number read from the same files as the rest of the site.
   Pick a feed: the wires show which indicators use it, and the box below shows its newest reading. Pick an indicator: its feeds light up, with its top result.
   It tours by itself every 6 s until someone picks something; the logo in the middle starts and stops the tour. A file over 90 minutes old shows "–". Loads before home.js. */
(function () {
  var A = window.AID, box = document.getElementById('ld'); if (!A) return;
  /* home.js reads many of the same files: share one download for 30 seconds (each reader gets its own copy) */
  var C = {}; A.get = function (f) { var n = Date.now(); if (!C[f] || n - C[f].t > 3e4) { C[f] = { t: n, p: fetch(f + '?v=' + n).then(function (r) { if (!r.ok) throw new Error(f + ' ' + r.status); return r.text(); }) }; C[f].p.catch(function () { delete C[f]; }); } return C[f].p.then(JSON.parse); };
  if (!box || innerWidth < 760) return;
  var E = A.esc, D = {}, sel = 'gap', tour = true, over = false, still = window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches; if (still) tour = false;
  var FILE = { pulse: 'alpha_pulse', lag: 'alpha_desk', desk: 'desk', war: 'warroom', gap: 'gaps', dz: 'expiry', mt: 'most_traded' };
  var FEED = ['al', 'pk', 'nw', 'air', 'sat', 'mk'], OUT = ['lag', 'heat', 'gap', 'dz'];
  var USES = { lag: ['al', 'pk'], heat: ['pk', 'nw', 'air', 'sat', 'mk'], gap: ['al', 'pk'], dz: ['al', 'pk'] };
  var ORDER = ['gap', 'nw', 'heat', 'al', 'lag', 'air', 'dz', 'pk', 'sat', 'mk'], at = 0;
  var ok = function (k) { return D[k] && A.mins(D[k].updated) <= 90 ? D[k] : null; };
  var ago = function (t) { var m = A.mins(t); return m < 1 ? 'just now' : m < 60 ? m + ' min ago' : Math.round(m / 60) + ' h ago'; };
  var pct = function (v) { return '<span class="' + (v < 0 ? 'dn' : 'up') + '">' + (v < 0 ? '−' : '+') + Math.abs(v).toFixed(1) + '%</span>'; };
  var ask = function (t, o) { t = String(t || ''); o = o && String(o).replace(/^(Above|Below|At least|Between|Over|Under)\b/, function (m) { return m.toLowerCase(); }); return /_{2,}/.test(t) && o ? t.replace(/_{2,}/, o) : t.replace(/\s*(by|before|on|in)?\s*\.\.\.\??$/i, function (m, w) { return w ? ' ' + w : ''; }) + (o && !/^yes$/i.test(o) ? (/\.\.\.\??$/.test(t) ? ' ' : /\?$/.test(t) ? ' ' : ', ') + o : ''); };
  var utm = function (u) { return /alphaarcade\.com/.test(u) ? u + (u.indexOf('?') < 0 ? '?' : '&') + 'utm_source=alphainteldesk&utm_medium=homepage' : u; };
  var sum = function (f) { return D.war.hotspots.reduce(function (s, h) { return s + (f(h) || 0); }, 0); };
  var heat = function () { var w = ok('war'); return w && w.hotspots.slice().sort(function (a, b) { return b.score - a.score; })[0]; };
  var lag = function () { var d = ok('lag'); if (!d) return null; var add = A.mins(d.updated); return (d.lag || []).filter(function (x) { return x.ok && x.idle + add <= 1440 && Math.abs(x.d) >= 1; }).sort(function (a, b) { return Math.abs(b.d) - Math.abs(a.d); })[0]; };
  var sats = function () { var w = ok('war'); return w ? w.hotspots.map(function (h) { var y = (h.why || []).filter(function (x) { return x.k === 'fires'; })[0], m = y && /^(\d+) .*normally ~(\d+)/.exec(y.t); return m && { h: h, n: +m[1], u: +m[2], on: (h.parts || {}).fires || 0 }; }).filter(Boolean) : []; };
  /* the short number in each box */
  var VAL = {
    al: function () { var d = ok('pulse'); return d && d.markets_live + ' live'; },
    pk: function () { var d = ok('gap'); return d && ago(d.updated).replace(' ago', ''); },
    nw: function () { var d = ok('desk'), n = d && (d.news || [])[0]; return n && ago(n.time).replace(' ago', ''); },
    air: function () { var d = ok('war'); return d && d.aircraft != null && d.aircraft + ' up'; },
    sat: function () { var s = sats(); return s.length && s.reduce(function (a, x) { return a + x.n; }, 0).toLocaleString('en-US'); },
    mk: function () { var d = ok('desk'), q = d && (d.quotes || {}).sp500; return q && pct(q.change); },
    lag: function () { var x = lag(); return x && Math.abs(x.d).toFixed(1) + '¢'; },
    heat: function () { var h = heat(); return h && '<span style="color:' + A.heat(h.score) + '">' + h.score + '</span>'; },
    gap: function () { var d = ok('gap'), g = d && A.best(d.gaps); return g && '<span class="up">' + A.c(g.net) + '</span>'; },
    dz: function () { var d = ok('dz'); return d && d.rows.length; } };
  /* the box below: [heading, line, small line, link, link text] */
  var OFF = ['This feed is updating', 'The last reading is more than 90 minutes old, so we don’t show it.', '', '', ''];
  var SAY = {
    al: function () { var d = ok('mt'), m = d && (d.alpha || [])[0]; return m && ['Most traded on Alpha Arcade today', E(ask(m.title, /_{2,}/.test(m.title) ? m.lead : '')) + ' <b>' + A.c(m.price) + '</b>', A.usd(m.vol24) + ' traded in 24 hours', utm(m.url), 'Open on Alpha Arcade']; },
    pk: function () { var d = ok('mt'); if (!d) return; var s = (((d.polymarket || [])[0] || {}).vol24 || 0) >= (((d.kalshi || [])[0] || {}).vol24 || 0) ? 'polymarket' : 'kalshi', m = (d[s] || [])[0]; return m && ['Most traded on Polymarket and Kalshi today', E(m.title) + (m.lead ? ' <b>' + E(m.lead) + ', ' + A.c(m.price) + '</b>' : ''), A.usd(m.vol24) + ' traded on ' + A.NM[s] + ' in 24 hours', m.url, 'Open on ' + A.NM[s]]; },
    nw: function () { var d = ok('desk'), n = d && (d.news || [])[0]; return n && ['Newest headline', E(n.title), E(n.src) + ', ' + ago(n.time), n.url, 'Read the story']; },
    air: function () { var d = ok('war'); if (!d || d.aircraft == null) return; var h = d.hotspots.slice().sort(function (a, b) { return ((b.flights || {}).n || 0) - ((a.flights || {}).n || 0); })[0], n = h && (h.flights || {}).n; return ['Military aircraft we can see right now', '<b>' + d.aircraft + '</b> broadcasting their position worldwide', n ? 'Most near an area we watch: ' + E(h.name) + ', ' + n : 'None near the areas we watch', '/intel-hub.html#heat-map', 'See the areas']; },
    sat: function () { var s = sats(), x = s.filter(function (y) { return y.on > 0 && y.n > y.u; }).sort(function (a, b) { return b.on - a.on; })[0]; if (!s.length) return; return x ? ['Furthest above normal from space', E(x.h.name) + ': <b>' + x.n.toLocaleString('en-US') + '</b> heat spots in 24 hours', 'Normally about ' + x.u.toLocaleString('en-US') + '. Many are ordinary fires', '/intel-hub.html#heat-map', 'See the areas'] : ['Heat spots seen from space', 'No area we watch is counting above normal', 'Last 24 hours, NASA satellites', '/intel-hub.html#heat-map', 'See the areas']; },
    mk: function () { var d = ok('desk'); if (!d) return; var q = d.quotes || {}, c = d.crypto || {}, r = []; if (q.sp500) r.push('S&amp;P 500 ' + pct(q.sp500.change)); if (q.brent) r.push('Brent oil <b>$' + q.brent.price.toFixed(2) + '</b>'); if (q.gold) r.push('Gold ' + pct(q.gold.change)); if (c.btc) r.push('Bitcoin ' + pct(c.btc.change)); return r.length && ['Markets, change on the day', r.join(' <i>·</i> '), 'Oil and the VIX fear gauge can lift the conflict scores', '/intel-hub.html', 'Open the Intel Hub']; },
    lag: function () { var d = ok('lag'), x = lag(); if (!d) return; return x ? ['Lag Radar: furthest apart right now', E(ask(x.t, x.o)), 'Alpha <b>' + A.c(x.a) + '</b>, ' + A.NM[x.s] + ' <b>' + A.c(x.p) + '</b>, before fees', '/intel-hub.html#k-alp', 'Open the Lag Radar'] : ['Lag Radar', 'Alpha is within 1¢ of the bigger sites on every confirmed match', 'Alpha trades from the last 24 hours only', '/intel-hub.html#k-alp', 'Open the Lag Radar']; },
    heat: function () { var h = heat(), S = { flights: 'military flights', news: 'conflict news', radar: 'top headlines', markets: 'market moves', fires: 'satellite heat', wiki: 'Wikipedia readers', advisory: 'travel advisories', odds: 'strike odds', station: 'planes on station', netout: 'internet outages', trends: 'searches' }; if (!h) return; var P = h.parts || {}, k = Object.keys(P).filter(function (x) { return S[x] && P[x] > 0; }).sort(function (a, b) { return P[b] - P[a]; }).slice(0, 2).map(function (x) { return S[x]; }); return ['Hottest area right now', E(h.name) + ' <b style="color:' + A.heat(h.score) + '">' + h.score + ' of 100, ' + A.level(h).toLowerCase() + '</b>', k.length ? 'Driven by ' + (k.length > 1 ? k.slice(0, -1).join(', ') + ' and ' : '') + k[k.length - 1] : 'Every signal is near normal', '/intel-hub.html#heat-map', 'Open the heat map']; },
    gap: function () { var d = ok('gap'), g = d && A.best(d.gaps); if (!d) return; return g ? ['Biggest confirmed gap', E(ask(g.title, g.outcome)) + ' <b class="up">' + A.c(g.net) + ' after fees</b>', A.NM[g.low.site] + ' ' + A.c(g.low.price) + ', ' + A.NM[g.high.site] + ' ' + A.c(g.high.price) + '. About ' + A.usd(g.fill.usd) + ' to fill', '/gap-scanner.html#g=' + A.key(g), 'See this gap'] : ['Price gaps', 'No confirmed gap with $100 or more to fill right now', 'We check about every 20 minutes', '/gap-scanner.html', 'Open the Gap Scanner']; },
    dz: function () { var d = ok('dz'), H = window.HOME || {}, x = d && H.signDz && H.signDz(d); if (!d) return; return x ? ['Danger Zone: grade A, closing soonest', E(ask(x.title, x.outcome)) + ' <b>' + E(String(x.side).toUpperCase()) + ' ' + A.c(x.ask) + '</b>', 'Closes ' + A.day(x.close) + '. If you’re wrong, you lose what you paid', '/expiry-returns.html' + (H.dzKey ? '#c=' + H.dzKey(x) : ''), 'See its grade'] : ['Danger Zone', '<b>' + d.rows.length + '</b> contracts at 80¢ or more, graded', 'If you’re wrong, you lose what you paid', '/expiry-returns.html', 'Open the Danger Zone']; } };
  var $$ = function (q) { return [].slice.call(box.querySelectorAll(q)); }, out = box.querySelector('.ld-r'), mid = box.querySelector('.ld-m');
  function lit(k) { return USES[k] ? USES[k].concat(k) : OUT.filter(function (o) { return USES[o].indexOf(k) >= 0; }).concat(k); }
  function draw() {
    var L = lit(sel);
    $$('[data-k]').forEach(function (b) { var k = b.getAttribute('data-k'), v = VAL[k] && VAL[k](), i = b.querySelector('em');
      if (b.tagName.toLowerCase() === 'g') { b.setAttribute('class', L.indexOf(k) >= 0 ? 'on' : ''); return; }
      if (i) { var h = v || '–'; if (i.innerHTML !== String(h)) i.innerHTML = h; }
      b.setAttribute('aria-pressed', k === sel); b.classList.toggle('lit', L.indexOf(k) >= 0); });
    var known = Object.keys(D).length, s = SAY[sel]() || (known > 6 ? OFF : ['Reading the feeds…', '', '', '', '']), ext = /^http/.test(s[3]);
    var h = '<strong>' + s[0] + '</strong><p>' + s[1] + '</p><div><span>' + s[2] + '</span>' + (s[3] ? '<a href="' + (ext ? A.url(s[3]) : E(s[3])) + '"' + (ext ? ' target="_blank" rel="noopener"' : '') + '>' + s[4] + ' →</a>' : '') + '</div>';
    if (out.getAttribute('data-h') !== h) { out.setAttribute('data-h', h); out.innerHTML = h; if (!still) { out.classList.remove('in'); void out.offsetWidth; out.classList.add('in'); } }
    out.setAttribute('aria-live', tour ? 'off' : 'polite'); mid.setAttribute('aria-label', tour ? 'Pause the tour' : 'Play the tour'); mid.querySelector('span').textContent = tour ? 'Pause' : 'Play'; mid.classList.toggle('go', tour); }
  box.addEventListener('click', function (e) { var b = e.target.closest('button'); if (!b) return; if (b === mid) { tour = !tour; draw(); return; } sel = b.getAttribute('data-k'); at = ORDER.indexOf(sel); tour = false; draw();
    if (window.gtag) gtag('event', 'live_desk', { pick: sel }); });
  box.addEventListener('mouseenter', function () { over = true; }); box.addEventListener('mouseleave', function () { over = false; });
  box.addEventListener('focusin', function () { over = true; }); box.addEventListener('focusout', function () { over = false; });
  setInterval(function () { if (!tour || over || document.hidden) return; at = (at + 1) % ORDER.length; sel = ORDER[at]; draw(); }, 6000);
  function load() { Object.keys(FILE).forEach(function (k) { A.get('/' + FILE[k] + '.json').then(function (d) { D[k] = d; draw(); }).catch(function (e) { D[k] = D[k] || {}; if (window.console) console.warn('live desk', k, e); draw(); }); }); }
  load(); setInterval(load, 5 * 60000); setInterval(draw, 60000); draw();
})();
