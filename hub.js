/* The Intel Hub page (Dec 26, 2026, James's redesign): the big map, the tabs under it (Area brief, Gas, GPUs, Bonds) and the cards on the right.
   Every number comes from the same files as before (warroom, gas, gpu, alpha_pulse, movies, desk). The longer tables still come from
   intel-hub.js, alpha-pulse.js and movies.js: they fill the drop-downs. */
(function () {
  var A = window.AID, E = A.esc, $ = A.$, HS = [], SEL = null, TAB = 'area', GPU = null, CHIP = 'H100';
  var SIG = { flights: 'Military flights', news: 'Conflict news', trends: 'Searches', radar: 'Conflict Radar', markets: 'Market moves', ships: 'Shipping', oil: 'Oil', airspace: 'Airspace', fires: 'Satellite fires', advisory: 'Travel advisories', netout: 'Internet outages', wiki: 'Wikipedia readers', station: 'Planes on station', odds: 'Strike odds' };
  var D = function (n, d) { return '$' + (+n).toFixed(d == null ? 2 : d); }, noon = function (d) { return new Date(d + (d.length === 7 ? '-15' : '') + 'T12:00:00Z'); };
  var fd = function (d, o) { return noon(d).toLocaleDateString('en-US', Object.assign({ timeZone: 'UTC' }, o)); };
  var warn = function (n) { return function (e) { if (window.console) console.warn('Intel Hub: ' + n, e); }; };
  var fact = function (l, v, n) { return '<div class="fx1"><span>' + l + '</span><strong>' + v + '</strong><small>' + n + '</small></div>'; };
  var pair = function (a) { return '<div class="c2">' + a.map(function (x) { return '<div><span class="mu sm">' + x[0] + '</span><strong>' + x[1] + '</strong><span class="t2 sm">' + x[2] + '</span></div>'; }).join('') + '</div>'; };

  /* ---- tabs ---- */
  function tab(t, jump) { TAB = t;
    [].forEach.call(document.querySelectorAll('[data-tab]'), function (b) { b.setAttribute('aria-selected', b.getAttribute('data-tab') === t ? 'true' : 'false'); });
    [].forEach.call(document.querySelectorAll('[data-pane]'), function (p) { p.hidden = p.getAttribute('data-pane') !== t; });
    if (jump) $('panel').scrollIntoView({ block: 'start' });
    try { if (window.gtag) gtag('event', 'intel_hub_tab', { tab: t, where: 'page' }); } catch (e) {} }
  document.addEventListener('click', function (e) { var b = e.target.closest('[data-tab]'), g = e.target.closest('[data-go]'), a = e.target.closest('[data-a]');
    if (b) tab(b.getAttribute('data-tab')); if (g) tab(g.getAttribute('data-go'), 1); if (a) pick(a.getAttribute('data-a'), 1); });

  /* ---- map and area brief ---- */
  /* Dec 26 (James): is money behind the headlines? area_money.json: 48 h price change, dollars traded, and that against the usual pace */
  var MON = null;
  function usd(n) { return n >= 1e6 ? '$' + (n / 1e6).toFixed(1) + 'M' : n >= 1e4 ? '$' + Math.round(n / 1e3) + 'K' : n >= 1e3 ? '$' + (n / 1e3).toFixed(1) + 'K' : '$' + Math.round(n); }
  function vs(p) { return p == null ? '' : p >= 900 ? '10×+ usual' : (p > 0 ? '+' + p : p < 0 ? '−' + -p : '0') + '% vs usual'; }
  function monSum(a) { var p = a.pct, big = a.usd >= 5000, t = !big ? 'Too little trading here to read much into it.' : p == null ? 'No usual pace to compare with yet.' : p >= 50 ? 'Money is moving here, not just headlines.' : p <= -33 ? 'Traders are quieter than usual.' : 'About the usual amount of trading.';
    return '<p class="mu" style="margin:0 0 2px">Money on this area</p><p class="mn-t"><strong>' + usd(a.usd) + '</strong> traded in ' + MON.hours + ' hours</p>' + (big && p != null ? '<p class="mn-p ' + (p >= 50 ? 'nm' : 't2') + '">' + vs(p) + '</p>' : '') + '<p class="t2" style="margin:2px 0 0">' + t + '</p>'; }
  function monTab(r) { return '<table class="mn"><thead><tr><th>Busiest markets</th><th>Price</th><th>48h change</th><th>Traded, ' + MON.hours + 'h</th></tr></thead><tbody>' + r.map(function (x) { var c = x.ch, z = c == null ? null : Math.round(c * 10) / 10;
      return '<tr><th scope="row"><a href="' + A.url(x.url) + '" target="_blank" rel="noopener">' + E(x.title) + '</a><small>' + (A.NM[x.site] || E(x.site)) + (x.opt ? ', ' + E(x.opt) : '') + '</small></th><td>' + (+x.price).toFixed(1) + '¢</td><td class="' + (z == null || Math.abs(z) < .05 ? 'mu' : z > 0 ? 'up' : 'dn') + '">' + (z == null ? '–' : Math.abs(z) < .05 ? 'flat' : (z > 0 ? '+' : '−') + Math.abs(z).toFixed(1) + '¢') + '</td><td>' + (x.usd == null ? '–' : x.usd < 1 ? '<span class="mu">No trades</span>' : usd(x.usd)) + (x.usd >= 1 && x.pct != null ? '<small>' + vs(x.pct) + '</small>' : '') + '</td></tr>'; }).join('') +
      '</tbody></table><p class="mu sm" style="margin:8px 0 0">Traded counts buyers of both sides, so it shows interest. The price change shows which way it leans. “Usual” is the average over the past week.</p>'; }
  function money() { A.get('/area_money.json').then(function (d) { if (d.at && Date.now() / 1000 - d.at < 6 * 3600) { MON = d; if (HS.length) brief(); } }).catch(warn('money')); }

  function pick(id, jump) { SEL = id; A.map($('hm'), HS, SEL, function (x) { pick(x); }); if (TAB !== 'area') tab('area'); brief(); if (jump) $('panel').scrollIntoView({ block: 'start' }); }
  function brief() {
    var h = HS.filter(function (x) { return x.id === SEL; })[0]; if (!h) return;
    var p = Object.keys(h.parts || {}).filter(function (k) { return h.parts[k] > 0 && SIG[k]; }).sort(function (a, b) { return h.parts[b] - h.parts[a]; }).slice(0, 5), c = A.heat(h.score), m = h.markets || {}, mk = (m.alpha || []).slice(0, 2).concat((m.other || []).slice(0, 2)).filter(function (x) { return x.price != null; }).slice(0, 4);
    $('ab').innerHTML = '<div class="ab-h"><strong style="color:' + c + '">' + h.score + '</strong><div><strong>' + E(h.name) + '</strong><span class="t2">' + A.level(h) + '. ' + (p.length ? 'Biggest driver: ' + SIG[p[0]].toLowerCase().replace('conflict radar', 'Conflict Radar').replace('wikipedia', 'Wikipedia') : 'Nothing unusual right now') + '</span></div></div>' +
      '<div class="ab-2"><div><p class="mu" style="margin:0 0 8px">What is driving it</p>' + (p.length ? p.map(function (k) { return '<div class="ab-b"><span>' + SIG[k] + '</span><i><b style="width:' + Math.min(100, h.parts[k]) + '%;background:' + c + '"></b></i><strong>' + h.parts[k] + '</strong></div>'; }).join('') : '<p class="t2" style="margin:0">Every signal is at or below its normal here.</p>') + '</div>' +
      (MON && (MON.areas || {})[h.id] && MON.areas[h.id].rows.length ? '<div>' + monSum(MON.areas[h.id]) + '</div></div>' + monTab(MON.areas[h.id].rows) : '<div><p class="mu" style="margin:0 0 2px">Markets on this area</p>' + (mk.length ? mk.map(function (x) { return '<div class="rw"><span><a href="' + A.url(x.url) + '" target="_blank" rel="noopener">' + E(x.title) + '</a><br><span class="mu sm">' + (A.NM[x.site] || E(x.site)) + '</span></span><strong>' + Math.round(x.price) + '¢</strong></div>'; }).join('') : '<p class="t2" style="margin:0">No busy markets on this area right now.</p>') + '</div></div>');
    $('ab-w').innerHTML = '<ul>' + (h.why || []).map(function (w) { return '<li>' + (/^https?:/.test(w.u || '') ? '<a href="' + A.url(w.u) + '" target="_blank" rel="noopener">' + E(w.t) + '</a>' : E(w.t)) + '</li>'; }).join('') + '</ul><button type="button" class="bs" data-h="' + E(h.id) + '">Every signal, explained</button>';
    $('ab-all').innerHTML = HS.map(function (x) { var d = (x.trend || {}).d1; return '<button type="button" class="ab-r" data-a="' + E(x.id) + '"' + (x.id === SEL ? ' aria-current="true"' : '') + '><strong style="color:' + A.heat(x.score) + '">' + x.score + '</strong><span>' + E(x.name) + '</span><span class="mu">' + (d == null ? 'New area' : d > 0 ? '+' + d : d < 0 ? '−' + -d : 'steady') + '</span></button>'; }).join('');
  }
  function war() { money(); A.get('/warroom.json').then(function (d) { HS = (d.hotspots || []).slice().sort(function (a, b) { return b.score - a.score; }); if (HS.length) { if (!HS.some(function (h) { return h.id === SEL; })) SEL = HS[0].id; A.map($('hm'), HS, SEL, function (x) { pick(x); }); brief(); $('ih-n').textContent = 'All ' + HS.length + ' areas, and how the score works'; }
    if (d.updated) $('ih-u').textContent = 'Updated ' + A.time(d.updated); if (d.bonds) bonds(d.bonds); }).catch(warn('map')); }

  /* ---- gas ---- */
  function gas(g) {
    var s = ((g.eia || {}).series || {}).us || [], aaa = g.aaa || {}, now = aaa.price || (s.length && s[s.length - 1][1]), fc = (g.forecast || []).filter(function (f) { return Date.parse(f.close) > Date.now() && f.mid; }), last = fc[fc.length - 1], ago = ((g.eia || {}).year_ago || {}).us, wk = (g.eia || {}), w1 = wk.now && wk.week_ago ? Math.round((wk.now.us - wk.week_ago.us) * 100) : null;
    $('c-gas').innerHTML = pair([['National average', D(now), aaa.price ? 'per gallon, AAA' : 'per gallon'], last ? ['Traders expect', D(last.mid), 'at the ' + last.name.toLowerCase()] : ['A year ago', D(ago), 'per gallon']]);
    $('c-gas-t').textContent = w1 == null ? '' : w1 === 0 ? 'flat this week' : (w1 > 0 ? '+' : '−') + Math.abs(w1) + '¢ this week';
    if (s.length < 8) return;
    var v = s.map(function (x) { return x[1]; }), n = v.length - 1, hi = Math.max.apply(null, v), lo = Math.min.apply(null, v), ih = v.indexOf(hi), il = v.lastIndexOf(lo), dn = (1 - v[n] / hi) * 100, up = (v[n] / lo - 1) * 100, mo = function (i) { return fd(s[i][0], { month: 'long' }); }, day = function (i) { return fd(s[i][0], { month: 'short', day: 'numeric' }); };
    var line = dn >= 3 && (ih > il || dn >= up) ? 'Gas is down ' + Math.round(dn) + '% from its ' + mo(ih) + ' peak' : up >= 3 ? 'Gas is up ' + Math.round(up) + '% from its ' + mo(il) + ' low' : 'Gas has been steady for six months';
    var mk = [], end = { i: n, t: D(v[n]) + ', ' + day(n), below: v[n] - lo < (hi - lo) * .5 }; if (n - ih > 2) mk.push({ i: ih, t: 'Peak ' + D(hi) + ', ' + day(ih) }); if (n - il > 4 && il > 1 && up >= 3) mk.push({ i: il, t: 'Low ' + D(lo) + ', ' + day(il), below: 1 }); mk.push(end);
    var pad = (hi - lo) * .22, r = g.rbob || {}, pr = g.pressure || {};
    $('p-gas').innerHTML = '<h2 class="ph">' + line + '</h2>' + A.line({ vals: v, lo: lo - pad, hi: hi + pad, h: 210, alt: line + '. Weekly US average, ' + day(0) + ' to ' + day(n), marks: mk, ax: [0, Math.round(n / 3), Math.round(n * 2 / 3), n].map(function (i) { return { i: i, t: day(i) }; }) }) +
      '<h3 class="ps">What traders expect next</h3><div class="f4">' + fc.map(function (f) { return fact(E(f.name), D(f.mid), 'likely ' + D(f.lo) + ' to ' + D(f.hi)); }).join('') + (aaa.price ? fact('Today (AAA)', D(aaa.price), 'national average') : '') + (ago ? fact('A year ago', D(ago), Math.abs(Math.round((v[n] - ago) * 100)) + '¢ ' + (v[n] >= ago ? 'cheaper' : 'more expensive')) : '') + '</div>' + (fc.length ? '' : '<p class="t2" style="margin:12px 0 0">No open gas market to read right now. Traders’ expectations come back when the next one opens.</p>') +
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
    var c = L.filter(function (x) { return x[0] === 'H100' || x[0] === 'B200'; }).slice(0, 2); $('c-gpu').innerHTML = pair(c.map(function (x) { return [x[0], D(x[1][0].mid), x[0] === 'H100' ? 'older workhorse' : 'newer, faster']; }));
  }

  /* ---- bonds ---- */
  function bonds(b) {
    var n = b.now || {}, h = b.hist || {}, y = n.y10; if (y == null) return;
    var sg = function (v) { return (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(2); }, zone = { CALM: 'Calm', WATCH: 'Watch', WARNING: 'Warning', STRESS: 'Stress' }[b.zone] || String(b.zone || '').toLowerCase().replace(/^./, function (c) { return c.toUpperCase(); });
    $('c-bond').innerHTML = pair([['10-year Treasury', y.toFixed(2) + '%', (n.chg30 > 0 ? 'up ' : n.chg30 < 0 ? 'down ' : 'flat, ') + Math.abs(n.chg30 || 0).toFixed(2) + ' in 30 days'], ['10-year minus 2-year', sg(n.curve || 0), n.curve < 0 ? 'below zero: a warning' : 'below zero is a warning']]); $('c-bond-t').textContent = zone;
    var v = (h.v || []).slice(); if (v.length < 200) return; v.push(y);
    var y0 = +h.start.slice(0, 4), m0 = +h.start.slice(5) - 1, I = function (m) { return (+m.slice(0, 4) - y0) * 12 + (+m.slice(5) - 1) - m0; }, N = v.length - 1, top = v.indexOf(Math.max.apply(null, v)), T = function (i) { return y0 + Math.floor((i + m0) / 12); }, lw = v.indexOf(Math.min.apply(null, v.slice(-240)), v.length - 240), a = b.analogs || {}, ax = [];
    for (var yr = Math.ceil((y0 + 3) / 20) * 20 - 10; yr < T(N) - 4; yr += 20) if (yr > y0 + 3) ax.push({ i: I(yr + '-01'), t: String(yr) });
    var line = 'the 10-year yield today is ' + y.toFixed(2) + '%';
    $('p-bond').innerHTML = '<h2 class="ph">' + Math.round((N + 1) / 12 / 10) * 10 + ' years of bond yields: today is ' + y.toFixed(2) + '%</h2>' + A.line({ vals: v, lo: -2, hi: Math.ceil(v[top] + 2), h: 250, line: y, alt: 'US long-term government bond yield since ' + y0 + '; ' + line, bands: (h.rec || []).map(function (r) { return [Math.max(0, I(r[0])), Math.min(N, I(r[1]))]; }),
      marks: [{ i: I('1929-10'), t: '1929 crash', x: 0, below: 1 }, { i: top, t: T(top) + ': ' + v[top].toFixed(1) + '%' }, { i: I('2008-09'), t: '2008 crash', below: 1, x: -100 }, { i: lw, t: T(lw) + ': ' + v[lw].toFixed(1) + '%', below: 1, x: -100 }, { i: N, t: 'Today ' + y.toFixed(2) + '%', c: '#f3cf45' }], ax: ax }) +
      '<p class="mu sm" style="margin:0">Gray bands are recessions. The dashed line is today’s level.</p><h3 class="ps">Bond prices and yields move in opposite directions</h3><div class="bx2"><div><strong>Yields up, bond prices down</strong><p>Usually means a hot economy, or worry about inflation or debt. Mortgages and loans cost more.</p></div><div><strong>Yields down, bond prices up</strong><p>Usually means investors want safety, or expect rate cuts. Borrowing gets cheaper.</p></div></div>' +
      '<p class="t2" style="margin:0"><strong style="color:var(--tx)">Right now:</strong> yields are ' + (Math.abs(n.chg30 || 0) < .05 ? 'about flat over 30 days' : (n.chg30 > 0 ? 'up ' : 'down ') + Math.abs(n.chg30).toFixed(2) + ' points in 30 days') + (b.zone === 'CALM' ? ', a normal pace' : '') + '. A fast jump, or a 10-year yield below the 2-year' + (n.curve < 0 ? ' (true right now)' : '') + ', is the real warning.</p>' +
      (a.n_episodes ? '<details class="dd"><summary>What happened last time yields were here</summary><p class="t2" style="margin:0 0 12px">Yields have been this close to today’s level ' + a.n_episodes + ' times since ' + y0 + '. A recession was under way or came within a year ' + a.month_rate + '% of the time' + (a.base_rate != null ? ', ' + (a.month_rate < a.base_rate ? 'less often than' : a.month_rate > a.base_rate ? 'more often than' : 'the same as') + ' the normal ' + a.base_rate + '%' : '') + '.</p></details>' : '');
  }

  /* ---- cards ---- */
  function radar() { A.get('/desk.json').then(function (d) { var c = (d.conflict || []).filter(function (x) { return x.title && /^https?:/.test(x.url || ''); }), row = function (x) { return '<a class="hl" href="' + A.url(x.url) + '" target="_blank" rel="noopener">' + E(x.title) + ' <span class="mu sm">' + E(x.source) + '</span></a>'; };
    $('c-rad').innerHTML = c.length ? c.slice(0, 2).map(row).join('') : '<p class="t2" style="margin:8px 0">No fresh conflict headlines right now.</p>'; }).catch(warn('radar')); }
  function alpha() { A.get('/alpha_pulse.json').then(function (d) { var mo = new Date(d.updated).toLocaleDateString('en-US', { month: 'long', timeZone: 'America/New_York' });
    $('c-alp').innerHTML = pair([['Traded in ' + mo, '$' + (d.month >= 1e6 ? (d.month / 1e6).toFixed(1) + 'M' : (d.month / 1e3).toFixed(1) + 'K'), 'on Alpha Arcade'], ['Markets open', d.markets_live, 'right now']]); }).catch(warn('alpha')); }
  function movies() { A.get('/movies.json').then(function (d) { var f = (d.scores || []).filter(function (x) { return Date.parse(x.close) > Date.now() && x.sites; }).slice(0, 2);
    $('c-mov').innerHTML = f.length ? pair(f.map(function (x) { var s = x.sites.kalshi || x.sites.polymarket || x.sites.alpha; return [E(x.film), s.mid, 'expected score, settles ' + A.day(x.close)]; })) : '<p class="t2" style="margin:8px 0">No open movie markets right now.</p>'; }).catch(warn('movies')); }
  function all() { war(); radar(); alpha(); movies(); A.get('/gas.json').then(gas).catch(warn('gas')); A.get('/gpu.json').then(function (d) { GPU = d; gpu(); }).catch(warn('gpu')); }
  A.ticker($('tick')); all(); setInterval(all, 5 * 60000); A.fresh(30);

  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') $('wr-det').hidden = true; });

  /* ---- old links (#bonds, #gpu-prices, #movies...) open the right place ---- */
  var OLD = { 'gas-prices': 'gas', gas: 'gas', 'gpu-prices': 'gpu', gpu: 'gpu', bonds: 'bonds', 'bond-market': 'bonds' }, CARD = { 'conflict-radar': 'k-rad', trending: 'k-rad', 'alpha-pulse': 'k-alp', alpha: 'k-alp', movies: 'k-mov' };
  function hash() { var h = location.hash.slice(1).toLowerCase(); if (OLD[h]) tab(OLD[h], 1); else if (CARD[h]) { var k = $(CARD[h]), d = k.querySelector('details'); if (d) d.open = true; k.scrollIntoView({ block: 'start' }); } }
  addEventListener('hashchange', hash); hash();
})();
