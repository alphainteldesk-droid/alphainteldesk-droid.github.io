/* Intel Hub command center (Dec 17, 2026, owner: map + stat tiles + area brief, inspired by a Gemini mock-up).
   Real data only: warroom.json (warroom.py). No sliders: the score's weights stay ours. Refreshes every 5 minutes. */
(function () {
  var root = document.getElementById('heat-map'); if (!root) return;
  var E = function (t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (x) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[x]; }); };
  var COL = { HOT: '#ff2f3f', ELEVATED: '#f0616d', ACTIVE: '#f5a3a3', CALM: '#5aa9ff', EMERGING: '#eef3f9' };
  var SIG = { flights: 'Military flights', news: 'Conflict news', trends: 'Searches', radar: 'Conflict Radar', markets: 'Market moves', ships: 'Shipping', oil: 'Oil', airspace: 'Airspace', fires: 'Satellite fires', advisory: 'Travel advisories', netout: 'Internet outages', jam: 'GPS jamming', wiki: 'Wikipedia readers', station: 'Planes on station', landed: 'Landings', odds: 'Strike odds' };
  var SITE = { alpha: 'ALPHA', polymarket: 'POLY', kalshi: 'KALSHI' };
  var X = function (lon) { return (lon + 180) / 360 * 1000; }, Y = function (lat) { return (80 - lat) / 138 * 383; };
  var ALL = [], SEL = null;
  var col = function (h) { return COL[h.level] || COL.CALM; };
  var sgn = function (n) { return (n > 0 ? '+' : '') + n; };
  function chg(n, lab) {
    if (n == null) return '';
    var c = n >= 3 ? 'up' : n <= -3 ? 'dn' : 'fl';
    return '<span class="cc-ch ' + c + '">' + (c === 'fl' ? 'steady' : (c === 'up' ? '&uarr; +' : '&darr; &minus;') + Math.abs(n))   /* Dec 17 (owner): plain arrow + sign */ + ' <small>' + lab + '</small></span>';
  }
  function spark(h, w, ht) {
    var s = ((h.trend || {}).spark || []).concat([h.score]); if (s.length < 2) return '';
    var mx = Math.max.apply(null, s.concat([10])), pts = s.map(function (v, i) { return (i / (s.length - 1) * w).toFixed(1) + ',' + (ht - 2 - v / mx * (ht - 4)).toFixed(1); }).join(' ');
    return '<svg class="cc-sp" viewBox="0 0 ' + w + ' ' + ht + '" preserveAspectRatio="none" aria-hidden="true"><polyline fill="none" stroke="' + col(h) + '" stroke-width="2" points="' + pts + '"/></svg>';
  }
  function tiles(w) {
    var hs = w.hotspots || [], top = hs.slice().sort(function (a, b) { return b.score - a.score; })[0] || {};
    var avg = hs.length ? Math.round(hs.reduce(function (s, h) { return s + h.score; }, 0) / hs.length) : 0;
    var up = hs.filter(function (h) { return ((h.trend || {}).d1 || 0) >= 3; }), hot = hs.filter(function (h) { return h.level !== 'CALM'; });
    var now6 = hs.filter(function (h) { return ((h.trend || {}).h6 || 0) >= 5; });   /* Dec 19 (owner): spiking in the last 6 hours */
    var m = w.macro || {}, fear = m.fear != null ? m.fear : '–', vix = (m.vix || {}).price;
    var mk = hs.reduce(function (s, h) { var x = h.markets || {}; return s + (x.alpha || []).length + (x.other || []).length; }, 0);
    var t = [
      ['WORLD HEAT', avg + '<small>/100</small>', 'Average of the ' + hs.length + ' areas we watch', COL.CALM],
      ['HOTTEST AREA', top.score != null ? top.score + ' <small>' + E(top.name) + '</small>' : '–', top.level ? top.level + (hot.length > 1 ? ' · ' + hot.length + ' areas above calm' : '') : '', top.level ? col(top) : COL.CALM],
      ['HEATING UP (24H)', up.length + '<small> area' + (up.length === 1 ? '' : 's') + '</small>', (up.length ? up.map(function (h) { return E(h.name.split(/,| &/)[0]) + ' ' + sgn(h.trend.d1); }).join(' · ') : 'No area up 3+ points') +
        (now6.length ? '<br>Spiking now (6h): ' + now6.map(function (h) { return E(h.name.split(/,| &/)[0]) + ' ' + sgn(h.trend.h6); }).join(' · ') : ''), (up.length || now6.length) ? COL.HOT : COL.CALM],
      ['FEAR GAUGE', fear + '<small>/100</small>', vix ? 'VIX ' + vix.toFixed(1) + ' · ' + mk + ' markets tied to these areas' : mk + ' markets tied to these areas', fear >= 50 ? COL.ELEVATED : COL.ACTIVE]];
    document.getElementById('cc-tiles').innerHTML = t.map(function (x) {
      return '<div class="cc-tile" style="--c:' + x[3] + '"><small>' + x[0] + '</small><b>' + x[1] + '</b><span>' + x[2] + '</span></div>'; }).join('');
  }
  /* Dec 25 (owner): area names on this map too, same short names as the front page. [name, side of the dot (r/l/t/b), nudge down]. Phones show numbers only; the list under the map has the names */
  var NM = { ukraine:['Ukraine & Russia','r',0], korea:['Korea','t',0], levant:['Israel & Gaza','l',0], caribbean:['Venezuela','r',3], cuba:['Cuba','r',0], gulf:['Iran & Gulf','r',13], taiwan:['Taiwan','b',0], southasia:['India & Pakistan','r',-4], redsea:['Red Sea & Yemen','r',6] };
  function lab(h, x, y, c) {
    var n = NM[h.id] || [h.name, x > 760 ? 'l' : 'r', 0], s = n[1], ph = innerWidth <= 640;
    if (ph) s = 'r';
    return '<text x="' + (s === 'r' ? x + 9 : s === 'l' ? x - 9 : x).toFixed(1) + '" y="' + (s === 't' ? y - 11 : s === 'b' ? y + 24 : y + 5 + (ph ? 0 : n[2])).toFixed(1) + '" text-anchor="' + (s === 'r' ? 'start' : s === 'l' ? 'end' : 'middle') + '" fill="' + c + '">' +
      h.score + '<tspan class="cc-nm" fill="#eef3f9"> ' + E(n[0]) + '</tspan></text>';
  }
  function map() {
    var hs = ALL.slice().sort(function (a, b) { return a.score - b.score; });
    document.getElementById('cc-dots').innerHTML = hs.map(function (h) {
      var c = col(h), x = X(h.lon).toFixed(1), y = Y(h.lat).toFixed(1), r = (16 + h.score * 0.7).toFixed(1), live = h.level !== 'CALM';
      return '<g class="cc-dot' + (h.id === SEL ? ' sel' : '') + '" data-cc="' + E(h.id) + '" tabindex="0" role="button" aria-label="' + E(h.name + ', ' + h.score + ' out of 100, ' + h.level) + '">' +
        '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="url(#cc-g-' + h.level + ')"/>' +
        (live ? '<circle class="cc-pulse" cx="' + x + '" cy="' + y + '" r="6" fill="none" stroke="' + c + '"/>' : '') +
        '<circle cx="' + x + '" cy="' + y + '" r="' + (h.id === SEL ? 7 : 5.5) + '" fill="' + c + '" stroke="#050b16" stroke-width="2"/>' +
        lab(h, +x, +y, c) + '</g>'; }).join('');
  }
  function list() {
    document.getElementById('cc-list').innerHTML = ALL.slice().sort(function (a, b) { return b.score - a.score; }).map(function (h, i) {
      return '<button class="cc-row' + (h.id === SEL ? ' on' : '') + '" data-cc="' + E(h.id) + '"><i>' + (i + 1) + '</i><b style="color:' + col(h) + '">' + h.score + '</b>' +
        '<span>' + E(h.name) + '<em style="color:' + col(h) + '">' + h.level + '</em></span>' + spark(h, 70, 22) + chg((h.trend || {}).d1, '') + '</button>'; }).join('');
  }
  function brief() {
    var h = ALL.filter(function (x) { return x.id === SEL; })[0], d = document.getElementById('cc-brief'); if (!h) return;
    var c = col(h), p = h.parts || {}, tr = h.trend || {}, L = h.lift || {};
    var bars = Object.keys(SIG).filter(function (k) { return p[k] != null; }).sort(function (a, b) { return p[b] - p[a]; }).map(function (k) {
      var strong = (h.strong || []).indexOf(k) >= 0;
      return '<div class="cc-bar' + (strong ? ' st' : '') + '"><span>' + SIG[k] + (strong ? ' <i>driving</i>' : '') + '</span><em>' + p[k] + '</em><u><b style="width:' + p[k] + '%;background:' + (p[k] >= 60 ? COL.HOT : p[k] >= 30 ? COL.ACTIVE : COL.CALM) + '"></b></u></div>'; }).join('') +
      (L.fear ? '<div class="cc-lift">+' + L.fear + ' fear gauge lift</div>' : '') + (L.date ? '<div class="cc-lift">+' + L.date + ' key date lift</div>' : '');
    var why = (h.why || [])[0], m = h.markets || {}, rows = Array.isArray(m) ? m : (m.alpha || []).concat(m.other || []);
    var mk = rows.slice(0, 3).map(function (r) {
      var pr = r.price != null ? Math.round(r.price) + '&cent;' : '';
      return '<a class="cc-mk" href="' + E(r.url) + '" target="_blank" rel="noopener"><span class="s ' + E(r.site) + '">' + (SITE[r.site] || '') + '</span><b>' + E(r.title) + '</b><em>' + pr + '</em></a>'; }).join('');
    d.style.setProperty('--c', c);
    d.innerHTML = '<div class="cc-bh"><div><small>AREA BRIEF</small><h3>' + E(h.name) + '</h3><span class="cc-lv">' + h.level + '</span></div>' +
      '<div class="cc-sc"><b>' + h.score + '</b><small>/100</small>' + chg(tr.h6, '6h') + chg(tr.d1, '24h') + chg(tr.d7, '7d') + '</div></div>' +
      (tr.spark && tr.spark.length ? '<div class="cc-trd"><small>LAST 7 DAYS, THEN NOW</small>' + spark(h, 300, 42) + '</div>' : '') +
      '<p class="cc-lb">WHAT\u2019S DRIVING THE SCORE <small>each signal rated 0\u2013100 by how unusual it is here</small></p><div class="cc-bars">' + bars + '</div>' +
      (why ? '<p class="cc-why"><b>Latest:</b> ' + E(why.t) + '</p>' : '') +
      '<p class="cc-lb">MARKETS ON THIS AREA</p>' + (mk || '<p class="cc-why">No open markets matched yet.</p>') +
      (h.context ? '<p class="cc-why"><b>Context:</b> <a href="' + E(h.context.url) + '" target="_blank" rel="noopener">' + E(h.context.name) + ' daily assessments &rarr;</a> <small>(not in the score)</small></p>' : '') +   /* Dec 19 (owner) */
      '<button class="cc-more" data-full="' + E(h.id) + '">All evidence, local press and markets &rarr;</button>';
  }
  function pick(id) { SEL = id; map(); list(); brief(); }
  function draw(w) {
    ALL = (w.hotspots || []).concat(w.emerging || []);
    if (!SEL || !ALL.some(function (h) { return h.id === SEL; })) SEL = (ALL.slice().sort(function (a, b) { return b.score - a.score; })[0] || {}).id;
    tiles(w); map(); list(); brief();
    var u = document.getElementById('cc-upd'); if (u && w.updated) u.textContent = 'Updated ' + new Date(w.updated).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
  }
  root.addEventListener('click', function (e) {
    var f = e.target.closest('[data-full]');
    if (f) { var dot = document.querySelector('#wr-dots [data-h="' + f.getAttribute('data-full') + '"]'); if (dot) dot.dispatchEvent(new MouseEvent('click', { bubbles: true })); return; }
    var t = e.target.closest('[data-cc]'); if (t) { pick(t.getAttribute('data-cc'));
      try { gtag('event', 'intel_hub_area', { area: SEL, where: 'cc' }); } catch (x) {}
      if (innerWidth <= 900 && t.closest('#cc-dots')) document.getElementById('cc-brief').scrollIntoView({ behavior: 'smooth', block: 'start' }); }
  });
  root.addEventListener('keydown', function (e) { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('.cc-dot')) { e.preventDefault(); pick(e.target.getAttribute('data-cc')); } });
  function load() { fetch('/warroom.json?t=' + Date.now()).then(function (r) { return r.json(); }).then(draw).catch(function (e) { if (window.console) console.warn('Intel Hub map:', e); }); }
  load(); setInterval(load, 5 * 60 * 1000);
})();
