/* Alpha Intel Desk: shared parts of the redesigned pages (Dec 26, 2026): news ticker, heat map, price bars, line charts, share menu. */
(typeof window === 'undefined' ? global : window).AID = (function () {
  var A = {}, ET = 'America/New_York', E = A.esc = function (t) { return String(t == null ? '' : t).replace(/[&<>"']/g, function (x) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[x]; }); };
  A.$ = function (id) { return document.getElementById(id); };
  A.url = function (u) { return /^https?:\/\//i.test(u || '') ? E(u) : '#'; };
  A.get = function (f) { return fetch(f + '?v=' + Date.now()).then(function (r) { if (!r.ok) throw new Error(f + ' ' + r.status); return r.json(); }); };
  A.NM = { polymarket: 'Polymarket', kalshi: 'Kalshi', alpha: 'Alpha Arcade' };
  A.c = function (v) { return v == null ? '–' : (Math.round(v * 10) / 10).toFixed(1) + '¢'; };
  A.usd = function (v) { v = +v || 0; return '$' + (v >= 1e6 ? (v / 1e6).toFixed(1) + 'M' : v >= 1e4 ? Math.round(v / 1e3) + 'K' : Math.round(v).toLocaleString('en-US')); };
  A.day = function (d, y) { return new Date(d).toLocaleDateString('en-US', y ? { timeZone: ET, month: 'short', day: 'numeric', year: 'numeric' } : { timeZone: ET, month: 'short', day: 'numeric' }); };
  A.time = function (d) { return new Date(d).toLocaleTimeString('en-US', { timeZone: ET, hour: 'numeric', minute: '2-digit' }).replace(/\u202f/g, ' ') + ' ET'; };
  A.key = function (g) { var t = g.title + '|' + g.outcome, h = 5381; for (var k = 0; k < t.length; k++) h = ((h * 33) ^ t.charCodeAt(k)) >>> 0; return h.toString(36); };
  /* the one gap both pages feature: the largest after-fee gap whose rules we read on both sites, with $100 or more to fill */
  A.best = function (gaps) { return (gaps || []).filter(function (g) { return !g.inline && g.checked && g.fill && g.fill.usd >= 100; }).sort(function (a, b) { return b.net - a.net || b.fill.usd - a.fill.usd; })[0]; };
  A.mins = function (d) { return Math.max(0, Math.round((Date.now() - Date.parse(d)) / 60000)); };
  A.vol = function (s, v) { v = +v || 0; var n = v >= 1e6 ? (v / 1e6).toFixed(1) + 'M' : v >= 1e4 ? Math.round(v / 1e3) + 'K' : Math.round(v).toLocaleString('en-US'); return s === 'kalshi' ? n + ' contracts' : '$' + n; };
  A.dash = function (s) { return String(s).replace('-', '–') + '¢'; };

  /* Dec 26 (owner): the live odds beside a headline. Which market fits is worked out by news_odds.py */
  A.odds = function (o, quiet) { return !o || o.p == null || !A.NM[o.site] ? '' : '<a class="od" href="' + A.url(o.url) + '" target="_blank" rel="noopener"' + (quiet ? ' tabindex="-1"' : '') + ' title="' + E(o.t + ' ' + Math.round(o.p) + '¢ on ' + A.NM[o.site]) + '">' + E(o.t) + ' <strong>' + Math.round(o.p) + '¢</strong></a>'; };

  /* ---- news ticker: a red BREAKING tag in front of each story that is 30 minutes old or less ---- */
  A.ticker = function (box) {
    if (!box) return;
    box.innerHTML = '<strong>Latest</strong><div class="nw-v"><div class="nw-r"></div></div>';
    var last = '';
    /* Dec 27 (owner): red only while a story is 30 minutes old or less; checked every 15 seconds, and a story with a time in the future never counts */
    /* Dec 27: CNBC sent out a Dec 23 story again as new. An address dated 2+ days ago is never "breaking" */
    function again(u) { var m = /\/(20\d\d)\/(\d\d)\/(\d\d)\//.exec(u || ''); return !!m && Date.now() - Date.UTC(+m[1], m[2] - 1, +m[3]) > 2 * 864e5; }
    function fresh(t) { var a = Date.now() - t; return a >= -6e4 && a <= 30 * 6e4; }
    function label() { [].forEach.call(box.querySelectorAll('.nw-r a'), function (a) { a.classList.toggle('hot', fresh(+a.getAttribute('data-t'))); });      // Dec 27 (owner): as on the old site, only the word BREAKING is red, in a small tag in front of its own story
      }
    function load() {
      A.get('/desk.json').then(function (d) {
        var n = (d.news || []).filter(function (x) { return x.title && /^https?:/.test(x.url || ''); }).sort(function (a, b) { return Date.parse(b.time) - Date.parse(a.time); }).slice(0, 12);      // Dec 27 (owner): headlines only here, no markets
        if (!n.length) return;
        label();
        var k = n.map(function (x) { return x.url; }).join(); if (k === last) return; last = k;
        var row = function (t) { return n.map(function (x) { return '<a data-t="' + (again(x.url) ? 0 : Date.parse(x.time) || 0) + '" href="' + A.url(x.url) + '" target="_blank" rel="noopener"' + (t ? ' tabindex="-1"' : '') + '><b><i>BREAKING &middot; </i>' + E(x.src) + '</b>' + E(x.title) + '</a>'; }).join(''); };
        box.querySelector('.nw-r').innerHTML = '<span>' + row(0) + '</span><span aria-hidden="true">' + row(1) + '</span>'; label(); box.hidden = false;
      }).catch(function () { if (!last) box.hidden = true; });
    }
    load(); setInterval(load, 5 * 60000); setInterval(label, 15000);
  };

  /* ---- world clocks: list = [[city, time zone]]. Homepage, and under the news on the Intel Hub (owner, Dec 27) ---- */
  /* list = [[city, time zone, longitude]], west to east. On wide screens the sun and moon ride above the cities (owner's World Bar, back Dec 27):
     the sun over the place where it is noon now, the moon over the place where it is overhead, drawn in its real phase. Phones get a small sun or moon per city */
  /* say (Jan 2, 2027, owner: "anything else functional"): say(city) gives a second line for each city, and the strip becomes stacked cells */
  A.clocks = function (box, list, say) { if (!box) return; if (say) box.classList.add('rich'); box.classList.add('sky');
    var SUN = '<svg viewBox="0 0 22 22" width="22" height="22" aria-hidden="true"><g stroke="#ffb703" stroke-width="1.8" stroke-linecap="round"><path d="M11 1.5v2.500M11 18v2.500M1.500 11H4M18 11h2.500M4.300 4.300l1.700 1.700M16 16l1.700 1.700M4.300 17.700L6 16M16 6l1.700-1.700"/></g><circle cx="11" cy="11" r="5" fill="#ffb703"/></svg>'.replace(/\.(\d)00/g, '.$1');
    function moon(ph, z) { var c = Math.cos(2 * Math.PI * ph), rx = (9 * Math.abs(c)).toFixed(2), wax = ph < .5, inn = (c > 0) === wax ? 0 : 1, lit = (1 - c) / 2;
      return '<svg viewBox="0 0 22 22" width="' + z + '" height="' + z + '" aria-hidden="true"><circle cx="11" cy="11" r="9" fill="#1e2a3a" stroke="#8ea6bf" stroke-width="1.2"/>' + (lit < .01 ? '' : lit > .99 ? '<circle cx="11" cy="11" r="9" fill="#e7eaf0"/>' : '<path fill="#e7eaf0" d="M11,2 A9,9 0 0 ' + (wax ? 1 : 0) + ' 11,20 A' + rx + ',9 0 0 ' + inn + ' 11,2Z"/>') + '</svg>'; }
    function go() { var now = new Date(), sl = (12 - now.getUTCHours() - now.getUTCMinutes() / 60) * 15, ph = ((now - Date.UTC(2000, 0, 6, 18, 14)) / 864e5) % 29.530589 / 29.530589;
      box.innerHTML = list.map(function (z) { var h = +now.toLocaleTimeString('en-GB', { timeZone: z[1], hour: '2-digit', hour12: false }).slice(0, 2), day = h >= 7 && h < 18;
        return '<span><i class="dn">' + (day ? SUN : moon(ph, 16)) + '</i><span class="mu">' + z[0] + '</span> <strong>' + now.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: z[1] }) + '</strong>' + (say ? '<small>' + (say(z[0]) || '&nbsp;') + '</small>' : '') + '</span>'; }).join('') + '<em class="s1">' + SUN + '</em><em class="s2">' + moon(ph, 20) + '</em>';
      var c = [].map.call(box.querySelectorAll(':scope > span'), function (e) { return e.offsetLeft + e.offsetWidth / 2; }), L = list.map(function (z) { return z[2]; }), n = L.length - 1, top = box.children[0].offsetTop, row = [].every.call(box.querySelectorAll(':scope > span'), function (e) { return e.offsetTop === top; });
      box.classList.toggle('nosky', !row);      // the cities wrapped onto two lines: no line to ride on
      function X(o) { o = ((o + 540) % 360 + 360) % 360 - 180; for (var i = 0; i < n; i++) if (o >= L[i] && o <= L[i + 1]) return c[i] + (c[i + 1] - c[i]) * (o - L[i]) / (L[i + 1] - L[i]);
        var past = o > L[n] ? o - L[n] : o + 360 - L[n], f = past / (360 - L[n] + L[0]), e = 14; return f < .5 ? c[n] + (box.clientWidth - e - c[n]) * f * 2 : e + (c[0] - e) * (f - .5) * 2; }      // over the Pacific
      var s = X(sl), m = X(sl - ph * 360); if (Math.abs(m - s) < 26) m = s + (ph < .5 ? -26 : 26); m = Math.max(12, Math.min(box.clientWidth - 12, m));
      var a = box.querySelector('.s1'), b = box.querySelector('.s2'); a.style.left = s + 'px'; b.style.left = m + 'px'; a.title = 'It is about noon under the sun right now'; b.title = 'The moon, ' + Math.round((1 - Math.cos(2 * Math.PI * ph)) / 2 * 100) + '% lit'; }
    A.clocks.go = go; go(); setInterval(go, 15000); addEventListener('resize', function () { clearTimeout(go.t); go.t = setTimeout(go, 200); }); if (document.fonts && document.fonts.ready) document.fonts.ready.then(go); };

  /* US stock market, regular hours 9:30 AM to 4 PM ET. Holidays and early closes: NYSE's own 2026-2027 calendar (nyse.com). Add 2028 before Dec 2027 */
  var OFF = '2026-12-25 2027-01-01 2027-01-18 2027-02-15 2027-03-26 2027-05-31 2027-06-18 2027-07-05 2027-09-06 2027-11-25 2027-12-24'.split(' '), HALF = ['2027-11-26'];
  A.stocks = function (now) { now = now || new Date(); var p = {}; new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(now).forEach(function (x) { p[x.type] = x.value; });
    var t = +p.hour * 60 + +p.minute, d = new Date(p.year + '-' + p.month + '-' + p.day + 'T12:00:00Z'), k = function (x) { return x.toISOString().slice(0, 10); }, on = function (x) { var w = x.getUTCDay(); return w > 0 && w < 6 && OFF.indexOf(k(x)) < 0; }, end = HALF.indexOf(k(d)) >= 0 ? 780 : 960;
    if (k(d) > '2027-12-31') return null;
    if (on(d) && t >= 570 && t < end) return { open: true, min: end - t };
    var m = 0; if (on(d) && t < 570) m = 570 - t; else { m = 1440 - t + 570; d.setUTCDate(d.getUTCDate() + 1); while (!on(d)) { m += 1440; d.setUTCDate(d.getUTCDate() + 1); } }
    var utc = function (x) { return Math.round((new Date(x.toLocaleString('en-US', { timeZone: 'America/New_York' })) - new Date(x.toLocaleString('en-US', { timeZone: 'UTC' }))) / 6e4); };
    return { open: false, min: m + utc(now) - utc(new Date(+now + m * 6e4)) }; };      // a clock change in between moves the bell by an hour

  /* Other stock markets, regular hours in local time (Jan 2, 2027). o = sessions in minutes, off = weekdays closed in 2027, half = early closes [date, minute].
     Checked against several published 2027 holiday lists. skip = days the lists disagree on: nothing is shown. Add 2028 before Dec 2027 */
  var EX = {
    'New York': { z: 'America/New_York', o: [[570, 960]], off: OFF.join(' '), half: { '2027-11-26': 780 } },
    'London': { z: 'Europe/London', o: [[480, 990]], off: '2027-01-01 2027-03-26 2027-03-29 2027-05-03 2027-05-31 2027-08-30 2027-12-27 2027-12-28', half: { '2027-12-24': 750, '2027-12-31': 750 } },
    'Rome': { z: 'Europe/Rome', o: [[540, 1050]], off: '2027-01-01 2027-03-26 2027-03-29', skip: '2027-12-23 2027-12-24 2027-12-30 2027-12-31' },
    'Hong Kong': { z: 'Asia/Hong_Kong', o: [[570, 720], [780, 960]], off: '2027-01-01 2027-02-08 2027-02-09 2027-03-26 2027-03-29 2027-04-05 2027-05-13 2027-06-09 2027-07-01 2027-09-16 2027-10-01 2027-10-08 2027-12-27', half: { '2027-02-05': 720, '2027-12-24': 720, '2027-12-31': 720 } },
    'Tokyo': { z: 'Asia/Tokyo', o: [[540, 690], [750, 930]], off: '2027-01-01 2027-01-11 2027-02-11 2027-02-23 2027-03-22 2027-04-29 2027-05-03 2027-05-04 2027-05-05 2027-07-19 2027-08-11 2027-09-20 2027-09-23 2027-10-11 2027-11-03 2027-11-23 2027-12-31' },
    'Sydney': { z: 'Australia/Sydney', o: [[600, 960]], off: '2027-01-01 2027-01-26 2027-03-26 2027-03-29 2027-06-14 2027-12-27 2027-12-28', half: { '2027-12-24': 850, '2027-12-31': 850 } } };
  A.exchange = function (city, now) { var x = EX[city]; if (!x) return null; var p = {}; new Intl.DateTimeFormat('en-US', { timeZone: x.z, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(now || new Date()).forEach(function (q) { p[q.type] = q.value; });
    var t = +p.hour * 60 + +p.minute, d = new Date(p.year + '-' + p.month + '-' + p.day + 'T12:00:00Z'), k = function (q) { return q.toISOString().slice(0, 10); }, on = function (q) { var w = q.getUTCDay(); return w > 0 && w < 6 && x.off.indexOf(k(q)) < 0; };
    if (k(d) < '2027-01-01' || k(d) > '2027-12-30' || (x.skip || '').indexOf(k(d)) >= 0) return null;
    if (on(d)) { var end = (x.half || {})[k(d)] || x.o[x.o.length - 1][1];
      for (var i = 0; i < x.o.length; i++) { if (t >= x.o[i][0] && t < Math.min(end, x.o[i][1])) return { open: true, left: end - t }; if (t < x.o[i][0] && x.o[i][0] < end) return { open: false, lunch: i > 0, inn: x.o[i][0] - t }; } }
    var n = 0; do { d.setUTCDate(d.getUTCDate() + 1); n++; } while (!on(d)); return { open: false, inn: n * 1440 - t + x.o[0][0], day: d.toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' }) }; };

  /* ---- heat map: calm blue to hot red, 0 to 100. The scores come from warroom.json ---- */
  var ST = [[0, 84, 160, 255], [25, 47, 195, 234], [50, 243, 207, 69], [75, 255, 138, 51], [100, 226, 44, 34]];
  A.heat = function (v, o) { v = Math.max(0, Math.min(100, v)); var i = 0; while (i < 3 && v > ST[i + 1][0]) i++;
    var p = ST[i], q = ST[i + 1], k = (v - p[0]) / (q[0] - p[0]); return 'rgba(' + [1, 2, 3].map(function (j) { return Math.round(p[j] + (q[j] - p[j]) * k); }).join(',') + ',' + (o == null ? 1 : +o.toFixed(3)) + ')'; };
  A.level = function (h) { return ({ CALM: 'Calm', ACTIVE: 'Active', ELEVATED: 'Elevated', HOT: 'Hot' })[h.level] || (h.score >= 75 ? 'Hot' : h.score >= 50 ? 'Elevated' : h.score >= 25 ? 'Active' : 'Calm'); };
  var SHORT = { ukraine: ['Ukraine & Russia', 'r'], korea: ['Korea', 'l'], levant: ['Israel & Gaza', 'l'], caribbean: ['Venezuela', 'r'], cuba: ['Cuba', 'r'], gulf: ['Iran & Gulf', 'b'], taiwan: ['Taiwan', 'l'], southasia: ['India & Pakistan', 'r'], redsea: ['Red Sea & Yemen', 'r'], horn: ['Sudan', 'l'], nigeria: ['Nigeria', 'l'] };
  A.map = function (box, hs, sel, pick) {
    var glow = function (v, k) { return 'radial-gradient(closest-side,' + A.heat(v * 1.12, .96 * k) + ' 0%,' + A.heat(v, .82 * k) + ' 24%,' + A.heat(v * .68, .6 * k) + ' 48%,' + A.heat(v * .36, .32 * k) + ' 72%,' + A.heat(0, 0) + ' 100%)'; };
    var pts = hs.map(function (h) { return { h: h, v: h.score, x: ((h.lon + 180) / 360 * 1000 - 150) / 7.8, y: ((80 - h.lat) / 138 * 383 + 8) / 4.28 }; }), bl = [];
    pts.forEach(function (d) { var v = d.v, w = 8 + v * .2; if (v <= 0) return;
      [[0, 0, 1.55, 1.25, -12, .55], [w * .3, -w * .12, .95, 1.5, 18, .55], [0, 0, .9, 1, 0, 1]].forEach(function (s) {
        bl.push([(s[2] > 1 ? 0 : s[2] < .93 ? 200 : 100) + v, '<div class="hm-g" style="left:' + (d.x + s[0]).toFixed(2) + '%;top:' + (d.y + s[1]).toFixed(2) + '%;width:' + (w * s[2]).toFixed(2) + '%;aspect-ratio:' + s[3] + ';--r:' + s[4] + 'deg;background:' + glow(v * (s[2] > 1 ? .62 : 1), s[5] * Math.min(1, .45 + v / 60)) + '"></div>']); }); });
    bl.sort(function (a, b) { return a[0] - b[0]; });
    var act = document.activeElement, keep = act && box.contains(act) && act.getAttribute('data-h');
    box.innerHTML = '<img src="/heat-base.svg?v=1" alt="World map">' + bl.map(function (b) { return b[1]; }).join('') + '<img src="/heat-top.svg?v=1" alt="">' + pts.map(function (d) {
      var n = SHORT[d.h.id] || [d.h.name.split(/,| &/)[0], d.x > 75 ? 'l' : 'r'];
      return '<button type="button" class="hm-d" data-h="' + E(d.h.id) + '" aria-pressed="' + (d.h.id === sel) + '" aria-label="' + E(d.h.name + ', ' + d.v + ' out of 100, ' + A.level(d.h)) + '" style="left:' + d.x.toFixed(2) + '%;top:' + d.y.toFixed(2) + '%;--c:' + A.heat(d.v) + '"><i>' + d.v + '</i><em class="' + n[1] + '">' + E(n[0]) + '</em></button>'; }).join('');
    box.onclick = function (e) { var b = e.target.closest('[data-h]'); if (b) pick(b.getAttribute('data-h')); };
    if (keep) { var f = box.querySelector('[data-h="' + keep + '"]'); if (f) f.focus(); }
  };

  /* ---- how often each price band paid, with a white line where it had to be to break even ---- */
  A.bars = function (bp) {
    return '<p class="mu sm" style="margin:0">Bar: how often it paid. White line: how often it had to pay to break even.</p>' + ['80-84', '85-89', '90-94', '95+'].filter(function (k) { return bp && bp[k] && bp[k].n >= 5; }).map(function (k) { var b = bp[k];
      return '<div class="br"><span>' + (k === '95+' ? '95¢+' : A.dash(k)) + '</span><div role="img" aria-label="Paid ' + b.pct.toFixed(1) + ' percent, needed ' + b.need.toFixed(1) + ' percent"><i style="width:' + b.pct + '%"></i><u style="left:' + b.need + '%"></u></div><strong>' + b.pct.toFixed(1) + '%</strong></div>'; }).join(''); };
  A.after = function (r) { var a = Math.round(Math.abs(r)); return a ? (r < 0 ? 'down ' : 'up ') + a + '¢ per $1' : 'about even'; };

  /* ---- line chart: vals = numbers, marks = [{i, t, c, side}], ax = [{i, t}], bands = [[from, to]], line = dashed level ---- */
  A.line = function (o) {
    var v = o.vals, n = v.length - 1, lo = o.lo, hi = o.hi, X = function (i) { return i / n * 100; }, Y = function (y) { return (1 - (y - lo) / (hi - lo)) * 100; }, h = o.h || 210;
    var p = v.map(function (y, i) { return (i ? 'L' : 'M') + X(i).toFixed(2) + ' ' + Y(y).toFixed(2); }).join('');
    var tx = function (x) { return x < 12 ? 0 : x > 88 ? -100 : -50; };
    return '<div class="lc" style="height:' + h + 'px"><svg viewBox="0 0 100 100" preserveAspectRatio="none" role="img" aria-label="' + E(o.alt) + '">' +
      (o.bands || []).map(function (b) { return '<rect x="' + X(b[0]).toFixed(2) + '" width="' + Math.max(.3, X(b[1]) - X(b[0])).toFixed(2) + '" y="0" height="100" fill="#22384f" opacity=".75"/>'; }).join('') +
      '<path d="M0 100H100" stroke="#5b6f8a" stroke-width="1" vector-effect="non-scaling-stroke"/>' + (o.line != null ? '<path d="M0 ' + Y(o.line) + 'H100" stroke="#f3cf45" stroke-width="1.5" stroke-dasharray="6 6" vector-effect="non-scaling-stroke"/>' : '') +
      '<path d="' + p + '" fill="none" stroke="#2cc7f2" stroke-width="3" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>' +
      o.marks.map(function (m) { var x = X(m.i), y = Y(v[m.i]); return '<span class="pt" aria-hidden="true" style="left:' + x + '%;top:' + y + '%' + (m.c ? ';background:' + m.c : '') + '"></span><span class="lb" style="left:' + x + '%;top:' + y + '%;transform:translate(' + (m.x != null ? m.x : tx(x)) + '%,' + (m.below ? '9px' : 'calc(-100% - 9px)') + ')' + (m.c ? ';color:' + m.c : '') + '">' + E(m.t) + '</span>'; }).join('') +
      o.ax.map(function (a) { var x = X(a.i); return '<span class="ax" style="left:' + x + '%;transform:translateX(' + (x < 3 ? 0 : x > 97 ? -100 : -50) + '%)">' + E(a.t) + '</span>'; }).join('') + '</div>'; };

  /* fresh prices: reload when someone comes back to a tab left open, and every 10 minutes on the price pages */
  A.fresh = function (min, idle) { var t0 = Date.now(), old = function () { return document.visibilityState === 'visible' && Date.now() - t0 > min * 60000; };
    if (idle) setInterval(function () { if (old()) location.reload(); }, 60000);
    document.addEventListener('visibilitychange', function () { if (old()) location.reload(); }); };
  return A;
})();
if (typeof document !== 'undefined') (function () {   // Share menu: direct buttons for X, Telegram, WhatsApp, Facebook, Reddit, LinkedIn, copy link, device share
  var css = document.createElement('style');
  css.textContent = '.shm{position:fixed;z-index:9999;min-width:210px;background:#050b16;border:1px solid rgba(120,150,184,.45);' +
    'border-radius:8px;box-shadow:0 10px 30px rgba(0,0,0,.6),0 0 14px rgba(120,150,184,.15);padding:6px;font:600 14px "Space Grotesk",sans-serif}' +
    '.shm a,.shm button{display:flex;align-items:center;gap:10px;width:100%;padding:8px 10px;border:0;border-radius:5px;background:none;' +
    'color:#eef3f9;font:inherit;text-align:left;cursor:pointer;text-decoration:none}' +
    '.shm a:hover,.shm button:hover{background:rgba(120,150,184,.12);text-decoration:none}' +
    '.shm i{font-style:normal;width:22px;text-align:center;font:800 13px "Space Grotesk",system-ui,sans-serif;color:#c9d4e2}' +
    '.shm .t{font:700 12px "Space Grotesk",system-ui,sans-serif;letter-spacing:.06em;color:#a6b4c6;padding:4px 10px 6px}';
  document.head.appendChild(css);
  var menu = null;
  function close() { if (menu) { menu.remove(); menu = null; } }
  window.aidShare = function (text, url, anchor) {
    close();
    var e = encodeURIComponent, full = text + ' ' + url;
    var u = function (s) { var h = url.indexOf('#'), b = h < 0 ? url : url.slice(0, h), f = h < 0 ? '' : url.slice(h); return b + (b.indexOf('?') < 0 ? '?' : '&') + 'utm_source=' + s + '&utm_medium=share' + f; };
    full = text + ' ' + u('copy');
    var items = [
      ['𝕏', 'Post on X', 'https://x.com/intent/post?text=' + e(text) + '&url=' + e(u('x'))],
      ['✈', 'Telegram', 'https://t.me/share/url?url=' + e(u('telegram')) + '&text=' + e(text)],
      ['☎', 'WhatsApp', 'https://wa.me/?text=' + e(text + ' ' + u('whatsapp'))],
      ['f', 'Facebook', 'https://www.facebook.com/sharer/sharer.php?u=' + e(u('facebook'))],
      ['r/', 'Reddit', 'https://www.reddit.com/submit?url=' + e(u('reddit')) + '&title=' + e(text)],
      ['in', 'LinkedIn', 'https://www.linkedin.com/sharing/share-offsite/?url=' + e(u('linkedin'))]
    ];
    menu = document.createElement('div'); menu.className = 'shm'; menu.setAttribute('role', 'menu');
    menu.innerHTML = '<div class="t">SHARE</div>' + items.map(function (it) {
      return '<a href="' + it[2] + '" target="_blank" rel="noopener" role="menuitem"><i>' + it[0] + '</i>' + it[1] + '</a>';
    }).join('') + '<button type="button" data-a="copy" role="menuitem"><i>⧉</i>Copy text + link</button>' +
      (navigator.share ? '<button type="button" data-a="more" role="menuitem"><i>…</i>More apps</button>' : '');
    document.body.appendChild(menu);
    var r = anchor.getBoundingClientRect(), mw = menu.offsetWidth, mh = menu.offsetHeight;
    var left = Math.min(Math.max(8, r.right - mw), innerWidth - mw - 8);
    var top = r.bottom + 6 + mh > innerHeight ? Math.max(8, r.top - mh - 6) : r.bottom + 6;
    menu.style.left = left + 'px'; menu.style.top = top + 'px';
    menu.addEventListener('click', function (ev) {
      var b = ev.target.closest('button');
      if (b && b.getAttribute('data-a') === 'copy') {
        (navigator.clipboard ? navigator.clipboard.writeText(full) : Promise.reject()).then(function () {
          b.innerHTML = '<i>✓</i>Copied'; setTimeout(close, 900);
        }).catch(function () { prompt('Copy this:', full); close(); });
        return;
      }
      if (b && b.getAttribute('data-a') === 'more') { navigator.share({ text: text, url: u('share_sheet') }).catch(function () {}); }
      setTimeout(close, 50);
    });
  };
  document.addEventListener('click', function (ev) { if (menu && !menu.contains(ev.target) && !ev.target.closest('.gb-sh,.gp-sh,.dz-sh,.sh-b')) close(); }, true);
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') close(); });
  addEventListener('scroll', close, { passive: true });
})();

if (typeof document !== 'undefined') (function () {   // a link to something inside a closed drop-down opens it first
  function openTo() { var id = location.hash.slice(1), el = id && !/=/.test(id) && document.getElementById(id); if (!el) return;
    var shut = false; for (var p = el; p; p = p.parentElement) if (p.tagName === 'DETAILS' && !p.open) { p.open = true; shut = true; }
    if (shut) el.scrollIntoView({ block: 'start' }); }
  addEventListener('hashchange', openTo); document.addEventListener('DOMContentLoaded', openTo);
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('a[href^="#"]'); if (a && a.getAttribute('href') === location.hash) openTo(); });
})();
