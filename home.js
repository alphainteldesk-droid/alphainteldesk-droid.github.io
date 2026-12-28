/* The homepage (Dec 26, 2026, James's redesign). Every number comes from the same JSON files as before.
   The functions in H only build text, so bake.js (run by the 20-minute update) can write the latest numbers into index.html too:
   search engines and slow phones see real numbers, not "Loading". */
(function (root) {
  var A = root.AID, E = A.esc, H = {}, SITES = ['polymarket', 'kalshi', 'alpha'];
  var q = function (g) { if (/_{2,}/.test(g.title) && g.outcome) return E(g.title.replace(/_{2,}/, g.outcome)); return E(g.title.replace(/\s*(by|before|on|in)?\s*\.\.\.\??$/i, function (m, w) { return w ? ' ' + w : ''; })) + (g.outcome && g.outcome !== 'Yes' && g.outcome !== g.title ? (/\.\.\.\??$/.test(g.title) ? ' ' : ': ') + E(g.outcome) : ''); };
  H.q = q;
  var fillable = function (g) { return g.fill && g.fill.usd >= 25; };
  H.top = function (d) { return d.top ? A.best(d.gaps) : null; };   // the update job sets top only when a confirmed gap qualifies (James, Dec 21)
  H.gaps = function (d) {
    var g = H.top(d), n = (d.gaps || []).filter(fillable).length, o = {};
    o['t-gap'] = n ? n + ' live' + (g ? ', top ' + A.c(g.net) : '') : 'Checked every 20 min';
    o['tg-t'] = (g ? 'Confirmed, $100+ to fill. ' : '') + 'Updated ' + A.time(d.updated);
    if (!g) o['tg-m'] = '<p class="t2" style="margin:0 0 14px;font-size:18px">No confirmed gap to show right now. We only list one here after reading the rules on both sites. <a class="ac" href="/gap-scanner.html">See the full scanner</a></p>';
    else {
      var f = g.fill || {}, tk = f.usd && f.buy && f.sell;
      o['tg-m'] = '<div class="tg-m"><div class="tg-q"><strong>' + q(g) + '</strong><span class="up">✓ Rules confirmed' + (g.grade ? ', graded ' + E(g.grade) : '') + '</span>' + (g.check_note ? '<br><small class="mu sm">' + E(g.check_note) + '</small>' : '') + '</div><div class="tg-p">' +
        SITES.map(function (s) { var v = g.prices[s], lo = g.low.site === s, hi = g.high.site === s;
          return '<div><span>' + A.NM[s] + '</span><b' + (lo ? ' class="ac"' : '') + '>' + A.c(v) + '</b><small>' + (v == null ? 'not listed' : lo ? 'cheapest' : hi ? 'highest' : 'in between') + '</small></div>'; }).join('') +
        '</div><div class="tg-g"><strong>' + A.c(g.net) + '</strong> <strong>after fees</strong><br><span class="t2">' + (f.usd ? 'About ' + A.usd(f.usd) + ' fillable at ' + A.c(f.avg != null ? f.avg : f.exec) + ' a share' : 'Nothing to fill at this moment') + '</span></div>' +
        '<div class="tg-b"><a class="bs c" href="/gap-scanner.html#g=' + A.key(g) + (tk ? '&amp;tk=1' : '') + '">View in Gap Scanner</a><button type="button" class="bs sh-b" id="tg-s">Share this gap</button></div></div>';
    }
    var m = (d.gaps || []).filter(function (x) { return x !== g; }).sort(function (a, b) { return ((b.fill || {}).usd || 0) - ((a.fill || {}).usd || 0) || b.net - a.net; }).slice(0, 4);
    o['tg-l'] = m.length ? m.map(function (x) { var u = (x.fill || {}).usd || 0;
      return '<div class="rw"><span><a href="/gap-scanner.html#g=' + A.key(x) + '">' + q(x) + '</a><br><span class="mu sm">' + (u ? A.usd(u) + ' fillable' : 'none to fill now') + ', ' + (x.checked ? 'rules confirmed' : '2nd rules check pending') + '</span></span><strong class="nm">' + A.c(x.net) + '</strong></div>'; }).join('') +
      '<a class="lk" href="/gap-scanner.html">See every gap →</a>' : '<p class="mu" style="margin:0">No other gap passes our filters right now.</p>';
    return o;
  };
  H.track = function (d) { var s = d.summary || {}, a = s.all || {}, o = {}; if (!(a.n >= 10)) return o;
    o['t-dz'] = Math.round(a.pct) + '% paid out so far';
    o.rec = '<strong>' + Math.round(a.pct) + '%</strong> of Danger Zone contracts paid out (' + a.won + ' of ' + a.n + '). After fees: ' + A.after(a.ret) + '.';
    o['rec-b'] = A.bars(s.by_price); return o; };
  H.movers = function (d) { var m = (d.movers || []).filter(function (x) { return !x.crypto; }).sort(function (a, b) { return Math.abs(b.change) - Math.abs(a.change); })[0];
    return m ? { 't-mo': 'Top move ' + (m.change > 0 ? '+' : '−') + Math.abs(m.change).toFixed(1) + '¢' } : {}; };
  H.dzPick = function (rows) {   // two clean grade A contracts with the most trading, then the best one on Alpha Arcade
    var G = 'ABCD', now = Date.now(), ok = (rows || []).filter(function (x) { return x.dz && x.dz.g && Date.parse(x.close) > now && !(x.dz.flip && (x.dz.flip.lvl === 'HIGH' || x.dz.flip.falling)); });
    var a = ok.filter(function (x) { return x.site !== 'alpha' && x.dz.g === 'A' && x.ret >= 5; }).sort(function (x, y) { return y.volume - x.volume; });
    a = a.filter(function (x, i) { return a.findIndex(function (y) { return y.title === x.title; }) === i; });
    var al = (rows || []).filter(function (x) { return x.site === 'alpha' && x.dz && x.dz.g && Date.parse(x.close) > now; }).sort(function (x, y) { return G.indexOf(x.dz.g) - G.indexOf(y.dz.g) || ((y.ex || {}).usd || 0) - ((x.ex || {}).usd || 0); });
    return a.slice(0, al.length ? 2 : 3).concat(al.slice(0, 1)); };
  H.dzKey = function (x) { var t = x.site + '|' + (x.id || x.url) + '|' + x.side, h = 5381; for (var k = 0; k < t.length; k++) h = ((h * 33) ^ t.charCodeAt(k)) >>> 0; return h.toString(36); };
  H.dz = function (d) { var r = H.dzPick(d.rows);
    return !r.length ? {} : { 'dz-r': r.map(function (x) {
      return '<tr><th scope="row"><a href="/expiry-returns.html#c=' + H.dzKey(x) + '">' + (/_{2,}/.test(x.title) ? q(x) : E(x.title)) + '</a>' + (x.outcome && x.outcome !== 'Yes' && !/_{2,}/.test(x.title) ? '<small>on “' + E(x.outcome) + '”</small>' : '') + '<small>' + A.NM[x.site] + ', ' + A.day(x.close) + '. Grade ' + E(x.dz.g) + '</small></th><td>' + E(String(x.side).toUpperCase()) + '</td><td>' + A.c(x.ask) + '</td><td class="up"><strong>+' + x.ret.toFixed(1) + '%</strong></td></tr>'; }).join(''),
      'dz-a': 'See all ' + d.rows.length + ' →' }; };
  H.most = function (d, t, s) { var r = (d[s] || []).slice(0, 3), x = (t[s] || [])[0], o = {};
    o['mt-r'] = r.length ? r.map(function (m) { return '<div class="rw"><span><a href="' + A.url(m.url + (s === 'alpha' && m.url ? (m.url.indexOf('?') < 0 ? '?' : '&') + 'utm_source=alphainteldesk&utm_medium=homepage' : '')) + '" target="_blank" rel="noopener"><strong style="font-weight:600">' + E(m.title.replace(/_{2,}/, m.lead || '…')) + '</strong></a><br><span class="mu sm">' + (m.lead ? E(m.lead) + ' at ' + A.c(m.price) : '') + '</span></span><strong>' + A.vol(s, m.vol24) + '</strong></div>'; }).join('') : '<p class="mu">No trading numbers from this site right now.</p>';
    o['mt-tt'] = x ? '<span>Top trader ' + (s === 'alpha' ? 'all time' : 'this week') + ': <strong style="font-weight:600">' + E(x.name) + '</strong></span><strong class="up">+' + A.usd(x.pnl) + '</strong>' : '<span>See the top traders on all three sites</span>';
    return o; };
  H.board = function (d) { var r = (d.gaps || []).slice().sort(function (a, b) { return ((b.fill || {}).usd || 0) - ((a.fill || {}).usd || 0) || b.net - a.net; }).slice(0, 5);   // plain rows for the first paint of the Gap Scanner
    return { 'gs-b': r.map(function (g) { return '<div class="rw"><span><strong>' + q(g) + '</strong><br><span class="mu sm">' + SITES.filter(function (s) { return g.prices[s] != null; }).map(function (s) { return A.NM[s] + ' ' + A.c(g.prices[s]); }).join(', ') + '. Settles ' + A.day(g.close, 1) + '</span></span><strong class="nm">' + A.c(g.net) + ' after fees</strong></div>'; }).join('') }; };
  H.dzFacts = function (t, x) { var a = ((t || {}).summary || {}).all || {}, s = (t || {}).summary || {}, r = (x && x.rows) || [], nA = r.filter(function (v) { return v.dz && v.dz.g === 'A'; }).length, o = {};
    var f = function (l, v, n) { return '<div class="fx1"><span>' + l + '</span><strong>' + v + '</strong><small>' + n + '</small></div>'; }, ok = a.n >= 10;
    o['dz-f'] = (ok ? f('Paid out', Math.round(a.pct) + '%', a.won + ' of ' + a.n) + f('$1 on each', (a.ret < 0 ? '−' : '+') + Math.abs(a.ret).toFixed(1) + '%', 'after fees') : '') + (r.length ? f('Listed now', r.length, nA + ' graded A') : '');
    if (ok) o['dz-r2'] = '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 20px;margin:12px 0 16px"><strong class="nm" style="font-size:clamp(56px,5vw,72px);line-height:1;letter-spacing:-.04em">' + Math.round(a.pct) + '%</strong><span style="flex:1 1 260px;font-size:18px"><strong>paid out</strong>, ' + a.won + ' of ' + a.n + ' since ' + A.day(s.started + 'T17:00:00Z') + '.<br>$1 on every one would be ' + A.after(a.ret).replace(' per $1', ' per dollar') + ' after fees.</span></div><div style="max-width:640px;margin-bottom:18px">' + A.bars(s.by_price) + '</div>';
    return o; };
  H.dzList = function (d) { var now = Date.now();   // plain rows for the first paint of the Danger Zone
    return { 'dz-l': (d.rows || []).filter(function (x) { return Date.parse(x.close) > now; }).sort(function (a, b) { return Date.parse(a.close) - Date.parse(b.close); }).slice(0, 8).map(function (x) {
      return '<tr><td><span class="m-t">' + E(x.title.replace(/_{2,}/, x.outcome)) + '</span><span class="m-n">You need <b>' + E(x.side.toUpperCase()) + '</b>' + (x.outcome && x.outcome !== 'Yes' ? ' on “' + E(x.outcome) + '”' : '') + '</span><span class="m-s">' + A.NM[x.site] + ', closes ' + A.day(x.close, 1) + '</span></td><td>' + E(x.side.toUpperCase()) + '</td><td><span class="k">Price</span><strong>' + A.c(x.ask) + '</strong></td><td class="ret"><span class="k">If right</span><strong>+' + x.ret.toFixed(1) + '%</strong></td><td>' + (x.dz && x.dz.g ? '<strong>' + E(x.dz.g) + '</strong>' : '') + '</td></tr>'; }).join('') }; };
  H.hub = function (d) { var h = d.hotspots || []; return h.length ? { 't-hub': h.length + ' regions watched' } : {}; };
  /* the heat map's left side: score, trend, top drivers, stories, the market to watch. A teaser for the Intel Hub (James, Dec 27) */
  var SIG = { flights: 'Military flights', news: 'Conflict news', trends: 'Searches', radar: 'Top headlines', markets: 'Market moves', ships: 'Shipping', oil: 'Oil', airspace: 'Airspace', fires: 'Satellite fires', netout: 'Internet outages', wiki: 'Wikipedia readers', station: 'Planes on station', odds: 'Strike odds' };
  H.area = function (h) { var c = A.heat(h.score), P = h.parts || {}, d = (h.trend || {}).d1, k = Object.keys(P).filter(function (x) { return P[x] > 0 && SIG[x]; }).sort(function (a, b) { return P[b] - P[a]; }).slice(0, 3), n = (h.news || {}).day,
      w = (h.why || []).filter(function (x) { return x.k === 'odds'; })[0], m = w && /“(.+)” at ([\d.]+)¢ \((.+)\)/.exec(w.t);
    if (m && +m[2] < 1) m = null;
    return '<strong style="display:block;font-size:20px;line-height:1.3">' + E(h.name) + '</strong><div style="display:flex;flex-wrap:wrap;align-items:baseline;gap:0 10px;color:' + c + '"><strong style="font-size:56px;line-height:1.1">' + h.score + '</strong><strong>' + A.level(h) + '</strong>' + (d ? '<span class="t2">' + (d > 0 ? '▲ ' : '▼ ') + Math.abs(d) + ' in 24 h</span>' : '') + '</div>' +
      '<div class="wy"><p class="wy-h">What’s driving it</p>' + (k.length ? k.map(function (x) { return '<div class="wy-b"><span>' + SIG[x] + '</span><i><b style="width:' + Math.min(100, P[x]) + '%;background:' + c + '"></b></i></div>'; }).join('') : '<p class="t2">Every signal is at or below normal.</p>') +
      (n ? '<p class="wy-n"><strong>' + n + '</strong> ' + (n === 1 ? 'story' : 'stories') + ' about fighting in 24 h</p>' : '') +
      (m ? '<a class="wy-o" href="' + A.url(w.u) + '" target="_blank" rel="noopener"><strong>' + m[2] + '¢</strong><span>' + E(m[1].replace(/\.\.\.\?(?: \([^)]*\))? · (.+)$/, ' $1?')) + '<small>Highest odds here, ' + E(m[3]) + '</small></span></a>' : '') + '</div>'; };
  H.week = function (mw, ds, cal) { var o = {}, c = mw && mw.current, L = { polymarket: 'Polymarket', kalshi: 'Kalshi', alpha: 'Alpha Arcade' };
    if (c) { var now = c.confirmed || c.last_read || c.prices || {}, p0 = c.picked_prices || {}, k = Object.keys(now).filter(function (s) { return now[s] != null; }), k0 = Object.keys(p0).filter(function (s) { return p0[s] != null; });
      var same = k0.length && k0.every(function (s) { return p0[s] === p0[k0[0]]; }), close = new Date(Date.parse(c.close) - 6 * 3600e3);
      o['wk-m'] = '<span class="mu">Market of the Week #' + (c.n || 1) + '</span><h3>' + E(c.title) + (c.outcome && c.outcome !== 'Yes' ? ': ' + E(c.outcome) + '?' : '') + '</h3><p>Picked at ' + (same ? A.c(p0[k0[0]]) : k0.map(function (s) { return A.c(p0[s]) + ' on ' + L[s]; }).join(' and ')) + ' on ' + A.day(c.picked * 1000) + '. Now ' + k.map(function (s) { return A.c(now[s]) + ' on ' + L[s]; }).join(' and ') + '. Closes ' + A.day(close) + '.</p><a class="lk" href="' + (c.slug ? '/motw/' + E(c.slug) + '.html' : '/market-of-the-week.html') + '">See both sides →</a>'; }
    var it = ds && (ds.items || []).slice().sort(function (a, b) { return b.n - a.n; })[0];
    if (it) o['wk-d'] = '<span class="mu">The Dossier No. ' + it.n + '</span><h3>' + E(it.title) + '</h3><p>' + (it.call ? 'Our call: ' + E(it.call) + '.' : E(it.dek)) + '</p><a class="lk" href="/dossier/' + E(it.slug) + '.html">Read the Dossier →</a>';
    var k1 = function (x) { return new Date(x).toLocaleDateString('en-CA', { timeZone: 'America/New_York' }); }, up = cal && (cal.items || []).filter(function (x) { return Date.parse(x.date) > Date.now() && !x.allday; }).sort(function (a, b) { return Date.parse(a.date) - Date.parse(b.date); });
    if (up && up.length) { var days = []; up.forEach(function (x) { var k = k1(x.date); if (days.indexOf(k) < 0) days.push(k); });   // Dec 26 (James): the next four days with something on them, near the top of the page
      o['wk-c'] = days.slice(0, 4).map(function (k) { var day = up.filter(function (x) { return k1(x.date) === k; }), show = day.slice().sort(function (a, b) { return (b.impact || 1) - (a.impact || 1) || Date.parse(a.date) - Date.parse(b.date); }).slice(0, 2).sort(function (a, b) { return Date.parse(a.date) - Date.parse(b.date); });
        return '<div><h3>' + new Date(day[0].date).toLocaleDateString('en-US', { timeZone: 'America/New_York', weekday: 'long', month: 'short', day: 'numeric' }) + '</h3>' + show.map(function (x) { return '<p><span>' + A.time(x.date) + '</span>' + E(x.name.replace(/^Resolves: /, 'Settles: ')) + '</p>'; }).join('') + (day.length > 2 ? '<p class="mu">and ' + (day.length - 2) + ' more</p>' : '') + '</div>'; }).join(''); }
    return o; };
  root.HOME = H;
  if (typeof document === 'undefined' || !document.getElementById('tg')) return;

  /* ---- in the browser ---- */
  var IDS = { 'wk-m': 'market-of-the-week', 'wk-d': 'dossier', 'wk-c': 'cs-g' };
  var put = function (o) { Object.keys(o).forEach(function (k) { var el = A.$(IDS[k] || k); if (el) el.innerHTML = o[k]; }); };
  var no = function (x) { return function (e) { if (window.console) console.warn(x, e); }; };
  /* Dec 27 (James): the neon sign on the photo. Lit = prices under 90 minutes old. Under it, the most urgent things that pass the strict filters, taking turns:
     dz  = the Danger Zone contract closing soonest that is grade A, low flip risk, no warning tags, $100+ to fill
     gap = the gap closing soonest that is grade A, rules confirmed on both sites, $25+ to fill (left out when none passes)
     cal = the biggest calendar event in the next 24 hours
     mt_ = the most traded market of the last 24 hours on each site
     The top line is the site's pulse (James, Dec 27): how long ago each feed was refreshed, one after the other. A feed over 90 minutes old is left out */
  var DS = { at: 0, go: {}, i: 0, p: 0, feed: {}, hold: false }, ds = A.$('ds');
  function left(t) { var m = Math.round((Date.parse(t) - Date.now()) / 60000); return m < 60 ? m + ' min' : m < 1440 ? Math.floor(m / 60) + ' h' + (m < 360 && m % 60 ? ' ' + m % 60 + ' min' : '') : m < 2880 ? '1 day' : Math.floor(m / 1440) + ' days'; }
  function sign() { if (!DS.at) return; var m = A.mins(DS.at), out = m > 90; ds.classList.toggle('out', out);
    A.$('ds-t').textContent = out ? 'Desk is updating' : 'The desk is open';
if (out) { A.$('ds-c').textContent = 'Last price check: ' + (m < 120 ? m + ' min' : Math.round(m / 60) + ' h') + ' ago'; return; }
    var F = [['px', 'Prices on all 3 sites checked'], ['news', 'Headlines updated'], ['heat', 'Conflict map updated'], ['dz', 'Danger Zone updated'], ['mo', 'Odds moves updated'], ['mt', 'Most traded updated']].filter(function (f) { return DS.feed[f[0]] && A.mins(DS.feed[f[0]]) <= 90; }), f = F[DS.p % F.length], n = A.mins(DS.feed[f[0]]);
    A.$('ds-c').innerHTML = '<i></i>' + f[1] + (n < 1 ? ' just now' : ' ' + n + ' min ago'); }
  function pulse(k, d) { if (d && d.updated) DS.feed[k] = d.updated; }
  setInterval(function () { if (!DS.hold) { DS.p++; sign(); } }, 5000);
  /* a price more than 90 minutes old is never shown */
  function turn(step) { var l = ['dz', 'mta', 'gap', 'mtp', 'cal', 'mtk'].filter(function (k) { var x = DS.go[k]; return x && (x.end ? Date.parse(x.end) > Date.now() + 6e4 && (k === 'cal' || A.mins(x.at) <= 90) : A.mins(x.at) <= 150); }); if (step && DS.hold) return; if (step === 1) DS.i++;
    if (!l.length) { ds.classList.remove('now'); A.$('ds-k').textContent = ds.classList.contains('out') ? 'Check both sites for live prices' : 'Fees included'; A.$('ds-g').textContent = 'See the price gaps →'; ds.href = '/gap-scanner.html'; ds.target = ''; return; }
    var x = DS.go[l[DS.i % l.length]]; ds.classList.toggle('now', !!x.end && Date.parse(x.end) - Date.now() < 864e5);
    A.$('ds-k').textContent = x.k + (x.end ? left(x.end) : ''); A.$('ds-g').textContent = x.t + ' →'; ds.href = x.u; ds.target = /^http/.test(x.u) ? '_blank' : ''; ds.rel = 'noopener'; }
  var soon = function (a, b) { return Date.parse(a.close) - Date.parse(b.close); }, txt = function (s) { var e = document.createElement('i'); e.innerHTML = s; return e.textContent; };
  H.signDz = function (d) { return (d.rows || []).filter(function (x) { var z = x.dz || {}; return z.g === 'A' && z.flip && z.flip.lvl === 'LOW' && !z.flip.falling && !(z.watch || []).length && ((x.ex || {}).usd || 0) >= 100 && Date.parse(x.close) > Date.now(); }).sort(soon)[0]; };
  H.signGap = function (d) { return (d.gaps || []).filter(function (g) { return !g.inline && g.grade === 'A' && g.checked && ((g.fill || {}).usd || 0) >= 25 && Date.parse(g.close) > Date.now(); }).sort(soon)[0]; };
  ['mouseenter', 'focus'].forEach(function (e) { ds.addEventListener(e, function () { DS.hold = true; }); }); ['mouseleave', 'blur'].forEach(function (e) { ds.addEventListener(e, function () { DS.hold = false; }); });
  setInterval(function () { turn(1); }, 7000);
  function gaps() { A.get('/gaps.json').then(function (d) { put(H.gaps(d)); DS.at = d.updated; pulse('px', d); var sg = H.signGap(d); DS.go.gap = sg && { k: 'Grade A gap, closes in ', t: A.c(sg.net) + ' after fees: ' + txt(q(sg)), end: sg.close, at: d.updated, u: '/gap-scanner.html#g=' + A.key(sg) }; sign(); turn(); var g = H.top(d), m = A.mins(d.updated), s = A.$('tg-s');
    if (m > 90) A.$('tg-t').innerHTML = '<span class="nm">Prices are ' + Math.round(m / 60) + ' h old: check both sites</span>';
    if (s) s.onclick = function () { window.aidShare('Price gap after est. fees: ' + g.net.toFixed(1) + '¢ on "' + g.title + '" (' + g.outcome + '): ' + g.low.name + ' ' + Math.round(g.low.price) + '¢ vs ' + g.high.name + ' ' + Math.round(g.high.price) + '¢. Check each site\'s rules. via @alphainteldesk', 'https://alphainteldesk.com/gap-scanner.html#g=' + A.key(g), s); };
  }).catch(no('gaps')); }
  gaps(); setInterval(gaps, 5 * 60000);
  function news() { A.get('/desk.json').then(function (d) { pulse('news', d); }).catch(no('headlines')); }
  news(); setInterval(news, 5 * 60000);
  A.get('/track.json').then(function (d) { put(H.track(d)); }).catch(no('track'));
  A.get('/movers.json').then(function (d) { put(H.movers(d)); pulse('mo', d); }).catch(no('movers'));
  function urgent() { A.get('/expiry.json').then(function (d) { put(H.dz(d)); pulse('dz', d); var x = H.signDz(d); DS.go.dz = x && { k: 'Danger Zone grade A, closes in ', t: x.side.toUpperCase() + ' ' + Math.round(x.ask) + '¢: ' + (/_{2,}/.test(x.title) ? txt(q(x)) : x.title) + (x.outcome && x.outcome !== 'Yes' && !/_{2,}/.test(x.title) ? ', ' + x.outcome.toLowerCase() : ''), end: x.close, at: d.updated, u: '/expiry-returns.html#c=' + H.dzKey(x) }; turn(); }).catch(no('expiry')); }
  urgent(); setInterval(urgent, 10 * 60000);
  Promise.all([A.get('/most_traded.json'), A.get('/traders.json').catch(function () { return {}; })]).then(function (r) {
    pulse('mt', r[0]); [['alpha', 'mta'], ['polymarket', 'mtp'], ['kalshi', 'mtk']].forEach(function (z) { var m = (r[0][z[0]] || [])[0]; if (!m || !/^https:/.test(m.url || '')) return;
      DS.go[z[1]] = { k: 'Top on ' + A.NM[z[0]].replace(' Arcade', '') + ' today: ' + A.vol(z[0], m.vol24), t: m.title.replace(/_{2,}/, m.lead || '…'), at: r[0].updated, u: m.url + (z[0] === 'alpha' ? (m.url.indexOf('?') < 0 ? '?' : '&') + 'utm_source=alphainteldesk&utm_medium=homepage' : '') }; });
    var GO = { alpha: 'https://www.alphaarcade.com/?utm_source=alphainteldesk&utm_medium=homepage', polymarket: 'https://polymarket.com/', kalshi: 'https://kalshi.com/' };
    var show = function (s) { put(H.most(r[0], r[1], s)); var a = A.$('mt-go'); a.href = GO[s]; a.textContent = 'Trade on ' + A.NM[s] + ' →';
      [].forEach.call(A.$('mt-t').children, function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-s') === s ? 'true' : 'false'); }); };
    A.$('mt-t').onclick = function (e) { var b = e.target.closest('[data-s]'); if (b) show(b.getAttribute('data-s')); };
    show('alpha');
  }).catch(no('most traded'));
  Promise.all(['/motw.json', '/dossier.json', '/calendar.json'].map(function (f) { return A.get(f).catch(function () { return null; }); })).then(function (r) { put(H.week(r[0], r[1], r[2]));
    var c = r[2] && (r[2].items || []).filter(function (x) { var t = Date.parse(x.date) - Date.now(); return !x.allday && t > 0 && t < 864e5; }).sort(function (a, b) { return (b.impact || 1) - (a.impact || 1) || Date.parse(a.date) - Date.parse(b.date); })[0];
    DS.go.cal = c && { k: 'On the calendar in ', t: c.name, end: c.date, u: '/calendar.html' }; turn(); }).catch(no('week'));
  A.ticker(A.$('tick'));
  var sel = null, picked = 0;      // the box follows the hottest area until someone taps another one
  function map() { A.get('/warroom.json').then(function (d) { var hs = (d.hotspots || []).slice().sort(function (a, b) { return b.score - a.score; }); if (!hs.length) return; pulse('heat', d); put(H.hub(d));
    var draw = function (id) { sel = id; A.map(A.$('hm'), hs.slice(0, 9), sel, function (x) { picked = 1; draw(x); }); A.$('hm-c').innerHTML = H.area(hs.filter(function (h) { return h.id === sel; })[0] || hs[0]); }; draw(picked && hs.slice(0, 9).some(function (x) { return x.id === sel; }) ? sel : hs[0].id); }).catch(no('map')); }
  map(); setInterval(map, 5 * 60000);
  var TZ = [['Los Angeles', 'America/Los_Angeles', -118], ['New York', 'America/New_York', -74], ['London', 'Europe/London', 0], ['Dubai', 'Asia/Dubai', 55], ['Hong Kong', 'Asia/Hong_Kong', 114], ['Tokyo', 'Asia/Tokyo', 140], ['Sydney', 'Australia/Sydney', 151]];
  A.clocks(A.$('clk'), TZ);
  A.fresh(20);
  var OLD = { 'gpu-prices': 1, 'gas-prices': 1, bonds: 1, 'conflict-radar': 1, 'alpha-pulse': 1, movies: 1, trending: 1 }, hh = location.hash.slice(1);   // old homepage links into the Intel Hub tabs keep working
  if (OLD[hh]) location.replace('/intel-hub.html#' + hh);
})(typeof window === 'undefined' ? global : window);
