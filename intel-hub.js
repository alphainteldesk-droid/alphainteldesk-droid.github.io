/* Intel Hub, shared by the homepage and /intel-hub.html (Nov 29, 2026: moved out of index.html). */
(function () {   /* Nov 24 (James): War Room — warroom.json (warroom.py), desk.json, gas.json; refreshes every 5 minutes.
                    Click a dot or a card: the score's ingredients, the evidence (with links) and the markets for that area. */
  var E = function (t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (x) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[x]; }); };
  var COL = { HOT: '#ff3b3b', ELEVATED: '#ff8a3d', ACTIVE: '#ffb347', CALM: '#3fdbe6', EMERGING: '#e8eef5' };
  var SIG = { flights: 'Military flights', news: 'Conflict news', trends: 'Searches', radar: 'Conflict Radar', markets: 'Market moves', ships: 'Shipping', oil: 'Oil', airspace: 'Airspace', fires: 'Satellite fires', advisory: 'Travel advisories', netout: 'Internet outages', wiki: 'Wikipedia readers', station: 'Planes on station' };   // Dec 17: last 4 = confirming signals. Dec 19: + planes on station
  var SITE = { alpha: 'ALPHA', polymarket: 'POLY', kalshi: 'KALSHI' };
  var X = function (lon) { return (lon + 180) / 360 * 1000; }, Y = function (lat) { return (80 - lat) / 138 * 383; };
  var box = document.getElementById('warroom'); if (!box) return;
  function align() {   // James: exactly as wide as the scanners box below it, same left edge (CSS calc is the fallback)
    var g = document.querySelector('.gbw'), dw = box.parentNode;
    var bk = document.getElementById('brk');   // Nov 25 (James): LATEST line matches the hub's width, sitting right on top of it
    if (!g || innerWidth <= 760) { box.classList.remove('joined'); box.style.left = box.style.width = ''; if (bk) { bk.classList.remove('hubw'); bk.style.width = bk.style.marginLeft = ''; }
      var wb0 = document.getElementById('wire-bar'); if (wb0) wb0.style.width = wb0.style.marginLeft = wb0.style.maxWidth = '';
      var sd0 = document.getElementById('brk-side'); if (sd0) sd0.hidden = true; return; }
    var r = g.getBoundingClientRect(), d = dw.getBoundingClientRect();
    if (r.width) { box.style.left = (r.left - d.left) + 'px'; box.style.width = r.width + 'px';
      if (bk) { var pb = bk.parentNode.getBoundingClientRect(); bk.classList.add('hubw'); bk.style.marginLeft = (r.left - pb.left) + 'px'; bk.style.width = r.width + 'px'; } }
    var sd = document.getElementById('brk-side'), c2s = document.querySelector('.split > :last-child');   // Nov 25: DESK IS OPEN sign beside the LATEST line
    box.classList.toggle('joined', !!(bk && bk.classList.contains('hubw') && !bk.hidden));   // Dec 20 (James): LATEST + hub = one frame
    if (sd && bk && c2s) { var w2 = d.right - r.right;   /* to the photo's right edge, so the whole top of the photo is covered */ sd.hidden = bk.hidden || w2 < 120; sd.style.width = w2 + 'px'; }
    var wb = document.getElementById('wire-bar'), c1 = document.querySelector('.split > :first-child'), c2 = document.querySelector('.split > :last-child');
    if (wb && c1 && c2) { var a1 = c1.getBoundingClientRect(), a2 = c2.getBoundingClientRect(), pw = wb.parentNode.getBoundingClientRect();
      if (a2.right > a1.left) { wb.style.marginLeft = (a1.left - pw.left) + 'px'; wb.style.width = (a2.right - a1.left) + 'px'; wb.style.maxWidth = 'none'; } }
  }
  addEventListener('resize', align); addEventListener('load', align); setTimeout(align, 0);
  var bkw = document.getElementById('brk'); if (bkw && window.MutationObserver) new MutationObserver(align).observe(bkw, { attributes: true, attributeFilter: ['hidden'] });
  var W = null, ALL = [];
  var PAGE = document.body.classList.contains('ih-page');   // Nov 29 (James): /intel-hub.html shows every tab at once
  function track(w) {   /* Nov 29 (James): count which tabs people open (Google Analytics + GoatCounter), so we can see what's used */
    var where = PAGE ? 'page' : 'home';
    try { if (window.gtag) gtag('event', 'intel_hub_tab', { tab: w, where: where }); } catch (err) {}
    try { if (window.goatcounter && goatcounter.count) goatcounter.count({ path: 'intel-hub-' + where + '-' + w, title: 'Intel Hub tab: ' + w, event: true }); } catch (err) {}
  }
  box.querySelector('.wr-tabs').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    [].forEach.call(box.querySelectorAll('.wr-tabs button'), function (x) { x.classList.toggle('on', x === b); });
    if (e.isTrusted) track(b.getAttribute('data-w'));
    if (PAGE) {   // on the full page the tabs are a jump menu
      var pw = b.getAttribute('data-w'), pn = pw === 'map' ? document.getElementById('heat-map') : document.querySelector('.wr-pane[data-w="' + pw + '"]');   // Dec 17: boxes can sit outside the hub
      if (pn) pn.scrollIntoView({ behavior: e.isTrusted ? 'smooth' : 'auto', block: 'start' });
      return;
    }
    [].forEach.call(box.querySelectorAll('.wr-pane'), function (x) { x.classList.toggle('on', x.getAttribute('data-w') === b.getAttribute('data-w')); });
  });
  var HASH = { 'gpu-prices': 'gpu', 'gpu': 'gpu', 'gas-prices': 'fuel', 'gas': 'fuel', 'shipping-traffic': 'ship', 'shipping': 'ship', 'war-room': 'map', 'situation-room': 'map', 'intel-hub': 'map',
              'heat-map': 'map', 'conflict-radar': 'news', 'trending': PAGE ? 'news' : 'trend', 'week-in-history': PAGE ? 'map' : 'hist', 'bonds': 'bond', 'bond-market': 'bond' };
  function fromHash() {
    var w = HASH[(location.hash || '').slice(1).toLowerCase()]; if (!w) return;
    var b = box.querySelector('.wr-tabs button[data-w="' + w + '"]'); if (b) b.click();
    if (!PAGE) box.scrollIntoView({ block: 'center' });
  }
  addEventListener('hashchange', fromHash); setTimeout(fromHash, 300);
  var when = function (d) { return d === 0 ? 'today' : d > 0 ? 'in ' + d + ' day' + (d > 1 ? 's' : '') : -d + ' day' + (d < -1 ? 's' : '') + ' ago'; };
  var lk = function (u, t) { return u ? '<a href="' + E(u) + '" target="_blank" rel="noopener">' + t + '</a>' : t; };
  function chips(h) {
    var p = h.parts || {};
    return Object.keys(SIG).filter(function (k) { return p[k] != null; }).map(function (k) { return SIG[k] + ' <b>' + p[k] + '</b>'; }).join(' &middot; ') + ' <small>(each out of 100)</small>';
  }
  /* Nov 29 (James): which way each area is moving (warroom.py saves the score every run): arrow + 24 h change, 7-day line */
  function trTag(h) {
    var t = h.trend || {}, d = t.d1;
    if (d == null) return '';
    if (Math.abs(d) < 3) return '<span class="wr-tr fl" title="Change in the last 24 hours">&#9654; steady</span>';
    return '<span class="wr-tr ' + (d > 0 ? 'up' : 'dn') + '" title="Change in the last 24 hours">' + (d > 0 ? '&uarr; +' : '&darr; &minus;') + Math.abs(d) + ' 24h</span>';   // Dec 17 (James): plain arrow + sign
  }
  function trLine(h, wd, ht) {
    var sp = ((h.trend || {}).spark || []).concat([h.score]); if (sp.length < 2) return '';
    wd = wd || 120; ht = ht || 26;
    var pts = sp.map(function (v, i) { return (i / (sp.length - 1) * (wd - 4) + 2).toFixed(1) + ',' + (ht - 2 - v / 100 * (ht - 4)).toFixed(1); }).join(' ');
    return '<svg class="wr-trl" viewBox="0 0 ' + wd + ' ' + ht + '" preserveAspectRatio="none" aria-hidden="true"><polyline fill="none" stroke="' + (COL[h.level] || COL.CALM) + '" stroke-width="2" points="' + pts + '"/></svg>';
  }
  /* Nov 29 (James): ON THE GROUND. Recent local-press reports of conflict events in this area, from GDELT's files: where,
     what kind of event, which outlet, how long ago. Local-language papers are machine-translated by GDELT; state-run
     outlets are labelled. Context next to the score, not a verdict on any outlet. */
  function localHTML(h) {
    var L = h.local || []; if (!L.length) return '';
    var ago = function (t) { var m = Math.max(1, Math.round((Date.now() / 1000 - t) / 60)); return m < 60 ? m + ' min ago' : m < 1440 ? Math.round(m / 60) + ' h ago' : Math.round(m / 1440) + ' d ago'; };
    return '<p class="lb">ON THE GROUND: LOCAL PRESS, LAST 36 HOURS</p>' + L.map(function (x) {
      return '<a class="wr-lp" href="' + E(x.u) + '" target="_blank" rel="noopener nofollow"><b>' + E(x.w) + '</b><span>' + E(x.p || 'In the area') + '</span>' +
        '<small>' + E(x.d) + (x.tr ? ' &middot; local language' : '') + (x.st ? ' &middot; <i class="wr-sm">STATE MEDIA</i>' : '') + ' &middot; ' + ago(x.t) + '</small></a>'; }).join('') +
      '<p class="gx-n">Reports from outlets based in the region, including local-language papers machine-translated by GDELT. Closer to events, but check them against other sources; state-run outlets are labelled.</p>';
  }
  function detail(id) {
    var h = ALL.filter(function (x) { return x.id === id; })[0], d = document.getElementById('wr-det'); if (!h) return;
    var c = COL[h.level] || COL.CALM, p = h.parts || {}, L = h.lift || {};
    /* Dec 1 (James): bars are 0-100 ratings, not counts. Show the real count under the name so "70" isn't read as 70 planes */
    var f = h.flights || {}, nw = h.news || {}, RAW = {
      flights: f.n != null ? f.n + ' plane' + (f.n === 1 ? '' : 's') + ' now' : '',
      news: nw.day != null ? Number(nw.day).toLocaleString('en-US') + ' events today' : '',
      airspace: h.sky ? h.sky.n + ' plane' + (h.sky.n === 1 ? '' : 's') + ' over ' + h.sky.name + ' now' + (h.sky.normal != null ? ' (normally ~' + h.sky.normal + ')' : '') : '' };
    /* Dec 1 (James): one plain-English line under every bar: what it measures, for THIS area */
    var nr = nw.day != null && nw.normal ? (nw.day + 5) / (nw.normal + 5) : null, ow = h.oil_w, ch = (h.choke || []).map(function (x) { return 'the ' + x; }).join(' and ') || 'the nearby shipping lanes';
    var EX = {
      flights: 'Military planes broadcasting their position over this area (2 open flight-tracking feeds, adsb.lol and adsb.fi), compared with what is normal here at this time of day. Planes with transponders off are not seen.',
      news: 'Conflict events (fighting, attacks, protests, threats) that news outlets worldwide reported in this area in the last 24 hours, counted by the GDELT Project. One article can log several events, so this is not a count of stories.' +
        (nr != null ? ' Today: ' + (nr >= 1.3 ? nr.toFixed(1) + '× a normal day here.' : nr > 0.77 ? 'about a normal day here.' : 'below a normal day here.') : ''),
      trends: 'Google trending searches in the countries involved (plus the US and UK) that are about conflict in this area. People searching is often an early sign something is happening.',
      radar: 'How many of our latest Conflict Radar headlines are about this area' + (h.radar_n != null ? ' (' + h.radar_n + ' now)' : '') + ', compared with how many it usually gets.',
      markets: 'The biggest price move toward conflict in the last 24 hours on a prediction market about this area (a war market rising, or a ceasefire, talks or prisoner-exchange market falling). Moves toward calm are shown but add no heat. Traders often react before the news does.',
      airspace: 'How far the number of planes (airliners included) over ' + (h.sky ? h.sky.name : 'this country') + ' is below normal for this time of day (open ADS-B data). Airlines leave a sky before strikes, so an emptying sky is a warning sign.' +
        (h.sky && h.sky.learning ? ' New: still learning what normal looks like, so it is shown but not counted in the score yet.' : ''),
      ships: 'How far ship traffic through ' + ch + ' is below its normal level (IMF PortWatch). Ships staying away is a sign of danger.',
      fires: 'Fires and heat flashes seen by NASA satellites in this area in the last 24 hours, against its normal. Strikes and burning depots show up as heat; gas flares and farm fires are there every day, so only a jump counts. Adds heat only when it is clearly up.',
      advisory: 'The US State Department raising its travel advisory for a country here in the last week, or pulling embassy staff out. Adds heat only when it happens; a long-standing Level 4 adds nothing.',
      netout: 'Internet outages in the area\u2019s countries in the last 24 hours (IODA, Georgia Tech), against normal. Shutdowns often come right before a crackdown or an offensive. Adds heat only when clearly up.',
      station: 'Tankers, spy planes, AWACS and big drones holding near this area for 40 minutes or more (open ADS-B data), against its normal. Planes that stay on station fly refuelling and surveillance orbits, often the set-up for strikes; one passing through doesn\u2019t count. Adds heat only when clearly up.',
      wiki: 'How many people read Wikipedia\u2019s main articles on this area yesterday, against the 4 weeks before. A crowd rushing to read up is a sign something is happening. Adds heat only when clearly up.',
      oil: 'How much the oil price rose today. ' + (ow >= 1 ? 'Counts in full here: this area matters for oil supply.' : ow ? 'Counts ' + Math.round(ow * 100) + '% here: this area has some effect on oil supply.' : '') + ' A fall counts as calm.' };
    var ex = function (k) { return EX[k] ? '<div class="wr-bx">' + E(EX[k]) + '</div>' : ''; };
    var bars = Object.keys(SIG).filter(function (k) { return p[k] != null; }).map(function (k) {
      return '<div class="wr-bar"><span>' + SIG[k] + (RAW[k] ? '<small>' + RAW[k] + '</small>' : '') + '</span><i><b style="width:' + p[k] + '%"></b></i><em>' + p[k] + '<small>/100</small></em></div>' + ex(k); }).join('') +
      (L.fear ? '<div class="wr-bar"><span>Fear gauge lift</span><i><b style="width:' + L.fear * 8 + '%;background:#ff8a8a"></b></i><em>+' + L.fear + '</em></div>' +
        '<div class="wr-bx">World-wide market nerves: the VIX stock-market fear index, gold and gasoline prices. It adds a few points only to areas already showing activity; it never creates heat on its own.</div>' : '') +
      (L.date ? '<div class="wr-bar"><span>Key date lift</span><i><b style="width:' + L.date * 10 + '%;background:#d4b06a"></b></i><em>+' + L.date + '</em></div>' +
        '<div class="wr-bx">An anniversary or scheduled event tied to this area within the next week. Like the fear gauge, it only adds to areas already showing activity.</div>' : '');
    var ev = (h.why || []).map(function (w) { return '<li>' + lk(w.u, E(w.t)) + '</li>'; }).join('');
    var m = h.markets || {}, rows = Array.isArray(m) ? m : (m.alpha || []).concat(m.other || []);
    var mk = rows.slice(0, 6).map(function (r) {
      var pr = r.price != null ? Math.round(r.price) + '&cent;' : '', mv = r.move ? ' <small class="' + (r.move > 0 ? 'up' : 'dn') + '">' + (r.move > 0 ? '+' : '') + Math.round(r.move) + '&cent; 24h</small>' : '';
      return '<a class="wr-mk" href="' + E(r.url) + '" target="_blank" rel="noopener"><span class="s ' + r.site + '">' + SITE[r.site] + '</span><b>' + E(r.title) + '</b><em>' + pr + mv + '</em></a>'; }).join('');
    d.innerHTML = '<button class="wr-x" aria-label="Close">&times;</button><div class="wr-dh"><b style="background:' + c + '">' + h.score + '</b><div><div class="wr-n">' + E(h.name) +
      ' <span style="color:' + c + '">' + h.level + '</span></div><div class="wr-w">' + (h.level === 'EMERGING' ? 'New dot: two or more signals are pointing here.' : 'Score out of 100, from the signals below.') + '</div></div></div>' +
      ((h.trend || {}).spark && h.trend.spark.length ? '<p class="lb">LAST 7 DAYS (DAILY AVERAGE, THEN NOW)</p><div class="wr-trd">' + trLine(h, 300, 40) + '<span>' +
        (h.trend.h6 != null ? '6h: <b>' + (h.trend.h6 > 0 ? '+' : '') + h.trend.h6 + '</b> &middot; ' : '') + (h.trend.d1 != null ? '24h: <b>' + (h.trend.d1 > 0 ? '+' : '') + h.trend.d1 + '</b>' : '') + (h.trend.d7 != null ? ' &middot; 7 days: <b>' + (h.trend.d7 > 0 ? '+' : '') + h.trend.d7 + '</b>' : '') + '</span></div>' : '') +
      '<p class="lb">WHAT GOES INTO THE SCORE</p><p class="wr-w" style="text-align:center">Each bar rates one signal from 0 to 100 by how unusual it is for this area. They are ratings, not counts.</p>' + bars + (ev ? '<p class="lb">THE EVIDENCE</p><ul class="wr-ev">' + ev + '</ul>' : '') +
      '<p class="lb">MARKETS ON THIS AREA</p>' + (mk || '<p class="wr-w">No open markets matched yet.</p>') + localHTML(h) +
      (h.context ? '<p class="lb">CONTEXT (NOT IN THE SCORE)</p><p class="wr-w"><a href="' + E(h.context.url) + '" target="_blank" rel="noopener">' + E(h.context.name) + ': daily assessments &rarr;</a></p>' : '');   /* Dec 19 (James) */
    d.hidden = false; d.scrollTop = 0;
  }
  box.addEventListener('click', function (e) {
    if (e.target.closest('.wr-x')) { document.getElementById('wr-det').hidden = true; return; }
    var t = e.target.closest('[data-h]'); if (t && !e.target.closest('a')) detail(t.getAttribute('data-h'));
  });
  function draw(w) {
    W = w; ALL = (w.hotspots || []).concat(w.emerging || []);
    var hs = ALL.slice().sort(function (a, b) { return a.score - b.score; });   // hottest drawn last (on top)
    var TOP3 = ALL.slice().sort(function (a, b) { return b.score - a.score; }).slice(0, 3).map(function (h) { return h.id; });   // the 3 cards always get a number on the map
    /* Dec 22 (James): area names on the homepage map. [short name, side of the dot (r/l/t/b), nudge down], so the Middle East labels don't touch */
    var NM = { ukraine:['Ukraine & Russia','r',0], korea:['Korea','t',0], levant:['Israel & Gaza','l',0], caribbean:['Venezuela','r',0], gulf:['Iran & Gulf','r',14], taiwan:['Taiwan','b',0], southasia:['India & Pakistan','r',-3], redsea:['Red Sea & Yemen','r',3] };
    var lab = function (h, x, y, em) {
      var n = NM[h.id] || [h.name, x > 760 ? 'l' : 'r', 0], g = 9 + h.score * .12, s = n[1];
      return '<text class="wr-lab" x="' + (s === 'r' ? x + g : s === 'l' ? x - g : x).toFixed(0) + '" y="' + (s === 't' ? y - g - 3 : s === 'b' ? y + g + 12 : y + 5 + n[2]).toFixed(0) + '" text-anchor="' + (s === 'r' ? 'start' : s === 'l' ? 'end' : 'middle') + '">' +
        (em ? 'NEW ' : '') + '<tspan fill="' + (em ? '#e8eef5' : COL[h.level] || COL.CALM) + '">' + h.score + '</tspan><tspan class="wr-nm"> ' + E(n[0]) + '</tspan></text>';
    };
    if (!PAGE) {   /* phones: the names don't fit on the map, so they sit under it as circles */
      var key = document.getElementById('wr-key');
      if (!key) { key = document.createElement('div'); key.id = 'wr-key'; document.getElementById('wr-top').insertAdjacentElement('beforebegin', key); }
      key.innerHTML = hs.slice().reverse().map(function (h) { return '<button data-h="' + E(h.id) + '"><b style="background:' + (COL[h.level] || '#e8eef5') + '">' + h.score + '</b>' + E((NM[h.id] || [h.name])[0]) + '</button>'; }).join('');
    }
    document.getElementById('wr-dots').innerHTML = hs.map(function (h) {
      var c = COL[h.level] || COL.CALM, x = X(h.lon).toFixed(0), y = Y(h.lat).toFixed(0), em = h.level === 'EMERGING';
      return '<g class="wr-dot" data-h="' + E(h.id) + '" tabindex="0" role="button"><title>' + E(h.name + ': ' + h.score + '/100 ' + h.level + ' (click for details)') + '</title>' +
        '<circle cx="' + x + '" cy="' + y + '" r="' + (9 + h.score * .5).toFixed(0) + '" fill="' + c + '" opacity=".22" class="wr-pulse"/>' +
        '<circle cx="' + x + '" cy="' + y + '" r="' + (3.5 + h.score * .12).toFixed(1) + '" fill="' + (em ? '#071522' : c) + '"' + (em ? ' stroke="#e8eef5" stroke-width="2.5"' : '') + '/>' +
        '<circle cx="' + x + '" cy="' + y + '" r="16" fill="transparent"/>' +
        lab(h, +x, +y, em) + '</g>';
    }).join('');
    var top = ALL.slice().sort(function (a, b) { return b.score - a.score; }).slice(0, 3);
    var lastAt = [-99, -99];   // stack a label one row up when two scores sit close together
    document.getElementById('wr-sc-b').innerHTML = top.slice().sort(function (a, b) { return a.score - b.score; }).map(function (h) {   // where the 3 hottest sit on the 0-100 scale
      var r = h.score - lastAt[0] >= 14 ? 0 : h.score - lastAt[1] >= 14 ? 1 : 0; lastAt[r] = h.score;
      return '<i style="left:' + Math.min(100, h.score) + '%;--r:' + r + '" title="' + E(h.name + ': ' + h.score) + '"><em>' + E(h.name.replace(/^the\s+/i, '').split(/,| &/)[0]) + ' ' + h.score + '</em></i>'; }).join('');
    document.getElementById('wr-top').innerHTML = top.map(function (h) {
      var c = COL[h.level] || COL.CALM;
      return '<div class="wr-r" data-h="' + E(h.id) + '" role="button" tabindex="0"><b style="background:' + c + '">' + h.score + '</b><div style="min-width:0"><div class="wr-n">' + E(h.name) +
        ' <span style="color:' + c + '">' + h.level + '</span> ' + trTag(h) + '</div><div class="wr-w">' + ((h.why || [])[0] ? E(h.why[0].t) : 'Quiet so far') + '</div>' +
        '<div class="wr-c">' + chips(h) + '</div></div></div>';
    }).join('');
    if (PAGE) {   /* Nov 29 (James): the full page lists every watched area, hottest first, with its 24 h change and 7-day line */
      var al = document.getElementById('wr-all');
      if (!al) { al = document.createElement('div'); al.id = 'wr-all'; al.className = 'wr-all'; document.getElementById('wr-top').insertAdjacentElement('afterend', al); }
      al.innerHTML = '<p class="lb">EVERY AREA WE WATCH</p>' + ALL.slice().sort(function (a, b) { return b.score - a.score; }).map(function (h) {
        var c = COL[h.level] || COL.CALM;
        return '<div class="wr-ar" data-h="' + E(h.id) + '" role="button" tabindex="0"><b style="color:' + c + '">' + h.score + '</b><span>' + E(h.name) + ' <i style="color:' + c + '">' + h.level + '</i></span>' +
          trLine(h) + '<em>' + (trTag(h) || '<span class="wr-tr fl">new</span>') + '</em></div>'; }).join('');
    }
    var g = [], m = w.macro || {}, ch = (w.chokepoints || {})['Strait of Hormuz'], hm = (w.hormuz_markets || [])[0], tw = w.this_week || [];
    if (m.fear != null) g.push('<div class="wr-g"><span>FEAR GAUGE ' + m.fear + '/100</span>' +
      [m.vix && m.vix.price ? 'VIX ' + (+m.vix.price).toFixed(1) : '', m.gold && m.gold.change != null ? 'Gold ' + (m.gold.change > 0 ? '+' : '') + m.gold.change.toFixed(1) + '%' : '',
       m.oil && m.oil.change != null ? 'Oil ' + (m.oil.change > 0 ? '+' : '') + m.oil.change.toFixed(1) + '%' : ''].filter(Boolean).join(' &middot; ') +
      '<i style="width:' + m.fear + '%"></i></div>');
    if (ch) { var tgt = (hm && hm.target) || 60;
      g.push('<div class="wr-g"><span>STRAIT OF HORMUZ SHIPPING</span>' + lk(hm && hm.url, ch.ma7 + ' ships/day (7-day avg) vs ' + tgt + ' the Alpha market needs') +
        '<i style="width:' + Math.min(100, ch.ma7 / tgt * 100).toFixed(1) + '%;background:#ff5c5c"></i></div>'); }
    var near = [];
    (w.hotspots || []).forEach(function (h) { (h.dates || []).forEach(function (d) { if (d.kind !== 'scheduled') near.push({ days: d.days, what: d.what }); }); });
    tw.forEach(function (x) { if (!x.hotspot) near.push({ days: x.days, what: x.what + ' (' + x.year + ')' }); });
    near.sort(function (a, b) { return Math.abs(a.days) - Math.abs(b.days); });
    if (near.length) g.push('<div class="wr-g"><span>THIS WEEK IN HISTORY</span>' + near.slice(0, PAGE ? 2 : 3).map(function (x) { return E(x.what.replace(/^Anniversary: /, '')) + ', ' + when(x.days); }).join(' &middot; ') + '</div>');
    SHIP(); fuelDraw();
    var hist = near.map(function (x) { return '<div class="wr-li"><span class="rg h">' + (x.days === 0 ? 'TODAY' : x.days > 0 ? 'IN ' + x.days + 'D' : -x.days + 'D AGO') + '</span>' + E(x.what) + '</div>'; });
    var tq = document.getElementById('wr-twh');   /* Dec 3 (James): homepage heat map shows this week in history (BONDS took its tab) */
    if (tq) tq.innerHTML = near.length ? '<b>THIS WEEK IN HISTORY</b>' + near.slice(0, 3).map(function (x) {
      return '<span><i>' + (x.days === 0 ? 'TODAY' : x.days > 0 ? 'IN ' + x.days + 'D' : -x.days + 'D AGO') + '</i>' + E(x.what.replace(/^Anniversary: /, '')) + '</span>'; }).join('') : '';
    var wh = document.getElementById('wr-hist');   /* Dec 3 (James): homepage has BONDS in this tab slot; week in history shows on the heat map */
    if (wh) wh.innerHTML = hist.length ? hist.join('') + '<div class="wr-li"><small>Anniversaries and past shocks near today. They add a little heat only to a region that is already active. Full list on the calendar under HISTORY.</small></div>'
      : '<div class="wr-li"><small>No anniversaries or past shocks this week.</small></div>';
    document.getElementById('wr-upd').textContent = w.updated ? 'UPDATED ' + new Date(w.updated).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : '';
    var cal = (w.hotspots || []).some(function (h) { return (h.calibrating || []).length; }),
        bd = Math.min.apply(null, (w.hotspots || []).map(function (h) { return h.baseline_days == null ? 99 : h.baseline_days; }).concat([99]));   // Nov 27 (James)
    document.getElementById('wr-ft').innerHTML = (cal || bd < 14 ? '<b style="color:#ffb347">Calibrating:</b> each region is scored against its own normal' + (bd < 14 ? ' (day ' + bd + ' of 14)' : '') + '. ' : '') +
      'ELEVATED needs 2 signals well above normal, HOT needs 3. ' +
      'Click a dot for its evidence and markets. White dots = new places where 2+ signals agree.' + (w.updated ? ' Updated ' + new Date(w.updated).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) + '.' : '') + ' Not financial advice.';
  }
  function feeds(d) {
    var cf = (d.conflict || []).slice(0, 10), tr = (d.trends || []).slice(0, 10);
    document.getElementById('wr-news').innerHTML = cf.length ? cf.map(function (x) {
      return '<a class="wr-li" href="' + E(x.url) + '" target="_blank" rel="noopener"><span class="rg">' + E((x.region || 'WORLD').replace(/[^A-Z]/g, '')) + '</span>' + E(x.title) + '<small>' + E(x.source || '') + '</small></a>'; }).join('')
      + '<a class="wr-li" href="/conflict-radar.html"><small>OPEN CONFLICT RADAR &rarr;</small></a>' : '<div class="wr-li"><small>Loading headlines&hellip;</small></div>';
    var seen = {};
    document.getElementById('wr-trend').innerHTML = tr.filter(function (x) { var k = (x.title || '').toLowerCase(); if (!k || seen[k]) return false; return seen[k] = 1; }).map(function (x) {
      return '<a class="wr-li" href="https://trends.google.com/trending?geo=' + (x.geo === 'UK' ? 'GB' : 'US') + '" target="_blank" rel="noopener"><span class="rg c">' + (x.geo === 'UK' ? 'UK' : 'US') + '</span>' + E(x.title) + '</a>'; }).join('')
      || '<div class="wr-li"><small>Loading trends&hellip;</small></div>';
  }
  var REG = null, RN = { east: 'East Coast', midwest: 'Midwest', gulf: 'Gulf Coast', rockies: 'Rockies', west: 'West Coast' };
  var LAB = { east: [560, 175], midwest: [440, 120], gulf: [395, 285], rockies: [220, 120], west: [85, 170] };
  var G = null, SHIPHTML = '';
  var WHY = { 'Strait of Hormuz': 'About a fifth of the world\'s oil', 'Bab el-Mandeb Strait': 'Red Sea gateway to Suez',
             'Suez Canal': 'Europe&ndash;Asia shortcut', 'Panama Canal': 'Atlantic&ndash;Pacific link' };
  function SHIP() {   // Nov 24 (James): shipping chokepoints. Nov 28 (James): explainer on top, cleaner cards, markets on all three sites
    var ch = (W && W.chokepoints) || {}, hm = (W && W.hormuz_markets || [])[0], sm = (W && W.ship_markets) || [], ks = Object.keys(ch);
    if (!ks.length) { SHIPHTML = ''; return; }
    var fd = function (d) { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }); };
    var last = ks.map(function (k) { return ch[k].latest; }).sort()[0], ex = ch[ks[0]];
    var nd = new Date(last + 'T12:00:00Z'); nd.setUTCDate(nd.getUTCDate() + 9); var nxt = fd(nd.toISOString().slice(0, 10));   /* Dec 22 (James): say when the next IMF batch is due */
    var intro = '<details class="ih-ex"><summary>WHAT YOU\'RE LOOKING AT</summary><p class="gp-x">Ships passing through the four sea lanes that matter most for oil and world trade, counted by the IMF from ship-tracking signals (PortWatch). ' +
      '<b>The big number</b> is the average number of ships a day over the last 7 days: ' + E(ks[0]) + ' at <b>' + ex.ma7 + ' a day</b> means about ' + Math.round(ex.ma7) + ' ship' + (Math.round(ex.ma7) === 1 ? '' : 's') + ' a day. ' +
      '<b>The % and the label</b> compare that with the usual level over the past 90 days (the dashed line on each chart). A sharp drop usually means danger, a blockade or ships taking the long way round, and it tends to move oil prices and the markets at the bottom of this tab.</p></details>';
    var cards = ks.map(function (k) {
      var c = ch[k], ser = c.series || [], pts = ser.map(function (x) { return x[2]; }).filter(function (v) { return v != null; }),
          nm = c.normal90 || c.normal30, pct = nm ? Math.round((c.ma7 / nm - 1) * 100) : null;
      var st = pct == null ? ['', ''] : pct <= -25 ? ['FAR BELOW NORMAL', 'r'] : pct <= -10 ? ['BELOW NORMAL', 'a'] : pct >= 15 ? ['ABOVE NORMAL', 'c'] : ['NORMAL', 'g'];
      var mx = Math.max.apply(null, pts.concat([nm || 1])) * 1.1, mn = 0, yy = function (v) { return (40 - (v - mn) / (mx - mn) * 36).toFixed(1); };
      var sp = pts.length > 1 ? '<svg class="sx-sp" viewBox="0 0 100 42" preserveAspectRatio="none">' + (nm ? '<line x1="0" x2="100" y1="' + yy(nm) + '" y2="' + yy(nm) + '" stroke="#7f93a8" stroke-dasharray="2 2" stroke-width=".8" vector-effect="non-scaling-stroke"/>' : '') +
        '<polyline fill="none" stroke="' + (st[1] === 'r' ? '#ff7a7a' : st[1] === 'a' ? '#ffb347' : '#3fdbe6') + '" stroke-width="2" vector-effect="non-scaling-stroke" points="' +
        pts.map(function (v, i) { return (i / (pts.length - 1) * 100).toFixed(1) + ',' + yy(v); }).join(' ') + '"/></svg>' +
        '<div class="sx-ax"><span>' + fd(ser[0][0]) + '</span><span>' + fd(ser[ser.length - 1][0]) + '</span></div>' : '';
      var hz = k === 'Strait of Hormuz' && W.hormuz_now && W.hormuz_now.waiting ? W.hormuz_now : null, lv = '';
      if (hz) {   /* Dec 3 (James): live Hormuz from hormuz.now fills PortWatch's missing days (estimate) + ships waiting */
        var wh = hz.wait_hist || [], wy = wh.length > 1 ? wh[wh.length - 2] : null, wd = function (now, was) { if (was == null || now == null) return ''; var d = now - was; return d ? ' <small class="' + (d > 0 ? 'up' : 'dn') + '">' + (d > 0 ? '+' : '') + d + ' vs yesterday</small>' : ''; };
        var l24 = hz.last24 || {};
        lv = '<div class="sx-lv"><small>LIVE, SINCE PORTWATCH&rsquo;S LAST DAY</small>' +
          (hz.ma7_est != null ? '<div>7-day average now: <b>~' + hz.ma7_est + '/day</b> <i>(PortWatch through ' + fd(hz.pw_latest) + ', then live counts scaled to PortWatch: an estimate)</i></div>' : '') +
          ((hz.est || []).length ? '<div>Since then: ' + hz.est.map(function (x) { return fd(x[0]) + ' <b>~' + x[1] + '</b>'; }).join(' &middot; ') + '</div>' : '') +
          '<div>Ships waiting to cross: <b>' + hz.waiting.gulf + '</b> in the Gulf' + (wy ? wd(hz.waiting.gulf, wy[1]) : '') + ' &middot; <b>' + hz.waiting.oman + '</b> in the Gulf of Oman' + (wy ? wd(hz.waiting.oman, wy[2]) : '') + '</div>' +
          (l24.total != null ? '<div>Last 24 h: <b>' + l24.total + '</b> crossings (' + l24.in + ' in, ' + l24.out + ' out), ' + l24.tankers + ' tanker' + (l24.tankers === 1 ? '' : 's') + '</div>' : '') +
          '<div class="src">Live data: <a href="https://hormuz.now/" target="_blank" rel="noopener">hormuz.now</a> (CC BY 4.0)</div></div>';
      }
      var mk = k === 'Strait of Hormuz' && hm && hm.target ? '<a class="sx-q" href="' + E(hm.url) + '" target="_blank" rel="noopener">Markets ask: back to <b>' + hm.target + ' a day</b>?' +
        (hz && hz.ma7_est != null ? ' Now ~' + hz.ma7_est + '/day.' : '') + ' Alpha Arcade Yes ' + Math.round((hm.options || {}).Yes || 0) + '&cent; &rarr;</a>' : '';
      return '<div class="sx-card"><div class="sx-h"><b>' + E(k) + '<small>' + (WHY[k] || '') + '</small></b>' + (st[0] ? '<i class="sx-st ' + st[1] + '">' + st[0] + '</i>' : '') + '</div>' +
        '<div class="sx-n"><b>' + c.ma7 + '</b><span>ships a day<small>7-day average</small></span>' + (pct == null ? '' : '<em class="' + (pct <= -10 ? 'dn' : pct >= 15 ? 'up' : '') + '">' + (pct > 0 ? '+' : '') + pct + '%<small>vs usual</small></em>') + '</div>' +
        sp + '<div class="sx-l">' + (nm ? '<span>Usual <b>' + nm + '/day</b></span>' : '') + '<span>' + fd(c.latest) + ': <b>' + c.day + '</b> ship' + (c.day === 1 ? '' : 's') + '</span>' +
        (c.tk7 != null ? '<span>Oil tankers <b>' + c.tk7 + '/day</b></span>' : '') + '</div>' + lv + mk + '</div>';
    }).join('');
    var rows = (hm ? [{ title: hm.title, outcome: hm.target ? 'Back to ' + hm.target + ' ships a day' : 'Yes', prices: { alpha: (hm.options || {}).Yes }, urls: { alpha: hm.url } }] : [])
      .concat(sm.filter(function (r) { return r.label === 'SAME'; }));
    var mkts = rows.length ? '<p class="lb">SHIPPING MARKETS ON THE THREE SITES</p>' + rows.map(function (r) {
      var cl = r.close ? new Date(r.close).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : '';
      return '<div class="sx-m"><b>' + E(r.title) + '<small>' + E(r.outcome || '') + (r.label === 'SIMILAR' ? ' &middot; similar, not identical: check each site\'s rules' : '') + '</small></b><span>' +
        ['alpha', 'kalshi', 'polymarket'].filter(function (x) { return r.urls && r.urls[x]; }).map(function (x) {
          var p = (r.prices || {})[x];
          return '<a class="s ' + x + '" href="' + E(r.urls[x]) + '" target="_blank" rel="noopener">' + SITE[x] + ' ' + (p == null ? '&ndash;' : Math.round(p) + '&cent;') + '</a>'; }).join('') + '</span></div>'; }).join('') : '';
    /* Nov 29 (James): OIL TANKERS. All ships is the headline, but tankers are what move oil and gas prices. Per sea lane: tankers a day
       (7-day average) against the usual (median of the 60 days we hold), the change, and a 60-day line */
    var tks = ks.map(function (k) {
      var ser = (ch[k].series || []).filter(function (x) { return x.length > 3 && x[3] != null; }), v = ser.map(function (x) { return x[3]; });
      if (v.length < 14) return '';
      var srt = v.slice().sort(function (a, b) { return a - b; }), med = srt[Math.floor(srt.length / 2)];
      var r7 = v.slice(-7), a7 = r7.reduce(function (a, b) { return a + b; }, 0) / r7.length, pc = med ? Math.round((a7 / med - 1) * 100) : null;
      var ma = v.map(function (x, i) { var w = v.slice(Math.max(0, i - 6), i + 1); return w.reduce(function (a, b) { return a + b; }, 0) / w.length; });
      var mx = Math.max.apply(null, ma.concat([med, 1])) * 1.1, yy = function (x) { return (22 - x / mx * 20).toFixed(1); };
      var line = '<svg class="tk-sp" viewBox="0 0 100 24" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="100" y1="' + yy(med) + '" y2="' + yy(med) + '" stroke="#7f93a8" stroke-dasharray="2 2" stroke-width=".8" vector-effect="non-scaling-stroke"/>' +
        '<polyline fill="none" stroke="' + (pc != null && pc <= -25 ? '#ff7a7a' : pc != null && pc <= -10 ? '#ffb347' : '#3fdbe6') + '" stroke-width="2" vector-effect="non-scaling-stroke" points="' +
        ma.map(function (x, i) { return (i / (ma.length - 1) * 100).toFixed(1) + ',' + yy(x); }).join(' ') + '"/></svg>';
      return '<div class="tk-r"><b>' + E(k.replace(' Strait', '').replace('Strait of ', '')) + '</b><span>' + a7.toFixed(1) + '<small>/day</small></span><span class="u">' + med + '<small>/day</small></span>' +
        '<em class="' + (pc == null ? '' : pc <= -10 ? 'dn' : pc >= 15 ? 'up' : '') + '">' + (pc == null ? '&ndash;' : (pc > 0 ? '+' : '') + pc + '%') + '</em>' + line + '</div>';
    }).join('');
    var tanker = tks ? '<p class="lb">OIL TANKERS: WHAT MOVES OIL AND GAS PRICES</p><div class="tk-h"><span>SEA LANE</span><span>LAST 7 DAYS</span><span>USUAL</span><span>VS USUAL</span><span>60 DAYS</span></div>' + tks +
      '<p class="gx-n">Tankers are a slice of all ships, but they carry the oil. A drop in tankers through Hormuz or Bab el-Mandeb tends to show up in oil futures, then at the pump 1&ndash;2 weeks later (see Gas Prices). Usual = the middle of the last 60 days. Counts only include ships broadcasting their position: tankers that switch their transponder off don’t show, so a drop can look bigger than it is.</p>' : '';
    SHIPHTML = intro + '<div class="sx-c">' + cards + '</div>' + tanker + mkts +
      '<div class="wr-li"><small>Data through ' + fd(last) + '. The IMF publishes once a week, usually on a Tuesday, with counts through the Sunday before: we check for new ones all day, and the next batch is due around ' + nxt + '. A sudden closure shows up here days after the news. For Hormuz we fill the gap with live counts from hormuz.now, scaled to match PortWatch (an estimate until PortWatch publishes). Prices in cents = chance of Yes. Not financial advice.</small></div>';
  }
  function fuel(g) { G = g; fuelDraw(); }
  function fuelDraw() {
    var g = G || {}, e = g.eia || {}, now = e.now || {}, wk = e.week_ago || {}, ks = Object.keys(RN).filter(function (k) { return now[k] != null; });
    if (SHIPHTML) document.getElementById('wr-ship').innerHTML = SHIPHTML;
    if (!ks.length || !REG) return;
    var lo = Math.min.apply(null, ks.map(function (k) { return now[k]; })), hi = Math.max.apply(null, ks.map(function (k) { return now[k]; }));
    var col = function (v) { var t = hi > lo ? (v - lo) / (hi - lo) : 0; return 'hsl(' + (130 - 130 * t).toFixed(0) + ',70%,' + (34 + 8 * t).toFixed(0) + '%)'; };
    var dl = function (a, b) { if (a == null || b == null) return ''; var c = (a - b) * 100; return '<small class="' + (c > 0 ? 'up' : 'dn') + '">' + (c > 0 ? '+' : '') + c.toFixed(1) + '&cent; wk</small>'; };
    var svg = '<svg class="wr-us" viewBox="0 0 660 360" role="img" aria-label="Average gas price by US region">' + ks.map(function (k) {
      return '<path d="' + REG[k] + '" fill="' + col(now[k]) + '" stroke="#071522" stroke-width="2"><title>' + RN[k] + ': $' + now[k].toFixed(2) + '</title></path>'; }).join('') +
      ks.map(function (k) { return '<text class="wr-ul" x="' + LAB[k][0] + '" y="' + LAB[k][1] + '">' + RN[k].toUpperCase() + '</text><text class="wr-up" x="' + LAB[k][0] + '" y="' + (LAB[k][1] + 26) + '">$' + now[k].toFixed(2) + '</text>'; }).join('') + '</svg>';
    var p = g.pressure || {}, r = g.rbob || {}, arrow = p.dir === 'up' ? '&#9650;' : p.dir === 'down' ? '&#9660;' : '&#9654;';
    var pr = p.dir ? '<div class="wr-g wr-pp ' + p.dir + '"><span>PUMP PRESSURE</span><b>' + arrow + '</b> Gasoline futures ' + (r.chg5d > 0 ? '+' : '') + r.chg5d + '&cent; in 5 days: pump prices likely ' +
      (p.dir === 'up' ? 'to rise' : p.dir === 'down' ? 'to keep falling' : 'to hold steady') + ' over the next 1&ndash;2 weeks</div>' : '';
    var mk = (g.markets || []).slice(0, 4).map(function (x) {
      var cl = x.close ? new Date(x.close).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) : '';
      return '<a class="wr-mk" href="' + E(x.url) + '" target="_blank" rel="noopener"><span class="s ' + x.site + '">' + SITE[x.site] + '</span><b>' + E(x.title) + (cl ? ' &middot; ' + cl : '') + '</b><em>' +
        (x.lead ? E(x.lead.sub || 'Yes') + ' ' + Math.round(x.lead.price) + '&cent;' : '') + '</em></a>'; }).join('');
    /* Nov 28 (James): year-ago, oil supply risk (context only, not part of Pump Pressure), traders' forecast, futures chart */
    var ya = e.year_ago || {};
    var hs = {}; ((W && W.hotspots) || []).forEach(function (h) { hs[h.id] = h; });
    var hz = W && W.chokepoints && W.chokepoints['Strait of Hormuz'], hzp = hz && (hz.normal90 || hz.normal30) ? Math.round((hz.ma7 / (hz.normal90 || hz.normal30) - 1) * 100) : null;
    var lvc = function (l) { return l === 'HOT' ? 'r' : l === 'ELEVATED' ? 'a' : l === 'ACTIVE' ? 'y' : 'g'; };
    var rp = [['gulf', 'Iran &amp; the Gulf'], ['redsea', 'Red Sea']].filter(function (x) { return hs[x[0]]; }).map(function (x) {
      var h = hs[x[0]]; return '<a href="#war-room" class="gx-r ' + lvc(h.level) + '">' + x[1] + ' <b>' + h.score + '</b> ' + E(h.level) + '</a>'; });
    if (hzp != null) rp.push('<a href="#shipping-traffic" class="gx-r ' + (hzp <= -25 ? 'r' : hzp <= -10 ? 'a' : 'g') + '">Hormuz ships <b>' + (hzp > 0 ? '+' : '') + hzp + '%</b> vs usual</a>');
    var risk = rp.length ? '<div class="wr-g gx-risk"><span>OIL SUPPLY RISK</span>' + rp.join('') + '<small>Context from the Intel Hub. Futures already price in war risk, so this is not part of Pump Pressure.</small></div>' : '';
    var fc = (g.forecast || []).filter(function (x) { return !x.close || new Date(x.close) > Date.now(); }), aaaNow = g.aaa ? g.aaa.price : null;
    /* Nov 29 (James): PACE CHECK. How fast traders expect the AAA average to move (per day, to the furthest forecast date) next
       to how fast pump prices have actually moved (EIA weekly, last 4 weeks) and Pump Pressure (futures, 1-2 weeks ahead). Facts side
       by side, no call: a market expecting a much slower or faster move than the recent pace is worth a closer look. */
    var pace = '';
    try {
      var us4 = ((e.series || {}).us || []).slice(-5), far = fc.filter(function (x) { return x.close && (new Date(x.close) - Date.now()) / 864e5 >= 3; })
        .sort(function (a, b) { return new Date(b.close) - new Date(a.close); })[0];
      if (us4.length >= 5 && far && aaaNow != null) {
        var dd = (new Date(us4[4][0]) - new Date(us4[0][0])) / 864e5, act = (us4[4][1] - us4[0][1]) * 100 / dd;
        var fd = (new Date(far.close) - Date.now()) / 864e5, exp = (far.mid - aaaNow) * 100 / fd, cd = function (v) { v = Math.round(v * 10) / 10; return (v > 0 ? '+' : v < 0 ? '&minus;' : '') + Math.abs(v).toFixed(1) + '&cent;'; };
        var cmp = Math.abs(act) < 0.3 && Math.abs(exp) < 0.3 ? 'Both point to prices holding steady.'
          : (act < 0) === (exp < 0) || Math.abs(exp) < 0.3 ? (Math.abs(exp) < Math.abs(act) / 2 ? 'Traders expect the move to slow down a lot from its recent pace.' : Math.abs(exp) > Math.abs(act) * 1.5 ? 'Traders expect a faster move than the recent pace.' : 'Traders expect about the recent pace to continue.')
          : 'Traders expect prices to turn the other way.';
        pace = '<div class="wr-g gx-pace"><span>PACE CHECK</span>Last 4 weeks (EIA): <b>' + cd(act) + ' a day</b> (' + cd(act * 7) + ' a week). Traders, to ' + E(far.name.toLowerCase()) + ': <b>' + cd(exp) + ' a day</b>.' +
          (p.cents != null ? ' Pump Pressure (futures): <b>' + cd(p.cents) + '</b> ' + E(p.dir || '') + '.' : '') + ' ' + cmp + '<small>Facts side by side, not a forecast of our own. A gap between the recent pace and what the market expects is where to look closer.</small></div>';
      }
    } catch (err) { pace = ''; }
    var fcast = fc.length ? '<p class="lb">WHAT TRADERS EXPECT THE AAA AVERAGE TO BE</p>' + pace + '<div class="gx-fc">' + fc.map(function (x) {
      var d = aaaNow != null ? Math.round((x.mid - aaaNow) * 100) : null, cl = x.close ? new Date(x.close).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }) : '';
      return '<a href="' + E(x.url) + '" target="_blank" rel="noopener"><span>' + E(x.name).toUpperCase() + '</span><b>' + (x.edge === 'above' ? 'over ' : x.edge === 'below' ? 'under ' : '') + '$' + x.mid.toFixed(2) + '</b>' +
        (d != null ? '<em class="' + (d > 0 ? 'up' : d < 0 ? 'dn' : '') + '">' + (d > 0 ? '&#9650; +' : d < 0 ? '&#9660; ' : '') + d + '&cent; vs today</em>' : '') +
        '<small>likely $' + x.lo.toFixed(2) + '&ndash;$' + x.hi.toFixed(2) + ' &middot; Kalshi &rarr;</small></a>'; }).join('') + '</div>' +
      '<p class="gx-n">Read from Kalshi\'s gas price markets, which settle on the AAA national average. Where the odds cross 50% is the best guess; 75% and 25% give the likely range.</p>' : '';
    var us = (e.series && e.series.us) || [], rb = (g.rbob && g.rbob.series) || [], ah = g.aaa_hist || [];
    var t0 = rb.length ? rb[0][0] : null, usw = us.filter(function (x) { return !t0 || x[0] >= t0; }), ahw = ah.filter(function (x) { return !t0 || x[0] >= t0; });
    var chart = '';
    if (rb.length > 5 && usw.length > 1) {
      var all = rb.concat(usw).concat(ahw), T = function (d) { return new Date(d + 'T12:00:00Z').getTime(); };
      var x0 = T(all.reduce(function (a, b) { return a[0] < b[0] ? a : b; })[0]), x1 = T(all.reduce(function (a, b) { return a[0] > b[0] ? a : b; })[0]);
      var v = all.map(function (p) { return p[1]; }), lo2 = Math.floor(Math.min.apply(null, v) * 4) / 4, hi2 = Math.ceil(Math.max.apply(null, v) * 4) / 4;
      var CW = 640, CH = 200, cL = 42, cR = 10, cT = 10, cB = 24, X2 = function (d) { return cL + (T(d) - x0) / Math.max(1, x1 - x0) * (CW - cL - cR); }, Y2 = function (p) { return cT + (hi2 - p) / (hi2 - lo2) * (CH - cT - cB); };
      var ln = function (pts, col, w, dash) { return '<polyline fill="none" stroke="' + col + '" stroke-width="' + w + '"' + (dash ? ' stroke-dasharray="4 3"' : '') + ' points="' + pts.map(function (p) { return X2(p[0]).toFixed(1) + ',' + Y2(p[1]).toFixed(1); }).join(' ') + '"/>'; };
      chart = '<p class="lb">PUMP PRICES VS GASOLINE FUTURES ($ PER GALLON, LAST 3 MONTHS)</p><div class="gp-k"><span><i style="background:#ffb347"></i>Pump price, US average (EIA, weekly)</span>' +
        (ahw.length ? '<span><i style="background:#ff8a8a"></i>AAA (daily)</span>' : '') + '<span><i style="background:#3fdbe6"></i>Gasoline futures (wholesale)</span></div>' +
        '<svg class="gp-ch" viewBox="0 0 ' + CW + ' ' + CH + '" role="img" aria-label="Pump prices and gasoline futures, last 3 months">';
      for (var q = lo2; q <= hi2 + 1e-9; q += 0.25) chart += '<line x1="' + cL + '" x2="' + (CW - cR) + '" y1="' + Y2(q).toFixed(1) + '" y2="' + Y2(q).toFixed(1) + '" stroke="rgba(143,163,184,.15)"/><text x="' + (cL - 6) + '" y="' + (Y2(q) + 4).toFixed(1) + '" text-anchor="end">$' + q.toFixed(2) + '</text>';
      [0, 0.5, 1].forEach(function (f) { var dd = new Date(x0 + f * (x1 - x0)); chart += '<text x="' + (cL + f * (CW - cL - cR)).toFixed(1) + '" y="' + (CH - 6) + '" text-anchor="' + (f === 0 ? 'start' : f === 1 ? 'end' : 'middle') + '">' + dd.toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }) + '</text>'; });
      chart += ln(rb, '#3fdbe6', 2) + ln(usw, '#ffb347', 2.4) + (ahw.length > 1 ? ln(ahw, '#ff8a8a', 1.6, true) : '') + '</svg>' +
        '<p class="gx-n">Pump prices sit about $1 above futures (taxes, shipping, station margins) but follow the futures line up and down, usually 1&ndash;2 weeks later. That lag is what Pump Pressure reads.</p>';
    }
    document.getElementById('wr-fuel').innerHTML = '<div class="wr-fl">' + svg + '<div class="wr-fr">' +
      (g.aaa ? '<div class="wr-big"><span>AAA NATIONAL AVERAGE (WHAT KALSHI SETTLES ON) &middot; ' +   /* Dec 6: show the day it's for */
        new Date(g.aaa.for ? g.aaa.for + 'T17:00:00Z' : g.aaa.at * 1000).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'America/New_York' }).toUpperCase() +
        '</span><b>$' + g.aaa.price.toFixed(3) + '</b></div>' : '') +
      (now.us ? '<div class="wr-big"><span>EIA US AVERAGE, WEEK OF ' + new Date(e.week + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' }).toUpperCase() + '</span><b>$' + now.us.toFixed(3) + '</b>' + dl(now.us, wk.us) +
        (ya.us != null ? '<small class="gx-ya">' + (now.us >= ya.us ? '+' : '&minus;') + Math.abs(Math.round((now.us - ya.us) * 100)) + '&cent; vs a year ago ($' + ya.us.toFixed(2) + ')</small>' : '') + '</div>' : '') +
      pr + risk + '</div></div>' + fcast + chart + '<p class="lb">GAS PRICE MARKETS, CLOSING SOONEST</p>' + mk +
      '<div class="wr-li"><small>Regional prices: EIA weekly survey (Mondays) &middot; AAA daily &middot; futures delayed ~15 min. Not financial advice.</small></div>';
  }
  function load() {
    fetch('warroom.json?v=' + Date.now()).then(function (r) { return r.json(); }).then(draw).catch(function () {
      document.getElementById('wr-top').innerHTML = '<div class="wr-w" style="grid-column:1/-1">The Intel Hub is warming up: first readings arrive within the hour.</div>'; });
    fetch('desk.json?v=' + Date.now()).then(function (r) { return r.json(); }).then(feeds).catch(function () {});
    (REG ? Promise.resolve(REG) : fetch('/us-regions.json').then(function (r) { return r.json(); }).then(function (x) { return REG = x; }))
      .then(function () { return fetch('gas.json?v=' + Date.now()); }).then(function (r) { return r.json(); }).then(fuel).catch(function () {});
    fetch('gpu.json?v=' + Date.now()).then(function (r) { return r.json(); }).then(function (g) { GP = g; gpuDraw(); }).catch(function () {
      document.getElementById('wr-gpu').innerHTML = '<div class="wr-li"><small>GPU prices arrive with the next update (within 20 minutes).</small></div>'; });
  }
  /* Nov 28 (James): GPU PRICES. What traders expect each GPU's monthly average rental price to be, from the "Above $X" odds on
     Alpha Arcade, Kalshi and Polymarket (gpu.py -> gpu.json). Market-implied, NOT the Ornn index (Ornn's terms don't allow republishing it). */
  var GP = null, GSEL = null, GALL = false, GORD = ['alpha', 'kalshi', 'polymarket'], GCOL = { alpha: '#ffb347', kalshi: '#3ee88a', polymarket: '#8fa8ff' },
      GNAME = { alpha: 'Alpha Arcade', kalshi: 'Kalshi', polymarket: 'Polymarket' };
  var mlab = function (m) { var d = new Date(m + '-15T12:00:00Z'); return d.toLocaleDateString('en-US', { month: 'short', year: '2-digit', timeZone: 'UTC' }).replace(' ', " '"); };
  var usd = function (v) { return '$' + (+v).toFixed(2); };
  var rough = function (r) { return r.coarse ? ' &middot; rough (' + ((r.levels || []).length || 3) + ' levels)' : ''; };   // Dec 17 (James)
  function gpuDraw() {
    var el = document.getElementById('wr-gpu'), rows = (GP && GP.rows) || [];
    if (!rows.length) { el.innerHTML = '<div class="wr-li"><small>No monthly GPU price markets are open right now.</small></div>'; return; }
    var gpus = []; rows.forEach(function (r) { if (gpus.indexOf(r.gpu) < 0) gpus.push(r.gpu); });
    if (gpus.indexOf(GSEL) < 0) { GSEL = gpus.filter(function (g) { return rows.some(function (r) { return r.gpu === g && r.site === 'alpha'; }); })[0] || gpus[0]; }
    var rs = rows.filter(function (r) { return r.gpu === GSEL; }), months = [];
    rs.forEach(function (r) { if (months.indexOf(r.month) < 0) months.push(r.month); }); months.sort();
    var more = months.length - 6; if (!GALL && more > 0) { months = months.slice(0, 6); rs = rs.filter(function (r) { return months.indexOf(r.month) >= 0; }); }   // Nov 28 (James): next 6 months unless asked
    var cell = {}; rs.forEach(function (r) { cell[r.month + '|' + r.site] = r; });
    var vals = []; rs.forEach(function (r) { if (!r.thin) vals.push(r.lo, r.hi, r.mid); });
    if (!vals.length) rs.forEach(function (r) { vals.push(r.lo, r.hi, r.mid); });
    var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals), pad = Math.max((hi - lo) * 0.12, 0.1); lo -= pad; hi += pad;
    var ph = innerWidth <= 760, Wd = ph ? 380 : 640, Ht = ph ? 230 : 210, L = 46, R = 14, T = 14, B = 30, xw = (Wd - L - R) / months.length;
    var Xm = function (i, s) { return L + xw * (i + 0.5) + (GORD.indexOf(s) - 1) * Math.min(22, xw / 5); }, Yv = function (v) { return T + (hi - v) / (hi - lo) * (Ht - T - B); };
    var tick = (hi - lo) > 4 ? 1 : (hi - lo) > 1.6 ? 0.5 : 0.25, svg = '<svg class="gp-ch" viewBox="0 0 ' + Wd + ' ' + Ht + '" role="img" aria-label="' + GSEL + ' expected monthly average rental price by site">';
    for (var v = Math.ceil(lo / tick) * tick; v <= hi; v += tick) svg += '<line x1="' + L + '" x2="' + (Wd - R) + '" y1="' + Yv(v).toFixed(1) + '" y2="' + Yv(v).toFixed(1) + '" stroke="rgba(143,163,184,.15)"/><text x="' + (L - 6) + '" y="' + (Yv(v) + 4).toFixed(1) + '" text-anchor="end">' + usd(v) + '</text>';
    months.forEach(function (m, i) { svg += '<text x="' + (L + xw * (i + 0.5)).toFixed(1) + '" y="' + (Ht - 9) + '" text-anchor="middle">' + mlab(m).toUpperCase() + '</text>'; });
    GORD.forEach(function (s) {
      var pts = months.map(function (m, i) { var r = cell[m + '|' + s]; return r ? [Xm(i, s), Yv(r.mid), r] : null; }).filter(Boolean);
      if (pts.length > 1) svg += '<polyline fill="none" stroke="' + GCOL[s] + '" stroke-width="1.6" opacity=".55" points="' + pts.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' ') + '"/>';
      pts.forEach(function (p) { var r = p[2], op = r.thin ? 0.45 : 1;   /* Nov 28 (James): dots only; the price shows on hover / tap */
        var tip = GNAME[s] + ' &middot; ' + mlab(r.month) + '|' + (r.edge === 'above' ? 'over ' : r.edge === 'below' ? 'under ' : '') + usd(r.mid) + '|' + (r.edge ? 'past the last listed level' : 'likely ' + usd(r.lo) + '&ndash;' + usd(r.hi)) + (r.thin ? ' &middot; thin market' : '') + rough(r);
        svg += '<line x1="' + p[0].toFixed(1) + '" x2="' + p[0].toFixed(1) + '" y1="' + Yv(r.hi).toFixed(1) + '" y2="' + Yv(r.lo).toFixed(1) + '" stroke="' + GCOL[s] + '" stroke-width="2" opacity="' + (op * 0.6) + '"/>' +
          '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="5" fill="' + (r.thin ? '#071522' : GCOL[s]) + '" stroke="' + GCOL[s] + '" stroke-width="2" opacity="' + op + '"/>' +
          '<circle class="gp-hit" cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="12" fill="transparent" data-c="' + GCOL[s] + '" data-t="' + tip + '"/>'; });
    });
    svg += '</svg>';
    var used = GORD.filter(function (s) { return rs.some(function (r) { return r.site === s; }); });
    var tbl = '<table class="gp-t"><tr><th>MONTH</th>' + GORD.map(function (s) { return '<th>' + GNAME[s].toUpperCase() + '</th>'; }).join('') + '</tr>' + months.map(function (m) {
      return '<tr><td><b>' + mlab(m) + '</b></td>' + GORD.map(function (s) { var r = cell[m + '|' + s];
        if (!r) return '<td class="na">&mdash;</td>';
        var big = r.edge === 'above' ? 'over ' + usd(r.mid) : r.edge === 'below' ? 'under ' + usd(r.mid) : usd(r.mid);
        return '<td><a href="' + E(r.url) + '" target="_blank" rel="noopener"><b>' + big + '</b><small>' + (r.edge ? 'past the last listed level' : 'likely ' + usd(r.lo) + '&ndash;' + usd(r.hi)) + (r.thin ? ' &middot; thin market' : '') + rough(r) + ' &rarr;</small></a></td>'; }).join('') + '</tr>'; }).join('') + '</table>';
    var vx = GP.vast && GP.vast.gpus && GP.vast.gpus[GSEL], vb = '';   /* Dec 17 (James): live listings, Vast.ai public feed (display with credit) */
    if (vx) {
      var ch = vx.median_ago ? (vx.median - vx.median_ago) / vx.median_ago * 100 : null;
      vb = '<p class="lb">LIVE RENTAL LISTINGS &middot; ' + E(vx.name) + ' ON VAST.AI ($ PER GPU-HOUR)</p>' +
        '<table class="gp-t"><tr><th>MEDIAN ASKING PRICE</th><th>CHEAPEST OFFER</th><th>OFFERS LISTED</th><th>MEDIAN 30 DAYS AGO</th></tr><tr>' +
        '<td><b>' + usd(vx.median) + '</b></td><td>' + (vx.min != null ? usd(vx.min) : '&mdash;') + '</td><td>' + (vx.offers != null ? vx.offers : '&mdash;') + '</td>' +
        '<td>' + (vx.median_ago ? usd(vx.median_ago) + '<small>' + (ch >= 0 ? '+' : '&minus;') + Math.abs(ch).toFixed(1) + '% since</small>' : '&mdash;') + '</td></tr></table>' +
        '<p class="gp-x">What renters are <b>asking</b> right now on one GPU marketplace. Useful as a live temperature check, but it is <b>not the Ornn index</b> these markets settle on, so the numbers won\'t match.</p>' +
        '<div class="wr-li"><small>Source: <a href="' + E(vx.url || 'https://vast.ai/pricing') + '" target="_blank" rel="noopener">Vast.ai</a> public pricing feed' +
        (GP.vast.updated ? ', updated ' + new Date(GP.vast.updated).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : '') + '.</small></div>';
    }
    el.innerHTML = '<p class="lb">GPU RENTAL PRICES &middot; WHAT TRADERS EXPECT THE MONTHLY AVERAGE TO BE ($ PER GPU-HOUR)</p>' +
      '<div class="gp-g">' + gpus.map(function (g) { return '<button data-g="' + E(g) + '"' + (g === GSEL ? ' class="on"' : '') + '>' + E(g) + '</button>'; }).join('') + '</div>' +
      '<div class="gp-k">' + used.map(function (s) { return '<span><i style="background:' + GCOL[s] + '"></i>' + GNAME[s] + '</span>'; }).join('') + '<span class="gp-h">Dot = best guess &middot; line = likely range &middot; hover or tap a dot for the price</span></div>' +
      '<div class="gp-cw">' + svg + '<div class="gp-tip" hidden></div></div>' + tbl + (more > 0 || GALL ? '<button class="gp-more">' + (GALL ? 'Show the next 6 months only' : 'Show all months (+' + more + ' further out)') + '</button>' : '') + vb +
      '<details class="ih-ex"><summary>WHAT IS THIS?</summary><p class="gp-x">Each site lists a ladder of questions for the month: will the ' + E(GSEL) + ' average be above $X? The price of each one is the crowd\'s chance. ' +
      'Where the odds cross 50% is the market\'s <b>best guess</b> for the month\'s average; where they cross 75% and 25% is the <b>likely range</b>.</p>' +
      '<p class="gp-x"><b>As a forecast, it\'s usually good.</b> These markets pay out on the Ornn index, so traders have real money riding on getting it right. ' +
      'As the month goes on, more of the average is already known, and the market number moves toward the real one. By the last few days it\'s normally very close.</p>' +
      '<p class="gp-x">It is a forecast, not today\'s price, and <b>not the Ornn index</b> itself. For the official index, see <a href="https://ornn.com" target="_blank" rel="noopener">Ornn</a>. ' +
      'Markets with few trades are marked thin. <b>Rough</b> means the site lists only a few price levels, so its best guess is a wide estimate: compare the same &ldquo;Above $X&rdquo; question across sites instead. Different numbers on different sites for the same month can mean a price gap.</p></details>' +
      '<div class="wr-li"><small>Built from each site\'s market prices' + (GP.updated ? ', updated ' + new Date(GP.updated).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : '') + '. Always check each site\'s rules before you trade. Not financial advice.</small></div>';
    [].forEach.call(el.querySelectorAll('.gp-g button'), function (b) { b.onclick = function () { GSEL = b.getAttribute('data-g'); GALL = false; gpuDraw(); }; });
    var mb = el.querySelector('.gp-more'); if (mb) mb.onclick = function () { GALL = !GALL; gpuDraw(); };
    var cw = el.querySelector('.gp-cw'), tp = el.querySelector('.gp-tip');
    var show = function (c) { var t = c.getAttribute('data-t').split('|'), bx = cw.getBoundingClientRect(), cb = c.getBoundingClientRect();
      tp.innerHTML = '<small>' + t[0] + '</small><b style="color:' + c.getAttribute('data-c') + '">' + t[1] + '</b><small>' + t[2] + '</small>'; tp.hidden = false;
      var x = cb.left + cb.width / 2 - bx.left, y = cb.top - bx.top; tp.style.left = Math.max(4, Math.min(bx.width - tp.offsetWidth - 4, x - tp.offsetWidth / 2)) + 'px';
      tp.style.top = (y - tp.offsetHeight - 4 < 0 ? y + cb.height + 4 : y - tp.offsetHeight - 4) + 'px'; };
    cw.addEventListener('mouseover', function (ev) { var c = ev.target.closest('.gp-hit'); if (c) show(c); });
    cw.addEventListener('mouseout', function (ev) { if (ev.target.closest('.gp-hit')) tp.hidden = true; });
    cw.addEventListener('click', function (ev) { var c = ev.target.closest('.gp-hit'); if (c) show(c); else tp.hidden = true; });
  }
  /* Dec 3 (James): BONDS. What the bond market says, in plain English, and every time since 1925 the yield was where it is now
     (bonds.py -> bonds.json; history from FRED, events read from the data, not typed in). */
  var BD = null;
  var ym = function (m) { var d = new Date(m + '-15T12:00:00Z'); return d.toLocaleDateString('en-US', { month: 'short', year: 'numeric', timeZone: 'UTC' }); };
  var pc = function (v) { return v == null ? '&mdash;' : (+v).toFixed(2) + '%'; };
  function bondDraw() {
    var el = document.getElementById('wr-bond'); if (!el) return; var b = BD, n = (b && b.now) || {}, h = [], hr = (b && b.hist) || {};
    if (hr.start && hr.v) { var cy = +hr.start.slice(0, 4), cm = +hr.start.slice(5); hr.v.forEach(function (x) { if (x != null) h.push([cy + '-' + (cm < 10 ? '0' : '') + cm, x]); cm++; if (cm > 12) { cm = 1; cy++; } }); }
    if (!b || n.y10 == null) { el.innerHTML = '<div class="wr-li"><small>Bond readings arrive with the next update (within 20 minutes).</small></div>'; return; }
    var ZC = { CALM: '#3ee88a', WATCH: '#ffb347', STRESS: '#ff6b6b' }, zc = ZC[b.zone] || '#3fdbe6', LC = ['#3ee88a', '#ffb347', '#ff6b6b'];
    var head = '<div class="bd-z" style="border-color:' + zc + '"><small>BOND MARKET MOOD</small><b style="color:' + zc + '">' + b.zone + '</b>' +
      '<span>10-year Treasury <b>' + pc(n.y10) + '</b>' + (n.chg30 != null ? ' &middot; ' + (n.chg30 >= 0 ? '+' : '&minus;') + Math.abs(n.chg30).toFixed(2) + ' ' + E(n.chg30_note || 'in 30 days') : '') + '</span></div>' +
      '<div class="bd-w">' + (b.why || []).map(function (w) { return '<div><i style="background:' + LC[w.lv] + '"></i>' + E(w.t.charAt(0).toUpperCase() + w.t.slice(1)) + '</div>'; }).join('') + '</div>';
    var rd = '<table class="gp-t"><tr><th>READING</th><th>NOW</th><th>WHAT IT MEANS</th></tr>' +
      '<tr><td><b>10-year yield</b></td><td>' + pc(n.y10) + '</td><td>What the US government pays to borrow for 10 years. Mortgages and company loans follow it.</td></tr>' +
      (n.y2 != null ? '<tr><td><b>2-year yield</b></td><td>' + pc(n.y2) + '</td><td>Follows where traders think the Fed is taking rates.</td></tr>' : '') +
      (n.curve != null ? '<tr><td><b>Curve (10y minus 2y)</b></td><td>' + (n.curve >= 0 ? '+' : '&minus;') + Math.abs(n.curve).toFixed(2) + '</td><td>Below zero = upside down, the classic early recession warning.</td></tr>' : '') +
      (n.move != null ? '<tr><td><b>Bond fear gauge (MOVE)</b></td><td>' + Math.round(n.move) + '</td><td>How jumpy bond prices are. Our scale: under 100 calm, 100&ndash;130 jumpy, 130+ stressed.</td></tr>' : '') + '</table>';
    var chart = '';
    if (h.length > 24) {
      var ph = innerWidth <= 760, Wd = ph ? 380 : 700, Ht = ph ? 260 : 270, L = 34, R = 10, T = 14, B = 26;
      var t0 = Date.UTC(+h[0][0].slice(0, 4), +h[0][0].slice(5) - 1), t1 = Date.UTC(+h[h.length - 1][0].slice(0, 4), +h[h.length - 1][0].slice(5) - 1);
      var X = function (m) { return L + (Date.UTC(+m.slice(0, 4), +m.slice(5) - 1) - t0) / (t1 - t0) * (Wd - L - R); };
      var hi = Math.ceil(Math.max.apply(null, h.map(function (x) { return x[1]; }))), Y = function (v) { return T + (hi - v) / hi * (Ht - T - B); };
      var sv = '<svg class="gp-ch bd-ch" viewBox="0 0 ' + Wd + ' ' + Ht + '" role="img" aria-label="US long-term Treasury yield every month since 1925, with recessions shaded, past crashes and booms marked, and today\'s level">';
      var sp = hr.rec || [];
      sp.forEach(function (r) { sv += '<rect x="' + X(r[0]).toFixed(1) + '" y="' + T + '" width="' + Math.max(1.5, X(r[1]) - X(r[0])).toFixed(1) + '" height="' + (Ht - T - B) + '" fill="rgba(143,163,184,.13)"/>'; });
      for (var v = 0; v <= hi; v += (hi > 10 ? 4 : 2)) sv += '<line x1="' + L + '" x2="' + (Wd - R) + '" y1="' + Y(v).toFixed(1) + '" y2="' + Y(v).toFixed(1) + '" stroke="rgba(143,163,184,.15)"/><text x="' + (L - 5) + '" y="' + (Y(v) + 4).toFixed(1) + '" text-anchor="end">' + v + '%</text>';
      [1930, 1950, 1970, 1990, 2010].forEach(function (yr) { sv += '<text x="' + X(yr + '-01').toFixed(1) + '" y="' + (Ht - 8) + '" text-anchor="middle">' + yr + '</text>'; });
      var bnd = (b.analogs && b.analogs.band) || 0.25;
      sv += '<rect x="' + L + '" y="' + Y(n.y10 + bnd).toFixed(1) + '" width="' + (Wd - L - R) + '" height="' + (Y(n.y10 - bnd) - Y(n.y10 + bnd)).toFixed(1) + '" fill="rgba(63,219,230,.16)"/>';
      sv += '<polyline fill="none" stroke="#3fdbe6" stroke-width="1.4" points="' + h.map(function (x) { return X(x[0]).toFixed(1) + ',' + Y(x[1]).toFixed(1); }).join(' ') + '"/>';
      (b.events || []).forEach(function (e) { var c = e.kind === 'boom' ? '#3ee88a' : '#ff6b6b';
        sv += '<circle cx="' + X(e.m).toFixed(1) + '" cy="' + Y(e.y).toFixed(1) + '" r="4" fill="' + c + '"/><circle class="gp-hit" cx="' + X(e.m).toFixed(1) + '" cy="' + Y(e.y).toFixed(1) + '" r="11" fill="transparent" data-c="' + c + '" data-t="' + E(e.label) + '|' + pc(e.y) + '|' + ym(e.m) + '"/>'; });
      var lx = X(h[h.length - 1][0]);
      sv += '<circle cx="' + lx.toFixed(1) + '" cy="' + Y(n.y10).toFixed(1) + '" r="5.5" fill="#fff" stroke="#3fdbe6" stroke-width="2"/><text x="' + (lx - 8).toFixed(1) + '" y="' + (Y(n.y10) - 9).toFixed(1) + '" text-anchor="end" fill="#fff" style="font-weight:700">TODAY ' + pc(n.y10) + '</text></svg>';
      chart = '<p class="lb">100 YEARS OF US BOND YIELDS: WHERE WE ARE NOW</p><div class="gp-k"><span><i style="background:#3fdbe6"></i>Long-term Treasury yield</span><span><i style="background:rgba(63,219,230,.35)"></i>Today&rsquo;s range</span><span><i style="background:#ff6b6b"></i>Crash</span><span><i style="background:#3ee88a"></i>Boom</span><span><i style="background:rgba(143,163,184,.4)"></i>Recession</span><span class="gp-h">Hover or tap a dot</span></div>' +
        '<div class="gp-cw">' + sv + '<div class="gp-tip" hidden></div></div>';
    }
    var a = b.analogs, an = '';
    if (a && a.episodes && a.episodes.length) {
      an = '<p class="lb">TIMES WE WERE HERE (WITHIN ' + a.band.toFixed(2) + ' OF TODAY&rsquo;S ' + pc(n.y10) + ')</p>' +
        '<p class="gp-x">' + a.n_episodes + ' stretches since 1925. In the months the yield sat in this range, a recession was under way or started within a year <b>' + a.month_rate + '% of the time</b>, against ' + a.base_rate + '% for all months since 1925. ' +
        (a.month_rate > a.base_rate + 5 ? 'That&rsquo;s more often than usual.' : a.month_rate < a.base_rate - 5 ? 'That&rsquo;s less often than usual: this level on its own hasn&rsquo;t been a danger sign.' : 'About the same as usual: the level on its own doesn&rsquo;t say much. Watch the speed and the curve.') + '</p>' +
        '<table class="gp-t"><tr><th>WHEN</th><th>WHAT CAME NEXT (WITHIN A YEAR)</th></tr>' + a.episodes.slice().reverse().map(function (e) {
          var nx = [].concat(e.events || []); if (e.rec) nx.push('recession from ' + ym(e.rec)); if (!nx.length) nx.push('no recession');
          return '<tr><td><b>' + ym(e.from) + (e.to !== e.from ? ' &ndash; ' + ym(e.to) : '') + '</b></td><td>' + nx.map(E).join(' &middot; ') + '</td></tr>'; }).join('') + '</table>';
    }
    var GN = { alpha: 'Alpha Arcade', polymarket: 'Polymarket', kalshi: 'Kalshi' }, mk = (b.markets || []).map(function (m) {
      return '<div class="wr-li"><span class="rg c">' + E(m.kind.toUpperCase()) + '</span>' + E(m.title) + '<small>' + ['alpha', 'kalshi', 'polymarket'].filter(function (s) { return m.sites[s]; }).map(function (s) {
        var x = m.sites[s]; return lk(x.url, GN[s]) + ': ' + E(x.top) + ' <b>' + Math.round(x.p) + '&cent;</b>'; }).join(' &middot; ') + '</small></div>'; }).join('');
    el.innerHTML = head + rd + chart + an +
      '<p class="lb">HOW TO READ BONDS</p>' +
      '<p class="gp-x"><b>Yields up = bond prices down.</b> Usually the economy is running hot or traders expect inflation, so lenders want more. It can also mean worry about government debt. Higher yields make mortgages and business loans dearer, which can slow the economy <i>later</i>. A fast jump often rattles stocks.</p>' +
      '<p class="gp-x"><b>Yields down = bond prices up.</b> Money is running to safety, or traders expect a slowdown and rate cuts. Big drops have come with fear, like 2008 and the 2020 Covid crash.</p>' +
      '<p class="gp-x"><b>Speed and the curve matter more than the level.</b> The same 4% has come with booms and with recessions. A fast move or an upside-down curve is the real warning.</p>' +
      (mk ? '<p class="lb">MARKETS THAT MOVE WITH BONDS</p>' + mk : '') +
      '<div class="wr-li"><small>' + E(b.sources || '') + (b.updated ? ' &middot; updated ' + new Date(b.updated).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : '') + '. Not financial advice.</small></div>';
    var cw = el.querySelector('.gp-cw'), tp = cw && cw.querySelector('.gp-tip');
    if (cw) {
      var show = function (c) { var t = c.getAttribute('data-t').split('|'), bx = cw.getBoundingClientRect(), cb = c.getBoundingClientRect();
        tp.innerHTML = '<small>' + t[0] + '</small><b style="color:' + c.getAttribute('data-c') + '">' + t[1] + '</b><small>' + t[2] + '</small>'; tp.hidden = false;
        var x = cb.left + cb.width / 2 - bx.left, y = cb.top - bx.top; tp.style.left = Math.max(4, Math.min(bx.width - tp.offsetWidth - 4, x - tp.offsetWidth / 2)) + 'px';
        tp.style.top = (y - tp.offsetHeight - 4 < 0 ? y + cb.height + 4 : y - tp.offsetHeight - 4) + 'px'; };
      cw.addEventListener('mouseover', function (ev) { var c = ev.target.closest('.gp-hit'); if (c) show(c); });
      cw.addEventListener('mouseout', function (ev) { if (ev.target.closest('.gp-hit')) tp.hidden = true; });
      cw.addEventListener('click', function (ev) { var c = ev.target.closest('.gp-hit'); if (c) show(c); else tp.hidden = true; });
    }
  }
  function loadBonds() {
    if (!document.getElementById('wr-bond')) return;
    fetch('warroom.json?v=' + Date.now()).then(function (r) { return r.json(); }).then(function (x) { BD = x.bonds || null; bondDraw(); }).catch(function () { BD = null; bondDraw(); });
  }
  load(); loadBonds(); setInterval(function () { load(); loadBonds(); }, 5 * 60000);
})();
