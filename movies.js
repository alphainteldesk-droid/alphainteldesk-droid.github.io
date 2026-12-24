/* MOVIES (Dec 23, 2026, James): one Intel Hub box. Reads /movies.json (movies.py): what traders expect, from the
   markets' own prices. No Rotten Tomatoes data. A new movie market shows up by itself. Refreshes every 5 minutes. */
(function () {
  var mb = document.getElementById('wr-movie');
  if (!mb) return;
  var E = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var ORD = ['alpha', 'kalshi', 'polymarket'], NAME = { alpha: 'ALPHA', kalshi: 'KALSHI', polymarket: 'POLY' }, FULL = { alpha: 'Alpha Arcade', kalshi: 'Kalshi', polymarket: 'Polymarket' },
      COL = { alpha: '#ffb347', kalshi: '#3ddc84', polymarket: '#7d9bff' };
  var D = null, ALL = false, HOME = !document.body.classList.contains('ih-page');   // Dec 24 (James): also a tab on the front page: shorter there, the rest is on the Intel Hub
  var day = function (t) { return t ? new Date(t).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'America/New_York' }) : ''; };
  var fday = function (d) { return day(d + 'T17:00:00Z'); }, ref = function (f) { return (f.sites.kalshi || f.sites[Object.keys(f.sites)[0]]).mid; };
  var chip = function (s, url, txt) { return '<a class="s ' + s + '" href="' + E(url) + '" target="_blank" rel="noopener">' + NAME[s] + ' ' + txt + '</a>'; };
  var pct = function (p) { return Math.round(p) + '&cent;'; };
  var live = function (t) { return !t || new Date(t) > Date.now(); };
  var foot = function () { return '<div class="wr-li"><small>Built from each site&rsquo;s market prices' + (D.updated ? ', updated ' + new Date(D.updated).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : '') +
    '. Always check each site&rsquo;s rules before you trade. Not financial advice.</small></div>'; };
  function movies() {
    var sc = (D.scores || []).filter(function (f) { return live(f.close); }), bx = (D.box || []).filter(function (b) { return live(b.close); }), n = HOME ? 5 : ALL ? 10 : 7;
    if (!sc.length && !bx.length) { mb.innerHTML = '<div class="wr-li"><small>No movie markets are open right now.</small></div>'; return; }
    var used = ORD.filter(function (s) { return sc.some(function (f) { return f.sites[s]; }); });
    var rows = sc.slice(0, n).map(function (f) {
      var ss = ORD.filter(function (s) { return f.sites[s]; }), thin = ss.some(function (s) { return f.sites[s].thin; });
      var tr = ss.map(function (s, i) { var r = f.sites[s], y = (i + 1) / (ss.length + 1) * 100, c = COL[s];
        return (r.edge ? '' : '<i class="l" style="left:' + r.lo + '%;width:' + Math.max(1, r.hi - r.lo) + '%;top:' + y + '%;background:' + c + '"></i>') + '<i class="d" style="left:' + Math.min(100, r.mid) + '%;top:' + y + '%;background:' + c + '"></i>'; }).join('');
      var lab = f.film + ': ' + ss.map(function (s) { return FULL[s] + ' ' + f.sites[s].mid; }).join(', ');
      return '<div class="sx-m mv-r"><b>' + E(f.film) + '<small>' + (f.was != null && Math.abs(f.was - ref(f)) >= 2 ? '<em class="mv-ch ' + (ref(f) > f.was ? 'up' : 'dn') + '">' + (ref(f) > f.was ? '&#9650;' : '&#9660;') + ' was ' + f.was + ' on ' + fday(f.was_day) + '</em> &middot; ' : '') + 'Settles ' + day(f.close) + (thin ? ' &middot; thin market' : '') + '</small></b><div class="mv-t" role="img" aria-label="' + E(lab) + '"><i class="f"></i>' + tr + '</div><span>' +
        ss.map(function (s) { var r = f.sites[s]; return chip(s, r.url, (r.edge === 'below' ? 'under ' : r.edge === 'above' ? 'over ' : '') + r.mid); }).join('') + '</span></div>'; }).join('');
    var box = bx.slice(0, n).map(function (b) {
      return '<div class="sx-m"><b>' + E(b.film) + '<small>' + E(b.what) + ' &middot; settles ' + day(b.close) + (b.thin ? ' &middot; thin market' : '') + '</small></b><span><b>' + E(b.pick) + '</b>' + chip(b.site, b.url, pct(b.p)) + '</span></div>'; }).join('');
    var rs = HOME ? [] : (D.results || []).slice().reverse(), miss = rs.length ? Math.round(rs.reduce(function (t, r) { return t + Math.abs(r.exp - r.final); }, 0) / rs.length) : 0;
    var rec = rs.length ? '<p class="lb">HOW DID TRADERS DO?</p>' + rs.slice(0, 3).map(function (r) { return '<div class="sx-m"><b>' + E(r.film) + '<small>Settled ' + day(r.close) + '</small></b><span><b>Expected ' + r.exp + ' &middot; Got ' + r.final + '</b></span></div>'; }).join('') +
      (rs.length > 2 ? '<p class="gx-n">Off by ' + miss + ' points on average over ' + rs.length + ' movies. Expected = two days before.</p>' : '') : '';
    mb.innerHTML = (rows ? '<p class="lb">ROTTEN TOMATOES SCORE &middot; WHAT TRADERS EXPECT</p><div class="gp-k">' + used.map(function (s) { return '<span><i style="background:' + COL[s] + '"></i>' + FULL[s] + '</span>'; }).join('') +
        '<span>Dot = best guess</span><span>Line = likely range</span><span>Dashed = 60 (&ldquo;Fresh&rdquo;)</span></div>' + rows +
        '<div class="mv-ax"><b></b><span>' + [0, 20, 40, 60, 80, 100].map(function (v) { return '<i style="left:' + v + '%">' + v + '</i>'; }).join('') + '</span><b></b></div>' : '') +
      (box ? '<p class="lb">WEEKEND BOX OFFICE &middot; WHAT TRADERS THINK IS MOST LIKELY</p>' + box : '') + rec +
      (HOME ? '<a class="wr-li" href="/intel-hub.html#movies"><small>SEE EVERY MOVIE &rarr;</small></a>' : sc.length > 7 || bx.length > 7 ? '<button class="gp-more">' + (ALL ? 'Show the top 7 only' : 'Show the top 10') + '</button>' : '') +
      (HOME ? '' : '<details class="ih-ex"><summary>WHAT IS THIS?</summary><p class="gp-x"><b>Best guess</b>: the score where the odds cross 50%.</p><p class="gp-x"><b>Likely range</b>: where the odds cross 75% and 25%.</p>' +
      '<p class="gp-x"><b>&cent;</b>: the chance traders give it. 44&cent; = 44%.</p><p class="gp-x"><b>This is a forecast</b>, not the current Rotten Tomatoes score.</p></details>') + foot();
    var b = mb.querySelector('.gp-more'); if (b) b.onclick = function () { ALL = !ALL; movies(); };
  }
  function load() {
    fetch('/movies.json?t=' + Date.now()).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (d) { D = d; movies(); }).catch(function () {
      if (!D) mb.innerHTML = '<div class="wr-li"><small>This arrives with the next update (within 20 minutes).</small></div>'; });
  }
  load(); setInterval(load, 5 * 60 * 1000);
})();
