/* ALPHA ARCADE PULSE (Dec 19, 2026, James): the Intel Hub's Alpha Arcade box. Reads /alpha_pulse.json (alpha_pulse.py).
   Same card look as Shipping Traffic (sx-*), so the hub stays one style. Refreshes every 5 minutes. */
(function () {
  var box = document.getElementById('wr-alpha');
  if (!box) return;
  var E = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var usd = function (v) { v = +v || 0; return v >= 1e6 ? '$' + (v / 1e6).toFixed(2) + 'M' : v >= 1e4 ? '$' + (v / 1e3).toFixed(1) + 'K' : '$' + Math.round(v).toLocaleString('en-US'); };
  var pc = function (a, b) { return b ? Math.round((a / b - 1) * 100) : null; };
  var fd = function (d) { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }); };
  function spark(vals, col) {
    if (vals.length < 2) return '';
    var mx = Math.max.apply(null, vals) * 1.1 || 1, w = 100 / vals.length;
    return '<svg class="sx-sp" viewBox="0 0 100 42" preserveAspectRatio="none" aria-hidden="true">' + vals.map(function (v, i) {
      var h = Math.max(0.8, v / mx * 38);
      return '<rect x="' + (i * w + w * 0.15).toFixed(2) + '" y="' + (40 - h).toFixed(2) + '" width="' + (w * 0.7).toFixed(2) + '" height="' + h.toFixed(2) + '" fill="' + (i === vals.length - 1 ? '#ffb347' : col) + '"/>';
    }).join('') + '</svg>';
  }
  function chg(p, lab) {
    return p == null ? '' : '<em class="' + (p >= 10 ? 'up' : p <= -10 ? 'dn' : '') + '">' + (p > 0 ? '+' : '') + p + '%<small>' + lab + '</small></em>';
  }
  function draw(d) {
    var daily = d.daily || [], vals = daily.map(function (x) { return x[1]; });
    var full = daily.slice(0, -1).slice(-7), avg = full.length ? full.reduce(function (a, x) { return a + x[1]; }, 0) / full.length : 0;
    var tr = d.trades, hd = d.holders || {}, hs = hd.series || [];
    var hwk = hs.length >= 8 ? hs[hs.length - 8][1] : null;
    var ax = daily.length > 1 ? '<div class="sx-ax"><span>' + fd(daily[0][0]) + '</span><span>today</span></div>' : '';
    /* compact: four tiles in one row (two on phones) so the box fits beside Shipping and GPU */
    var tile = function (lab, big, sub, extra) { return '<div class="sx-card ap-t"><span class="ap-l">' + lab + '</span><b class="ap-b">' + big + '</b>' + (sub || '') + (extra || '') + '</div>'; };
    var cp = function (p, lab) { return p == null ? '' : '<em class="ap-c ' + (p >= 10 ? 'up' : p <= -10 ? 'dn' : '') + '">' + (p > 0 ? '+' : '') + p + '% <small>' + lab + '</small></em>'; };
    var cards = [
      tile('VOLUME 24H', usd(d.vol24), cp(pc(d.vol24, avg), 'vs 7-day avg'), '<small class="ap-s">' + (d.markets_traded24 || 0) + ' of ' + (d.markets_live || 0) + ' markets traded</small>'),
      tile('VOLUME 7 DAYS', usd(d.vol7), cp(d.vol7_prev ? pc(d.vol7, d.vol7_prev) : null, 'vs week before'), spark(vals, '#3fdbe6')),
      tile('TRADES 24H', tr ? tr.fills.toLocaleString('en-US') : '&ndash;', '<small class="ap-s">' + (tr ? 'orders filled on-chain' : 'first reading soon') + '</small>'),
      tile('ALPHA HOLDERS', hd.n ? hd.n.toLocaleString('en-US') : '&ndash;', hd.n && hwk ? cp(Math.round((hd.n / hwk - 1) * 1000) / 10, 'in 7 days') : '',
        '<small class="ap-s">' + (hd.n ? '<a href="https://allo.info/asset/2726252423" target="_blank" rel="noopener">allo.info &rarr;</a>' : 'first reading soon') + '</small>')
    ].join('');
    var busiest = d.top24 ? '<a class="sx-q ap-q" href="' + E(d.top24.url) + '" target="_blank" rel="noopener">Busiest today: ' + E(d.top24.title) + ' <b>' + usd(d.top24.vol) + '</b> &rarr;</a>' : '';
    var SITE = { alpha: 'ALPHA', polymarket: 'POLY', kalshi: 'KALSHI' };
    var rows = (d.map || []).slice(0, 0)   /* Dec 19 (James): left out so the box fits; still in alpha_pulse.json */.map(function (r) {
      var ps = { alpha: r.alpha, polymarket: r.polymarket, kalshi: r.kalshi }, urls = { alpha: r.url, polymarket: (r.urls || {}).polymarket, kalshi: (r.urls || {}).kalshi };
      var oth = [r.polymarket, r.kalshi].filter(function (v) { return v != null; });
      var gap = r.alpha != null && oth.length ? Math.max.apply(null, oth.map(function (v) { return Math.abs(v - r.alpha); })) : 0;
      return '<div class="sx-m"><b>' + E(r.title) + '<small>' + E(r.area) + ' &middot; heat ' + r.score + ' &middot; ' +
        (r.vol24 ? usd(r.vol24) + ' traded in 24 h' : 'no trades in 24 h') + (r.outcome && r.outcome !== 'Yes' ? ' &middot; ' + E(r.outcome) : '') +
        (gap >= 3 ? (r.idle_days != null && r.idle_days > 5 ? ' &middot; <i class="ap-df ap-id">NO ALPHA TRADE IN ' + Math.floor(r.idle_days) + ' DAYS</i>' : ' &middot; <i class="ap-df">PRICES DIFFER ' + Math.round(gap) + '&cent;</i>') : '') + '</small></b><span>' +
        ['alpha', 'polymarket', 'kalshi'].filter(function (s) { return ps[s] != null && urls[s]; }).map(function (s) {
          return '<a class="s ' + s + '" href="' + E(urls[s]) + '" target="_blank" rel="noopener">' + SITE[s] + ' ' + Math.round(ps[s]) + '&cent;</a>';
        }).join('') + '</span></div>';
    }).join('');
    var ago = function (t) { var h = (Date.now() / 1000 - t) / 3600; return h < 1 ? Math.max(1, Math.round(h * 60)) + ' min ago' : Math.round(h) + ' h ago'; };
    /* Dec 19 (James): the biggest fills on Alpha in the last 24 hours (no wallets) */
    var bg = ((tr && tr.big) || []).slice(0, 3).map(function (f) {
      return '<div class="sx-m"><b>' + E(f.title) + '<small>' + (f.yes ? 'YES' : 'NO') + (f.outcome ? ' on ' + E(f.outcome) : '') +   /* Dec 19 (checked on-chain): every fill has a buyer and a seller, so no "bought/sold" */
        ' traded at ' + f.price + '&cent; &middot; ' + ago(f.t) + '</small></b><span><a class="s alpha" href="' + E(f.url) + '" target="_blank" rel="noopener">' + usd(f.usd) + '</a></span></div>';
    }).join('');
    /* Dec 19 (James): Alpha prices that haven't moved while the same market keeps trading elsewhere */
    var NMS = { polymarket: 'Polymarket', kalshi: 'Kalshi' };
    var cu = (d.catch_up || []).slice(0, 2).map(function (r) {
      return '<div class="sx-m"><b>' + E(r.title) + '<small><em style="font-style:normal;font-weight:700;color:' + (r.checked ? '#3ee88a">&#10003; Rules confirmed' : '#ffb347">1st rules check &#10003; &middot; 2nd pending') + '</em> &middot; ' + E(r.outcome) + ' &middot; no Alpha trade in ' + r.idle + ' days &middot; ' + NMS[r.site] + ' traded ' + usd(r.other_vol24) + ' today</small></b><span>' +
        '<a class="s alpha" href="' + E(r.url) + '" target="_blank" rel="noopener">ALPHA ' + Math.round(r.alpha) + '&cent;</a>' +
        '<a class="s ' + r.site + '" href="' + E(r.other_url) + '" target="_blank" rel="noopener">' + SITE[r.site] + ' ' + Math.round(r.other) + '&cent;</a></span></div>';
    }).join('');
    box.innerHTML = '<div class="sx-c ap-g">' + cards + '</div>' + busiest +
      (bg ? '<p class="lb">BIGGEST ALPHA FILLS, LAST 24 HOURS</p>' + bg : '') +
      (cu ? '<p class="lb">ALPHA HASN&rsquo;T CAUGHT UP</p>' + cu +
        '<p class="gx-n">Could be a lagging or a leading market, and room for a limit order. Check each site&rsquo;s rules.</p>' : '') +
      (rows ? '<p class="lb">ALPHA MARKETS ON THE HEAT MAP</p>' + rows +
        '' : '') +
      '<div class="wr-li"><small>USDC, all markets incl. sports, hourly. Trades = on-chain fills, not order placements or cancels. No wallets shown. Not financial advice.</small></div>';
  }
  function load() {
    fetch('/alpha_pulse.json?t=' + Date.now()).then(function (r) { return r.json(); }).then(draw).catch(function () {
      box.innerHTML = '<div class="wr-li"><small>Alpha Arcade data is updating. Check back in a few minutes.</small></div>';
    });
  }
  load();
  setInterval(load, 5 * 60 * 1000);
})();
