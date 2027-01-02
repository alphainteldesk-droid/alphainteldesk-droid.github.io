/* Live odds for 2027-dates.html. Data: calendar.json "year" (match_markets.py year_dates, make_gaps.py). */
(function () {
  var $ = function (i) { return document.getElementById(i); }, esc = function (s) { var d = document.createElement('div'); d.textContent = s == null ? '' : s; return d.innerHTML; };
  var NM = { polymarket: 'Polymarket', kalshi: 'Kalshi', alpha: 'Alpha Arcade' }, L = [].slice.call(document.querySelectorAll('.yd')), DAY = 864e5;
  var left = function (t) { var a = new Date(), b = new Date(t); a.setHours(0, 0, 0, 0); b.setHours(0, 0, 0, 0); var n = Math.round((b - a) / DAY); return n === 0 ? 'Today' : n === 1 ? 'Tomorrow' : 'In ' + n + ' days'; };
  function odds(x) { return (x.label ? '<small class="mu">' + esc(x.label) + '</small>' : '') + x.rows.map(function (r) {
    return '<div class="yd-r"><strong>' + esc(r.o) + '</strong><span>' + ['alpha', 'polymarket', 'kalshi'].filter(function (s) { return r.p[s] != null; }).map(function (s) {
      return '<a href="' + esc(x.url[s]) + '" target="_blank" rel="noopener"><b>' + Math.round(r.p[s]) + '¢</b> ' + NM[s] + '</a>'; }).join('') + '</span></div>'; }).join(''); }
  function draw(Y) { var next = null, now = Date.now();
    L.forEach(function (li) { var t = Date.parse(li.getAttribute('data-t')), x = Y[li.getAttribute('data-k')], o = li.querySelector('.yd-o'), past = now > t + DAY / 2;
      li.classList.toggle('past', past); if (!past && !next) next = li;
      if (past) o.innerHTML = '<p class="mu">Done</p>'; else if (x) o.innerHTML = odds(x); else if (/Loading/.test(o.textContent)) o.innerHTML = '<p class="mu">No live price right now</p>'; });
    if (next) { var k = next.querySelector('h3').cloneNode(true), m = k.querySelector('span'); if (m) m.remove();
      $('yd-x').innerHTML = '<span class="mu">Next up</span><strong>' + k.innerHTML.trim() + '</strong><span class="nm">' + (next.hasAttribute('data-est') ? 'Date to come' : left(Date.parse(next.getAttribute('data-t')))) + '</span>'; $('yd-x').hidden = false; } }
  function load() { fetch('/calendar.json?v=' + Date.now()).then(function (r) { return r.json(); }).then(function (d) { draw(d.year || {});
    $('yd-u').textContent = 'Odds updated ' + new Date(d.updated).toLocaleString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }) + ' ET'; }).catch(function () { draw({}); }); }
  $('yd-s').addEventListener('click', function () { var u = 'https://alphainteldesk.com/2027-dates.html', t = '2027 big dates, with live odds beside each one', b = this;
    if (navigator.share) { navigator.share({ title: t, url: u }).catch(function () {}); return; }
    window.open('https://x.com/intent/post?text=' + encodeURIComponent(t) + '&url=' + encodeURIComponent(u + '?utm_source=x&utm_medium=share'), '_blank', 'noopener'); b.blur(); });
  load(); setInterval(function () { if (!document.hidden) load(); }, 300000);
})();
