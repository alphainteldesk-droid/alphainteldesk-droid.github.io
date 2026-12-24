/* ALPHA + ALGORAND (Dec 23, 2026, James): the token and the ecosystem, plus the biggest fills and prices that haven't caught up. Reads /alpha_pulse.json (alpha_pulse.py, alpha_token.py).
   Same card look as the other Intel Hub boxes. A reading we don't have, or one older than a day, is left out: never a 0. */
(function () {
  var box = document.getElementById('wr-alpha');
  if (!box) return;
  var E = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var fd = function (d) { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }); };
  var usd = function (v) { return v >= 1e9 ? '$' + (v / 1e9).toFixed(2) + 'B' : v >= 1e6 ? '$' + (v / 1e6).toFixed(1) + 'M' : v >= 1e4 ? '$' + (v / 1e3).toFixed(1) + 'K' : '$' + Math.round(v).toLocaleString('en-US'); };
  var px = function (v) { return '$' + (v >= 1 ? v.toFixed(2) : v >= 0.01 ? v.toFixed(4) : v.toFixed(5)); };
  var ok = function (x) { return x && (!x.at || Date.now() / 1000 - x.at < 86400); };
  var chg = function (p, lab) { return p == null ? '' : '<em class="ap-c ' + (p > 0 ? 'up' : p < 0 ? 'dn' : '') + '">' + (p > 0 ? '+' : '') + p + '% <small>' + lab + '</small></em>'; };
  var tile = function (lab, big, sub) { return big == null ? '' : '<div class="sx-card ap-t"><span class="ap-l">' + lab + '</span><b class="ap-b">' + big + '</b>' + (sub || '') + '</div>'; };
  var small = function (t) { return '<small class="ap-s">' + t + '</small>'; };
  var row = function (lab, t) { t = t.filter(Boolean); return t.length ? '<p class="lb">' + lab + '</p><div class="sx-c ap-g' + (t.length === 3 ? ' ap-g3' : '') + '">' + t.join('') + '</div>' : ''; };
  function chart(pts, kind, aria, f) {   /* pts = [[label, value]] */
    var ph = innerWidth <= 760, W = ph ? 380 : 640, H = 170, v = pts.map(function (p) { return p[1]; }), mx = Math.max.apply(null, v), mn = kind === 'line' ? Math.min.apply(null, v) : 0, pad = (mx - mn) * 0.12 || mx * 0.1;
    mx += pad; if (kind === 'line') mn = Math.max(0, mn - pad);
    var X = function (i) { return 6 + (i + (kind === 'line' ? 0 : 0.5)) * (W - 12) / (kind === 'line' ? pts.length - 1 : pts.length); }, Y = function (x) { return 8 + (mx - x) / (mx - mn) * (H - 32); }, w = (W - 12) / pts.length * 0.7;
    return '<svg class="gp-ch" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + aria + '">' + (kind === 'line' ? '<polyline fill="none" stroke="#3fdbe6" stroke-width="2.2" points="' + pts.map(function (p, i) { return X(i).toFixed(1) + ',' + Y(p[1]).toFixed(1); }).join(' ') + '"/>' :
      pts.map(function (p, i) { return '<rect x="' + (X(i) - w / 2).toFixed(1) + '" y="' + Y(p[1]).toFixed(1) + '" width="' + w.toFixed(1) + '" height="' + (H - 24 - Y(p[1])).toFixed(1) + '" fill="' + (i === pts.length - 1 ? '#ffb347' : '#3fdbe6') + '"/>'; }).join('')) +
      (f ? '<text class="gp-v" x="8" y="' + (Y(v[0]) + (v[0] >= v[v.length - 1] ? 18 : -8)).toFixed(1) + '">' + f(v[0]) + '</text><text class="gp-v" x="' + (W - 8) + '" y="' + (Y(v[v.length - 1]) - 8).toFixed(1) + '" text-anchor="end">' + f(v[v.length - 1]) + '</text>' : '') +
      '<text x="6" y="' + (H - 6) + '">' + pts[0][0] + '</text><text x="' + (W - 6) + '" y="' + (H - 6) + '" text-anchor="end">' + pts[pts.length - 1][0] + '</text></svg>';
  }
  function draw(d) {
    var e = d.eco || {}, t = ok(e.token) ? e.token : null, a = ok(e.algo) ? e.algo : null, lk = ok(e.locked) ? e.locked : null, df = ok(e.defi) ? e.defi : null, u = e.usdc,
      hd = d.holders || {}, hs = hd.series || [], hw = hs.length >= 8 ? hs[hs.length - 8][1] : null, mo = new Date((d.updated || Date.now())).toLocaleDateString('en-US', { month: 'long', timeZone: 'America/New_York' });
    var tk = row('THE ALPHA TOKEN', [
      t && tile('PRICE', px(t.price), chg(t.ch24, '24 h')),
      t && t.ch7 != null && tile('7 DAYS', (t.ch7 > 0 ? '+' : '') + t.ch7 + '%', small('price change')),
      hd.n && tile('HOLDERS', hd.n.toLocaleString('en-US'), hw ? chg(Math.round((hd.n / hw - 1) * 1000) / 10, '7 days') : small('wallets')),
      t && t.liq && tile('IN TRADING POOLS', usd(t.liq), small('more = easier to trade'))]);
    var day = {}; if (t) (t.series || []).forEach(function (p) { day[new Date(p[0] * 1000).toISOString().slice(0, 10)] = p[1]; });
    var pd = Object.keys(day).sort().slice(-30).map(function (k) { return [fd(k), day[k]]; }), vd = (d.daily || []).slice(-30).map(function (p) { return [fd(p[0]), p[1]]; });
    var ch = pd.length >= 7 ? '<p class="lb">ALPHA PRICE, LAST ' + pd.length + ' DAYS</p>' + chart(pd, 'line', 'ALPHA token price by day', px) :   /* until there's a week of prices: volume */
      vd.length > 6 ? '<p class="lb">MONEY TRADED ON ALPHA ARCADE, BY DAY</p>' + chart(vd, 'bar', 'Alpha Arcade trading volume by day') : '';
    var ago = function (t) { var h = (Date.now() / 1000 - t) / 3600; return h < 1 ? Math.max(1, Math.round(h * 60)) + ' min ago' : Math.round(h) + ' h ago'; }, tr = d.trades || {};
    var SITE = { polymarket: 'POLY', kalshi: 'KALSHI' }, NMS = { polymarket: 'Polymarket', kalshi: 'Kalshi' };
    var bg = (tr.big || []).slice(0, 3).map(function (f) {   /* every fill has a buyer and a seller, so no "bought/sold"; no wallets */
      return '<div class="sx-m"><b>' + E(f.title) + '<small>' + (f.yes ? 'YES' : 'NO') + (f.outcome ? ' on ' + E(f.outcome) : '') + ' traded at ' + f.price + '&cent; &middot; ' + ago(f.t) + '</small></b><span><a class="s alpha" href="' + E(f.url) + '" target="_blank" rel="noopener">' + usd(f.usd) + '</a></span></div>'; }).join('');
    var cu = (d.catch_up || []).slice(0, 2).map(function (r) {
      return '<div class="sx-m"><b>' + E(r.title) + '<small><em style="font-style:normal;font-weight:700;color:' + (r.checked ? '#3ee88a">&#10003; Rules confirmed' : '#ffb347">1st rules check &#10003; &middot; 2nd pending') + '</em> &middot; ' + E(r.outcome) + ' &middot; no Alpha trade in ' + r.idle + ' days &middot; ' + NMS[r.site] + ' traded ' + usd(r.other_vol24) + ' today</small></b><span>' +
        '<a class="s alpha" href="' + E(r.url) + '" target="_blank" rel="noopener">ALPHA ' + Math.round(r.alpha) + '&cent;</a><a class="s ' + r.site + '" href="' + E(r.other_url) + '" target="_blank" rel="noopener">' + SITE[r.site] + ' ' + Math.round(r.other) + '&cent;</a></span></div>'; }).join('');
    var fills = bg ? '<p class="lb">BIGGEST ALPHA FILLS, LAST 24 HOURS</p>' + bg : '', catchup = cu ? '<p class="lb">ALPHA HASN&rsquo;T CAUGHT UP</p>' + cu + '<p class="gx-n">Could be a lagging or a leading market. Check each site&rsquo;s rules.</p>' : '';
    var app = row('ALPHA ARCADE, THE APP', [
      lk && tile('LOCKED IN MARKETS', usd(lk.usd), small('USDC in open markets')),
      d.month != null && tile(mo.toUpperCase() + ' SO FAR', usd(d.month), small('traded')),
      d.markets_live && tile('LIVE MARKETS', d.markets_live, small('open now'))]);
    var al = row('ALGORAND, THE NETWORK IT RUNS ON', [
      a && tile('ALGO PRICE', px(a.price), chg(a.ch24, '24 h')),
      a && a.cap && tile('ALGO VALUE', usd(a.cap), small('market cap')),
      df && tile('IN ALGORAND APPS', usd(df.usd), chg(df.ch30, '30 days')),
      u && u.usd && tile('USDC ON ALGORAND', usd(u.usd), chg(u.ch30, '30 days'))]);
    box.innerHTML = tk + app + al + ch + fills + catchup + '<div class="wr-li"><small>Token: <a href="https://allo.info/asset/2726252423" target="_blank" rel="noopener">allo.info</a> &middot; Data: Algorand blockchain, DefiLlama, CoinGecko. Not financial advice.</small></div>';
  }
  function load() {
    fetch('/alpha_pulse.json?t=' + Date.now()).then(function (r) { return r.json(); }).then(draw).catch(function () {
      if (!box.querySelector('.ap-t')) box.innerHTML = '<div class="wr-li"><small>Alpha data is updating. Check back in a few minutes.</small></div>'; });
  }
  load(); setInterval(load, 5 * 60 * 1000);
})();
