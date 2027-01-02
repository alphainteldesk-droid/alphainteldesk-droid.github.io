/* The Intel Hub page (Dec 26, 2026, owner's redesign): the map with the area brief beside it, one box with a tab per topic
   (Conflict Radar, Gas, GPUs, Bonds, Movies; each tab shows its key number) and Alpha & Algorand in a box of its own.
   Every number comes from the same files as before (warroom, gas, gpu, alpha_pulse, movies, desk). The longer tables still come from
   intel-hub.js, alpha-pulse.js and movies.js: they fill the drop-downs. */
(function () {
  var A = window.AID, E = A.esc, $ = A.$, HS = [], SEL = null, TAB = 'gas', GPU = null, CHIP = 'H100';
  var SIG = { flights: 'Military flights', news: 'Conflict news', trends: 'Searches', radar: 'Conflict Radar', markets: 'Market moves', ships: 'Shipping', oil: 'Oil', airspace: 'Airspace', fires: 'Satellite fires', advisory: 'Travel advisories', netout: 'Internet outages', jam: 'GPS jamming', wiki: 'Wikipedia readers', station: 'Planes on station', landed: 'Landings', odds: 'Strike odds' };
  var D = function (n, d) { return '$' + (+n).toFixed(d == null ? 2 : d); }, noon = function (d) { return new Date(d + (d.length === 7 ? '-15' : '') + 'T12:00:00Z'); };
  var fd = function (d, o) { return noon(d).toLocaleDateString('en-US', Object.assign({ timeZone: 'UTC' }, o)); };
  var warn = function (n) { return function (e) { if (window.console) console.warn('Intel Hub: ' + n, e); }; };
  var fact = function (l, v, n) { return '<div class="fx1"><span>' + l + '</span><strong>' + v + '</strong><small>' + n + '</small></div>'; };
  var key = function (k, v, n) { $('n-' + k).textContent = v; $('s-' + k).textContent = n; };   // the number on a tab
  var ago = function (t) { var h = (Date.now() - Date.parse(t)) / 36e5; return h < 1 ? Math.max(1, Math.round(h * 60)) + ' min ago' : h < 24 ? Math.round(h) + ' h ago' : A.day(t); };

  /* Dec 27 (owner): a small chart along the bottom of a tile. Lines and bars are scaled to their own range: they show the shape, the number above gives the value */
  function spark(v, c, bars) { v = (v || []).filter(function (x) { return x != null && isFinite(x); }); if (v.length < 2) return '';
    var hi = Math.max.apply(null, v), lo = bars ? 0 : Math.min.apply(null, v), r = hi - lo || 1, n = v.length, Y = function (x) { return (40 - (x - lo) / r * 34).toFixed(1); };
    if (bars) return '<svg class="spk" viewBox="0 0 100 44" preserveAspectRatio="none" aria-hidden="true">' + v.map(function (x, i) { var w = 100 / n; return '<rect x="' + (i * w + w * .14).toFixed(2) + '" y="' + Y(x) + '" width="' + (w * .72).toFixed(2) + '" height="' + (44 - Y(x)).toFixed(1) + '" fill="' + c + '" opacity="' + (i ? .45 : .9) + '"/>'; }).join('') + '</svg>';
    var p = v.map(function (x, i) { return (i ? 'L' : 'M') + (i / (n - 1) * 100).toFixed(2) + ' ' + Y(x); }).join('');
    return '<svg class="spk" viewBox="0 0 100 44" preserveAspectRatio="none" aria-hidden="true"><path class="f" d="' + p + 'L100 44L0 44Z" fill="' + c + '"/><path class="l" d="' + p + '" stroke="' + c + '"/></svg>'; }
  var mini = function (k, h) { var b = $('t-' + k), m = b.querySelector('.mn'); if (!m) { m = document.createElement('span'); m.className = 'mn'; b.appendChild(m); } m.innerHTML = h; };

  /* ---- the tour: the map steps through the areas by itself until someone touches it (wide screens only) ---- */
  var TOUR = null, still = window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches;
  function stop() { clearInterval(TOUR); TOUR = null; $('ab').setAttribute('aria-live', 'polite'); $('tour').textContent = 'Tour the map'; }
  function tour() { stop(); $('ab').setAttribute('aria-live', 'off'); $('tour').textContent = 'Pause the tour';
    TOUR = setInterval(function () { if (document.hidden || innerWidth <= 1000 || !HS.length || $('heat-map').querySelector('details[open]') || $('heat-map').matches(':hover')) return;
      var t = HS.slice(0, 5), i = t.map(function (h) { return h.id; }).indexOf(SEL); pick(t[(i + 1) % t.length].id); }, 6000); }
  $('tour').onclick = function () { if (TOUR) stop(); else tour(); };

  /* ---- tabs ---- */
  function tab(t, jump) { TAB = t;
    [].forEach.call(document.querySelectorAll('[data-tab]'), function (b) { b.setAttribute('aria-selected', b.getAttribute('data-tab') === t ? 'true' : 'false'); });
    [].forEach.call(document.querySelectorAll('[data-pane]'), function (p) { p.hidden = p.getAttribute('data-pane') !== t; });
    if (jump) $('panel').scrollIntoView({ block: 'start' });
    try { if (window.gtag) gtag('event', 'intel_hub_tab', { tab: t, where: 'page' }); } catch (e) {} }
  document.addEventListener('click', function (e) { var b = e.target.closest('[data-tab]'), a = e.target.closest('[data-a]');
    if (b) tab(b.getAttribute('data-tab')); if (a) { stop(); pick(a.getAttribute('data-a'), !a.closest('#mv')); } });

  /* ---- map and area brief ---- */
  /* Dec 27 (owner): detailed regional maps in place of the one world map. The picked area is the big map; the five hottest are small live maps under it.
     regions/*.svg = the drawings (Natural Earth, public domain), regions/regions.json = where each map sits plus its towns, war_pts.json = what happened where (war_pts.py) */
  var RG = null, PT = {};
  function xy(r, la, lo) { var m = Math.log(Math.tan(Math.PI / 4 + la * Math.PI / 360)) * 180 / Math.PI; return [(lo - r.x0) / r.w * 100, (r.t - m) / (r.t - r.b) * 100]; }
  var inn = function (p) { return p[0] > .5 && p[0] < 99.5 && p[1] > .8 && p[1] < 99.2; }, bare = function (s) { return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); };
  function dots(id, small) { var r = RG[id], d = PT[id] || {}, k = small ? 2.1 : 1, ev = d.ev || [], mx = Math.max(4, ev.length ? ev[0][3] : 0);
    return '<svg class="rg-d" viewBox="0 0 960 600"' + (small ? ' preserveAspectRatio="xMidYMid slice"' : '') + ' aria-hidden="true">' + (d.fi || []).map(function (f) { var p = xy(r, f[0], f[1]); return inn(p) ? '<circle class="fi" cx="' + (p[0] * 9.6).toFixed(1) + '" cy="' + (p[1] * 6).toFixed(1) + '" r="' + (Math.min(7, 2.6 + Math.sqrt(f[2]) * .7) * (small ? 1.5 : 1)).toFixed(1) + '"/>' : ''; }).join('') +
      ev.slice(0, small ? 8 : 16).map(function (e, i) { var p = xy(r, e[1], e[2]), R = (7 + 27 * Math.sqrt(e[3] / mx)) * (small ? 1.5 : 1); if (!inn(p)) return ''; var c = 'cx="' + (p[0] * 9.6).toFixed(1) + '" cy="' + (p[1] * 6).toFixed(1) + '"'; return (i < 3 && !small ? '<circle class="pu" ' + c + ' r="' + R.toFixed(1) + '" style="animation-delay:' + i * .7 + 's"/>' : '') + '<circle class="ev"' + (small ? '' : ' data-ev="' + i + '"') + ' ' + c + ' r="' + R.toFixed(1) + '"/><circle class="ec" ' + c + ' r="' + 3.4 * k + '"/>'; }).join('') +
      (d.ac || []).map(function (a) { var p = xy(r, a[0], a[1]); return inn(p) ? '<path class="ac' + (/landed/.test(a[2]) ? ' ld' : '') + '" transform="translate(' + (p[0] * 9.6).toFixed(1) + ' ' + (p[1] * 6).toFixed(1) + ') scale(' + (small ? 1.9 : 1.15) + ')" d="M0 -9L2 -2L10 3V5L2 3L1.500 8L4 10V11L0 10L-4 11V10L-1.500 8L-2 3L-10 5V3L-2 -2Z"><title>' + E(a[2]) + '</title></path>' : ''; }).join('') + '</svg>'; }
  function names(id, box) { var r = RG[id], W = box.clientWidth, H = W / 1.6, used = [], out = [], tight = W < 460, ev = ((PT[id] || {}).ev || []).slice(0, tight ? 3 : 5), top = ev.map(function (e) { return bare(e[0]); });
    function put(x, y, w, h, t, cls, mid) { var tries = mid ? [[x - w / 2, y - h / 2]] : [[x + 9, y - h / 2], [x - 9 - w, y - h / 2], [x - w / 2, y + 9], [x - w / 2, y - h - 9]];
      for (var i = 0; i < tries.length; i++) { var a = tries[i][0], b = tries[i][1]; if (a < 3 || b < 3 || a + w > W - 3 || b + h > H - 3) continue; if (used.some(function (u) { return a < u[0] + u[2] && a + w > u[0] && b < u[1] + u[3] && b + h > u[1]; })) continue;
        used.push([a, b, w, h]); out.push('<span class="' + cls + '" style="left:' + (a / W * 100).toFixed(2) + '%;top:' + (b / H * 100).toFixed(2) + '%">' + t + '</span>'); return true; } return false; }
    ev.forEach(function (e) { var p = xy(r, e[1], e[2]); if (inn(p)) put(p[0] * W / 100, p[1] * H / 100, e[0].length * 7.6 + String(e[3]).length * 8 + 16, 20, '<button type="button" data-ev="' + ev.indexOf(e) + '" aria-label="' + E(e[0] + ', ' + e[3] + ' stories. Show them') + '"><b>' + E(e[0]) + '</b> ' + e[3] + '</button>', 'rg-e'); });
    r.l.forEach(function (l, i) { if (!tight || i < 4) put(l[1] * W / 100, l[2] * H / 100, l[0].length * 9.6 + 4, 16, E(l[0]), 'rg-c', 1); });
    r.c.slice(0, tight ? 5 : 11).forEach(function (c) { var n = bare(c[0]); if (top.some(function (t) { return t === n || t.indexOf(n) === 0 || n.indexOf(t) === 0; })) return; if (put(c[1] * W / 100, c[2] * H / 100, c[0].length * 6.9 + 4, 16, E(c[0]), 'rg-t')) out.push('<i style="left:' + c[1] + '%;top:' + c[2] + '%"></i>'); });
    return out.join(''); }
  /* tap a town: its latest stories, on top of the map */
  function card(i) { var e = ((PT[SEL] || {}).ev || [])[i], p = $('rg-p'), s = e && e[4] || []; if (!p) return; if (!e) { p.hidden = true; return; }
    p.innerHTML = '<div><strong>' + E(e[0]) + '</strong><span class="mu">' + e[3] + ' stories in 24 h</span><button type="button" aria-label="Close">×</button></div>' + (s.length ? s.map(function (x) { return '<a href="' + A.url(x[2]) + '" target="_blank" rel="noopener">' + E(x[1]) + '<span class="mu">' + E(x[0]) + ', ' + ago(new Date(x[3] * 1000)) + '</span></a>'; }).join('') : '<p class="t2">No story from a major outlet yet. These come from smaller and local papers.</p>'); var left = xy(RG[SEL], e[1], e[2])[0] > 50; p.style.left = left ? '10px' : 'auto'; p.style.right = left ? 'auto' : '10px'; p.hidden = false; p.querySelector('button').onclick = function (ev) { ev.stopPropagation(); card(-1); }; }
  function draw() { var h = HS.filter(function (x) { return x.id === SEL; })[0], hm = $('hm'); if (!h) return;
    if (!RG || !RG[SEL]) { hm.className = 'hm'; A.map(hm, HS, SEL, function (x) { stop(); pick(x); }); }      // the old world map is the backup
    else { hm.className = 'rg'; hm.onclick = function (e) { var t = e.target.closest('[data-ev]'); if (e.target.closest('a')) return; if (t) { stop(); card(+t.getAttribute('data-ev')); } else card(-1); }; var d = PT[SEL] || {};
      hm.innerHTML = '<img src="/regions/' + E(SEL) + '.svg?v=1" alt="Map of ' + E(h.name) + (d.ev && d.ev.length ? '. Most reports: ' + E(d.ev.slice(0, 3).map(function (e) { return e[0] + ' ' + e[3]; }).join(', ')) : '') + '">' + dots(SEL) + '<div class="rg-n">' + names(SEL, hm) + '</div><div class="rg-p" id="rg-p" hidden></div>';
      $('rg-k').innerHTML = '<span><i class="k-e"></i>News stories about fighting in the last 24 h, by town</span><span><i class="k-f"></i>Satellite heat spots (fires, gas flares or strikes)</span><span><svg width="16" height="16" viewBox="-11 -11 22 23" aria-hidden="true"><path fill="#7fe3ff" d="M0 -9L2 -2L10 3V5L2 3L1.500 8L4 10V11L0 10L-4 11V10L-1.500 8L-2 3L-10 5V3L-2 -2Z"/></svg>Military planes (' + (d.ac || []).length + ')</span>'; }
    var sx = $('mv').scrollLeft;
    $('mv').innerHTML = HS.slice(0, 5).map(function (h) { var t = h.trend || {}, d = t.d1, c = A.heat(h.score), m = RG && RG[h.id]; return '<button type="button" data-a="' + E(h.id) + '" aria-pressed="' + (h.id === SEL) + '" style="--hc:' + c + '"' + (m ? ' class="m"' : '') + '>' + (m ? '<span class="rg rg-s"><img src="/regions/' + E(h.id) + '.svg?v=1" alt="">' + dots(h.id, 1) + '</span>' : '') + '<span>' + E(h.name) + '</span><strong>' + h.score + '</strong><small' + (d > 2 ? ' class="u"' : d < -2 ? ' class="d"' : '') + '>' + (d == null ? 'new' : Math.abs(d) <= 2 ? 'steady today' : (d > 0 ? '▲ ' : '▼ ') + Math.abs(d) + ' in 24h') + '</small>' + (m ? '' : spark(t.spark, c)) + '</button>'; }).join(''); $('mv').scrollLeft = sx; }
  function room() { var b = $('ab'), keep = SEL, mx = 0; b.style.minHeight = ''; if (innerWidth <= 1000) { brief(); return; }      // keep room for the longest brief, so nothing below moves during the tour
    HS.slice(0, 5).forEach(function (x) { SEL = x.id; brief(); mx = Math.max(mx, b.offsetHeight); }); SEL = keep; brief(); b.style.minHeight = mx + 'px'; }
  window.hubRoom = room;
  addEventListener('resize', function () { clearTimeout(room.t); room.t = setTimeout(function () { room(); draw(); }, 200); });
  function pick(id, jump) { SEL = id; draw(); brief(); if (jump) $('heat-map').scrollIntoView({ block: 'start' }); }
  function brief() {
    var h = HS.filter(function (x) { return x.id === SEL; })[0]; if (!h) return;
    var p = Object.keys(h.parts || {}).filter(function (k) { return h.parts[k] > 0 && SIG[k]; }).sort(function (a, b) { return h.parts[b] - h.parts[a]; }).slice(0, 5), c = A.heat(h.score), m = h.markets || {}, has = function (x) { return x.price != null; }, mk = (m.alpha || []).filter(has).slice(0, 2).concat((m.other || []).filter(has).slice(0, 2)).slice(0, 3);      // no price (nobody to trade with, alpha_books.py) = not listed
    $('ab').innerHTML = '<div class="ab-h"><strong style="color:' + c + '">' + h.score + '</strong><div><strong>' + E(h.name) + '</strong><span class="t2">' + A.level(h) + '. ' + (p.length ? 'Biggest driver: ' + SIG[p[0]].toLowerCase().replace('conflict radar', 'Conflict Radar').replace('wikipedia', 'Wikipedia') : 'Nothing unusual right now') + '</span></div></div>' +
      '<div class="ab-2"><div><p class="mu" style="margin:0 0 8px">What is driving it</p>' + (p.length ? p.map(function (k) { return '<div class="ab-b"><span>' + SIG[k] + '</span><i><b style="width:' + Math.min(100, h.parts[k]) + '%;background:' + c + '"></b></i><strong>' + h.parts[k] + '</strong></div>'; }).join('') : '<p class="t2" style="margin:0">Every signal is at or below its normal here.</p>') + '</div>' +
      '<div><p class="mu" style="margin:0 0 2px">Markets on this area</p>' + (mk.length ? mk.map(function (x) { return '<div class="rw"><span><a href="' + A.url(x.url) + '" target="_blank" rel="noopener">' + E(x.title.replace(/_{2,}(.*) · (.+)$/, '$2$1').replace(/\s*(?:\.{3}|…)\?? · (.+)$/, ' $1?').replace(/\? · (.+)$/, ': $1')) + '</a><br><span class="mu sm">' + (A.NM[x.site] || E(x.site)) + '</span></span><strong>' + Math.round(x.price) + '¢</strong></div>'; }).join('') : '<p class="t2" style="margin:0">No open markets matched yet.</p>') + '</div></div>';
    $('ab-w').innerHTML = '<ul>' + (h.why || []).map(function (w) { return '<li>' + (/^https?:/.test(w.u || '') ? '<a href="' + A.url(w.u) + '" target="_blank" rel="noopener">' + E(w.t) + '</a>' : E(w.t)) + '</li>'; }).join('') + '</ul><button type="button" class="bs" data-h="' + E(h.id) + '">Every signal, explained</button>';
    $('ab-all').innerHTML = HS.map(function (x) { var d = (x.trend || {}).d1; return '<button type="button" class="ab-r" data-a="' + E(x.id) + '"' + (x.id === SEL ? ' aria-current="true"' : '') + '><strong style="color:' + A.heat(x.score) + '">' + x.score + '</strong><span>' + E(x.name) + '</span><span class="mu">' + (d == null ? 'New area' : d > 0 ? '+' + d : d < 0 ? '−' + -d : 'steady') + '</span></button>'; }).join('');
  }
  /* dots over 6 hours old are not shown */
  function war() { Promise.all([A.get('/warroom.json'), RG || A.get('/regions/regions.json').catch(function () { return null; }), A.get('/war_pts.json').catch(function () { return null; })]).then(function (q) { var d = q[0]; RG = q[1]; if (q[2]) PT = Date.now() - Date.parse(q[2].updated) < 6 * 36e5 ? q[2].areas || {} : {}; HS = (d.hotspots || []).slice().sort(function (a, b) { return b.score - a.score; }); A.clocks.go(); if (HS.length) { if (!HS.some(function (h) { return h.id === SEL; })) SEL = HS[0].id; draw(); room(); if (!$('tour').dataset.on) { $('tour').dataset.on = 1; $('tour').hidden = innerWidth <= 1000; if (!still) tour(); else stop(); } $('ih-n').textContent = 'All ' + HS.length + ' areas with an open market, and how the score works'; }
    if (d.updated) $('ih-u').textContent = 'Updated ' + A.time(d.updated); if (d.bonds) bonds(d.bonds); }).catch(warn('map')); }

  /* ---- gas ---- */
  function gas(g) {
    var s = ((g.eia || {}).series || {}).us || [], aaa = g.aaa || {}, now = aaa.price || (s.length && s[s.length - 1][1]), fc = (g.forecast || []).filter(function (f) { return Date.parse(f.close) > Date.now() && f.mid; }), last = fc[fc.length - 1], ago = ((g.eia || {}).year_ago || {}).us, wk = (g.eia || {}), w1 = wk.now && wk.week_ago ? Math.round((wk.now.us - wk.week_ago.us) * 100) : null;
    if (now) key('gas', D(now), w1 == null ? 'per gallon' : w1 === 0 ? 'flat this week' : (w1 > 0 ? '+' : '−') + Math.abs(w1) + '¢ this week');
    if (s.length < 8) return;
    mini('gas', spark(s.map(function (x) { return x[1]; }), '#2cc7f2'));
    var v = s.map(function (x) { return x[1]; }), n = v.length - 1, hi = Math.max.apply(null, v), lo = Math.min.apply(null, v), ih = v.indexOf(hi), il = v.lastIndexOf(lo), dn = (1 - v[n] / hi) * 100, up = (v[n] / lo - 1) * 100, mo = function (i) { return fd(s[i][0], { month: 'long' }); }, day = function (i) { return fd(s[i][0], { month: 'short', day: 'numeric' }); };
    var line = dn >= 3 && (ih > il || dn >= up) ? 'Gas is down ' + Math.round(dn) + '% from its ' + mo(ih) + ' peak' : up >= 3 ? 'Gas is up ' + Math.round(up) + '% from its ' + mo(il) + ' low' : 'Gas has been steady for six months';
    var mk = [], end = { i: n, t: D(v[n]) + ', ' + day(n), below: v[n] - lo < (hi - lo) * .5 }; if (n - ih > 2) mk.push({ i: ih, t: 'Peak ' + D(hi) + ', ' + day(ih) }); if (n - il > 4 && il > 1 && up >= 3) mk.push({ i: il, t: 'Low ' + D(lo) + ', ' + day(il), below: 1 }); mk.push(end);
    var pad = (hi - lo) * .22, r = g.rbob || {}, pr = g.pressure || {};
    $('p-gas').innerHTML = '<h2 class="ph">' + line + '</h2>' + A.line({ vals: v, lo: lo - pad, hi: hi + pad, h: 210, alt: line + '. Weekly US average, ' + day(0) + ' to ' + day(n), marks: mk, ax: [0, Math.round(n / 3), Math.round(n * 2 / 3), n].map(function (i) { return { i: i, t: day(i) }; }) }) +
      '<h3 class="ps">What traders expect next</h3><div class="f4">' + fc.map(function (f) { return fact(E(f.name), D(f.mid), 'likely ' + D(f.lo) + ' to ' + D(f.hi)); }).join('') + (aaa.price ? fact('Today (AAA)', D(aaa.price), 'national average') : '') + (ago ? fact('A year ago', D(ago), Math.abs(Math.round((v[n] - ago) * 100)) + '¢ ' + (v[n] >= ago ? 'below' : 'above') + ' the ' + new Date(s[s.length - 1][0] + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }) + ' average') : '') + '</div>' + (fc.length ? '' : '<p class="t2" style="margin:12px 0 0">No open gas market to read right now. Traders’ expectations come back when the next one opens.</p>') +
      (r.chg5d != null ? '<p class="t2" style="margin:14px 0 0">Wholesale gasoline is ' + (Math.abs(r.chg5d) < 1 ? 'flat over 5 days' : (r.chg5d < 0 ? 'down ' : 'up ') + Math.abs(r.chg5d).toFixed(0) + '¢ in 5 days') + '. Pump prices usually follow within 1 to 2 weeks' + (pr.dir === 'down' ? ', so they could keep falling.' : pr.dir === 'up' ? ', so they could rise.' : '.') + '</p>' : '');
  }

  /* ---- GPUs ---- */
  var WHAT = { H100: 'The older workhorse AI chip, from 2022', H200: 'An H100 with nearly double the memory', B200: 'The newer, much faster generation', B300: 'An upgraded B200 with more memory' };
  function months(gpu) { var by = {}, cur = new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' }).slice(0, 7);   // one price per month: Polymarket when it has one, else the busiest site
    (GPU.rows || []).forEach(function (r) { if (r.gpu !== gpu || r.month < cur || r.edge || !r.mid || r.lo == null) return; var o = by[r.month], w = function (x) { return (x.site === 'polymarket' ? 1e12 : 0) + (x.vol || 0); }; if (!o || w(r) > w(o)) by[r.month] = r; });
    return Object.keys(by).sort().slice(0, 7).map(function (k) { return by[k]; }); }
  function gpu() { if (!GPU) return;
    var L = ['H100', 'H200', 'B200', 'B300'].map(function (k) { return [k, months(k)]; }).filter(function (x) { return x[1].length; }); if (!L.length) { $('p-gpu').innerHTML = '<p class="t2">GPU prices arrive with the next update.</p>'; return; }
    if (!L.some(function (x) { return x[0] === CHIP; })) CHIP = L[0][0];
    var g = L.filter(function (x) { return x[0] === CHIP; })[0][1], mx = Math.max.apply(null, g.map(function (r) { return r.mid; })), z = g[g.length - 1], pc = Math.round((z.mid / g[0].mid - 1) * 100), ml = function (m) { return fd(m, { month: 'long', year: 'numeric' }); }, y0 = g[0].month.slice(0, 4), sites = g.map(function (r) { return r.site; }).filter(function (s, i, a) { return a.indexOf(s) === i; }).map(function (s) { return A.NM[s]; }).join(' and ');
    var ms = function (m, i) { return fd(m, { month: 'short' }) + (m.slice(0, 4) !== y0 && (m.slice(5) === '12' || i === g.length - 1) ? ' ’' + m.slice(2, 4) : ''); };
    $('p-gpu').innerHTML = '<div><h2 class="ph">What it costs to rent an AI chip for one hour</h2><span class="t2">Tap a chip to see its forecast. ' + fd(g[0].month, { month: 'long' }) + ' average, from ' + sites + ' traders.</span></div><div class="chips4">' + L.map(function (x) { return '<button type="button" data-chip="' + x[0] + '" aria-pressed="' + (x[0] === CHIP) + '"><strong>' + x[0] + '</strong><strong class="b">' + D(x[1][0].mid) + '</strong><span>' + WHAT[x[0]] + '</span></button>'; }).join('') + '</div>' +
      (g.length > 1 ? '<h3 class="ps">Traders expect the ' + CHIP + ' to ' + (Math.abs(pc) < 3 ? 'stay about the same' : pc < 0 ? 'get ' + -pc + '% cheaper' : 'cost ' + pc + '% more') + ' by ' + ml(z.month) + '</h3>' : '') +
      '<div class="gb" role="img" aria-label="' + E(CHIP + ' expected price per hour: ' + g.map(function (r) { return ml(r.month) + ' ' + D(r.mid); }).join(', ')) + '">' + g.map(function (r, i) { return '<div><strong>' + D(r.mid) + '</strong><i style="height:' + Math.round(r.mid / mx * 72) + '%' + (i ? '' : ';background:var(--ac)') + '"></i><span>' + ms(r.month, i) + '</span></div>'; }).join('') + '</div>' +
      (g.length > 2 ? '<p class="t2" style="margin:0">The further out, the less certain: ' + ml(g[1].month) + ' could land between ' + D(g[1].lo) + ' and ' + D(g[1].hi) + ', and ' + ml(z.month) + ' between ' + D(z.lo) + ' and ' + D(z.hi) + '.</p>' : '');
    [].forEach.call($('p-gpu').querySelectorAll('[data-chip]'), function (b) { b.onclick = function () { CHIP = b.getAttribute('data-chip'); gpu(); var n = $('p-gpu').querySelector('[data-chip="' + CHIP + '"]'); if (n) n.focus(); }; });
    key('gpu', D(L[0][1][0].mid), L[0][0] + ', per hour'); mini('gpu', spark(L[0][1].map(function (r) { return r.mid; }), '#2cc7f2', 1));
  }

  /* ---- bonds ---- */
  function bonds(b) {
    var n = b.now || {}, h = b.hist || {}, y = n.y10; if (y == null) return;
    var sg = function (v) { return (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(2); }, zone = { CALM: 'Calm', WATCH: 'Watch', WARNING: 'Warning', STRESS: 'Stress' }[b.zone] || String(b.zone || '').toLowerCase().replace(/^./, function (c) { return c.toUpperCase(); });
    key('bonds', y.toFixed(2) + '%', '10-year, ' + zone.toLowerCase());
    var v = (h.v || []).slice(); if (v.length < 200) return; v.push(y); mini('bonds', spark(v.slice(-120), '#2cc7f2'));
    var y0 = +h.start.slice(0, 4), m0 = +h.start.slice(5) - 1, I = function (m) { return (+m.slice(0, 4) - y0) * 12 + (+m.slice(5) - 1) - m0; }, N = v.length - 1, top = v.indexOf(Math.max.apply(null, v)), T = function (i) { return y0 + Math.floor((i + m0) / 12); }, lw = v.indexOf(Math.min.apply(null, v.slice(-240)), v.length - 240), a = b.analogs || {}, ax = [];
    for (var yr = Math.ceil((y0 + 3) / 20) * 20 - 10; yr < T(N) - 4; yr += 20) if (yr > y0 + 3) ax.push({ i: I(yr + '-01'), t: String(yr) });
    var line = 'the 10-year yield today is ' + y.toFixed(2) + '%';
    $('p-bond').innerHTML = '<h2 class="ph">' + Math.round((N + 1) / 12 / 10) * 10 + ' years of bond yields: today is ' + y.toFixed(2) + '%</h2>' + A.line({ vals: v, lo: -2, hi: Math.ceil(v[top] + 2), h: 250, line: y, alt: 'US long-term government bond yield since ' + y0 + '; ' + line, bands: (h.rec || []).map(function (r) { return [Math.max(0, I(r[0])), Math.min(N, I(r[1]))]; }),
      marks: [{ i: I('1929-10'), t: '1929 crash', x: 0, below: 1 }, { i: top, t: T(top) + ': ' + v[top].toFixed(1) + '%' }, { i: I('2008-09'), t: '2008 crash', below: 1, x: -100 }, { i: lw, t: T(lw) + ': ' + v[lw].toFixed(1) + '%', below: 1, x: -100 }, { i: N, t: 'Today ' + y.toFixed(2) + '%', c: '#f3cf45' }], ax: ax }) +
      '<p class="mu sm" style="margin:0">Gray bands are recessions. The dashed line is today’s level.</p>' +
      '<div class="f4">' + fact('10-year Treasury', y.toFixed(2) + '%', (n.chg30 > 0 ? 'up ' : n.chg30 < 0 ? 'down ' : 'flat, ') + Math.abs(n.chg30 || 0).toFixed(2) + ' in 30 days') + fact('10-year minus 2-year', sg(n.curve || 0), n.curve < 0 ? 'below zero: a warning' : 'below zero is a warning') + fact('Bond market mood', zone, 'Calm, Watch, Warning or Stress') + '</div>' +
      '<h3 class="ps">Bond prices and yields move in opposite directions</h3><div class="bx2"><div><strong>Yields up, bond prices down</strong><p>Usually means a hot economy, or worry about inflation or debt. Mortgages and loans cost more.</p></div><div><strong>Yields down, bond prices up</strong><p>Usually means investors want safety, or expect rate cuts. Borrowing gets cheaper.</p></div></div>' +
      '<p class="t2" style="margin:0"><strong style="color:var(--tx)">Right now:</strong> yields are ' + (Math.abs(n.chg30 || 0) < .05 ? 'about flat over 30 days' : (n.chg30 > 0 ? 'up ' : 'down ') + Math.abs(n.chg30).toFixed(2) + ' points in 30 days') + (b.zone === 'CALM' ? ', a normal pace' : '') + '. A fast jump, or a 10-year yield below the 2-year' + (n.curve < 0 ? ' (true right now)' : '') + ', is the real warning.</p>' +
      (a.n_episodes ? '<details class="dd"><summary>What happened last time yields were here</summary><p class="t2" style="margin:0 0 12px">Yields have been this close to today’s level ' + a.n_episodes + ' times since ' + y0 + '. A recession was under way or came within a year ' + a.month_rate + '% of the time' + (a.base_rate != null ? ', ' + (a.month_rate < a.base_rate ? 'less often than' : a.month_rate > a.base_rate ? 'more often than' : 'the same as') + ' the normal ' + a.base_rate + '%' : '') + '.</p></details>' : '');
  }

  /* ---- headlines, movies, and the Alpha & Algorand box ---- */
  function radar() { A.get('/desk.json').then(function (d) { var c = (d.conflict || []).filter(function (x) { return x.title && /^https?:/.test(x.url || ''); }), t = c.map(function (x) { return Date.parse(x.time); }).filter(Boolean);
    c.sort(function (x, y) { return !!y.odds - !!x.odds || (Date.parse(y.time) || 0) - (Date.parse(x.time) || 0); });
    key('radar', t.length ? ago(new Date(Math.max.apply(null, t))) : c.length || 'Quiet', c.length ? 'newest headline' : 'no fresh headlines');
    var hr = [0, 0, 0, 0, 0, 0, 0, 0]; t.forEach(function (x) { var i = Math.floor((Date.now() - x) / 108e5); if (i >= 0 && i < 8) hr[i]++; }); mini('radar', t.length ? spark(hr, '#2cc7f2', 1) : '');      // headlines per 3 hours, newest on the left
    $('p-radar').innerHTML = '<h2 class="ph">Conflict headlines that can move markets</h2>' + (c.length ? '<div class="hl2">' + c.slice(0, 8).map(function (x) { return '<div><a class="hl" href="' + A.url(x.url) + '" target="_blank" rel="noopener">' + E(x.title) + '<span class="mu sm">' + E(x.source) + (Date.parse(x.time) ? ', ' + ago(x.time) : '') + '</span></a>' + (x.odds ? '<p>' + A.odds(x.odds) + '</p>' : '') + '</div>'; }).join('') + '</div>' : '<p class="t2" style="margin:0">No fresh conflict headlines right now.</p>'); }).catch(warn('radar')); }
  function alpha() { A.get('/alpha_pulse.json').then(function (d) { var mo = new Date(d.updated).toLocaleDateString('en-US', { month: 'long', timeZone: 'America/New_York' }), ok = function (x) { return x && x.at && Date.now() / 1000 - x.at < 86400; }, e = d.eco || {}, k = function (n) { return '$' + (n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : (n / 1e3).toFixed(1) + 'K'); };   // a reading over a day old is left out
    $('c-alp').innerHTML = fact('Traded in ' + mo, k(d.month), 'on Alpha Arcade') + fact('Markets open', d.markets_live, 'right now') + (ok(e.token) ? fact('ALPHA token', '$' + e.token.price.toFixed(5), k(e.token.liq) + ' in trading pools') : '') + (ok(d.holders) ? fact('Token holders', d.holders.n.toLocaleString('en-US'), 'wallets') : '');
    var dv = (d.daily || []).slice(-30), mx = Math.max.apply(null, dv.map(function (x) { return x[1]; })), b = dv.filter(function (x) { return x[1] === mx; })[0];
    if (dv.length > 6) $('v-alp').innerHTML = '<p style="margin:4px 0 0"><strong>Alpha Arcade volume, last ' + dv.length + ' days</strong> <span class="t2">Biggest day: ' + k(mx) + ' on ' + fd(b[0], { month: 'short', day: 'numeric' }) + '</span></p><div class="vb" role="img" aria-label="Alpha Arcade volume per day for ' + dv.length + ' days. Biggest: ' + k(mx) + '">' + dv.map(function (x, i) { return '<i' + (x[1] === mx ? ' class="t"' : '') + ' style="height:' + Math.max(2, x[1] / mx * 100).toFixed(1) + '%;animation-delay:' + i * 18 + 'ms" title="' + fd(x[0], { month: 'short', day: 'numeric' }) + ': ' + k(x[1]) + '"></i>'; }).join('') + '</div><div class="vx"><span>' + fd(dv[0][0], { month: 'short', day: 'numeric' }) + '</span><span>Today so far</span></div>'; }).catch(warn('alpha')); }
  function movies() { A.get('/movies.json').then(function (d) { var f = (d.scores || []).filter(function (x) { return Date.parse(x.close) > Date.now() && x.sites; })[0], s = f && (f.sites.kalshi || f.sites.polymarket || f.sites.alpha);
    var up = (d.scores || []).filter(function (x) { return Date.parse(x.close) > Date.now() && x.sites; }).map(function (x) { var q = x.sites.kalshi || x.sites.polymarket || x.sites.alpha; return q && q.mid; }); mini('movies', spark(up, '#2cc7f2', 1));
    if (s) key('movies', s.mid, 'expected, ' + f.film); else key('movies', 'None', 'no open markets'); }).catch(warn('movies')); }
  function all() { war(); radar(); alpha(); movies(); A.get('/gas.json').then(gas).catch(warn('gas')); A.get('/gpu.json').then(function (d) { GPU = d; gpu(); }).catch(warn('gpu')); }
  /* Jan 2, 2027 (owner): Rome, Moscow and Sydney added, and a second line per city: is its stock market open, or its area's conflict score (tap it to open the map). Los Angeles follows the New York market's hours */
  var SPOT = { 'Kyiv': 'ukraine', 'Moscow': 'ukraine', 'Tel Aviv': 'levant', 'Tehran': 'gulf' }, area = function (i) { return HS.filter(function (x) { return x.id === i; })[0]; };
  function say(c) { var h = area(SPOT[c]), x = A.exchange(c === 'Los Angeles' ? 'New York' : c), hm = function (m) { return m < 60 ? m + ' min' : Math.floor(m / 60) + ' h'; };
    if (SPOT[c]) return h ? '<button type="button" data-spot="' + SPOT[c] + '" title="' + E(h.name) + ' conflict score, 0 to 100"><b style="color:' + A.heat(h.score) + '">' + h.score + '</b> ' + A.level(h) + '</button>' : '';
    return !x ? '' : x.open ? '<i class="on"></i>Open, ' + hm(x.left) + ' left' : '<i></i>' + (x.lunch ? 'Lunch, ' + hm(x.inn) : x.inn < 1440 ? 'Opens in ' + hm(x.inn) : 'Stocks closed'); }
  A.clocks($('clk'), [['Los Angeles', 'America/Los_Angeles', -118], ['New York', 'America/New_York', -74], ['London', 'Europe/London', 0], ['Rome', 'Europe/Rome', 12], ['Kyiv', 'Europe/Kyiv', 31], ['Tel Aviv', 'Asia/Jerusalem', 35], ['Moscow', 'Europe/Moscow', 38], ['Tehran', 'Asia/Tehran', 51], ['Hong Kong', 'Asia/Hong_Kong', 114], ['Tokyo', 'Asia/Tokyo', 140], ['Sydney', 'Australia/Sydney', 151]], say);
  $('clk').addEventListener('click', function (e) { var b = e.target.closest('[data-spot]'); if (b && area(b.getAttribute('data-spot'))) { stop(); pick(b.getAttribute('data-spot'), 1); } });
  /* under the clocks: is the US stock market open. The live prices beside it are TradingView's own ticker (intel-hub.html) */
  function tape() { var s = A.stocks(), dur = function (m) { return m < 60 ? m + ' min' : m < 2880 ? Math.floor(m / 60) + ' h' + (m % 60 ? ' ' + m % 60 + ' min' : '') : Math.floor(m / 1440) + ' days'; };
    $('tape').innerHTML = s ? '<span class="tp-m' + (s.open ? ' on' : '') + '"><i></i>US stocks <strong>' + (s.open ? 'open' : 'closed') + '</strong><small>' + (s.open ? 'Close' : 'Open') + ' in ' + dur(s.min) + '</small></span>' : ''; }
  tape(); setInterval(tape, 15000);
  A.ticker($('tick')); all(); setInterval(all, 5 * 60000); A.fresh(30);

  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') $('wr-det').hidden = true; });

  /* ---- old links (#bonds, #gpu-prices, #movies...) open the right place ---- */
  var OLD = { 'conflict-radar': 'radar', trending: 'radar', 'gas-prices': 'gas', gas: 'gas', 'gpu-prices': 'gpu', gpu: 'gpu', bonds: 'bonds', 'bond-market': 'bonds', movies: 'movies' };
  function hash() { var h = location.hash.slice(1).toLowerCase(); if (OLD[h]) tab(OLD[h], 1); else if (h === 'alpha' || h === 'alpha-pulse') { $('k-alp').querySelector('details').open = true; $('k-alp').scrollIntoView({ block: 'start' }); } }
  addEventListener('hashchange', hash); hash();
})();
