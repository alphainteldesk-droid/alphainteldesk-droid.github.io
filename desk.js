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

  /* Dec 26 (James): the live odds beside a headline. Which market fits is worked out by news_odds.py */
  A.odds = function (o, quiet) { return !o || o.p == null || !A.NM[o.site] ? '' : '<a class="od" href="' + A.url(o.url) + '" target="_blank" rel="noopener"' + (quiet ? ' tabindex="-1"' : '') + ' title="' + E(o.t + ' ' + Math.round(o.p) + '¢ on ' + A.NM[o.site]) + '">' + E(o.t) + ' <strong>' + Math.round(o.p) + '¢</strong></a>'; };

  /* ---- news ticker: "Breaking news" only while the newest story is 30 minutes old or less, "Latest" otherwise ---- */
  A.ticker = function (box) {
    if (!box) return;
    box.innerHTML = '<strong>Latest</strong><div class="nw-v"><div class="nw-r"></div></div><button type="button" class="nw-p" aria-label="Pause the news ticker"><svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M3 2h4v12H3zM9 2h4v12H9z"/></svg></button>';
    var last = '', when = [], p = box.querySelector('.nw-p');
    /* Dec 27 (James): red only while a story is 30 minutes old or less; checked every 15 seconds, and a story with a time in the future never counts */
    function label() { var hot = when.some(function (t) { var a = Date.now() - t; return a >= -6e4 && a <= 30 * 6e4; }); box.classList.toggle('hot', hot); box.querySelector('strong').textContent = hot ? 'Breaking news' : 'Latest'; }
    p.onclick = function () { var off = box.classList.toggle('off'); p.setAttribute('aria-label', off ? 'Play the news ticker' : 'Pause the news ticker'); p.querySelector('path').setAttribute('d', off ? 'M4 2l10 6-10 6z' : 'M3 2h4v12H3zM9 2h4v12H9z'); };
    function load() {
      A.get('/desk.json').then(function (d) {
        var n = (d.news || []).filter(function (x) { return x.title && /^https?:/.test(x.url || ''); }).sort(function (a, b) { return Date.parse(b.time) - Date.parse(a.time); }).slice(0, 12);      // Dec 27 (James): headlines only here, no markets
        if (!n.length) return;
        when = n.map(function (x) { return Date.parse(x.time); }); label();
        var k = n.map(function (x) { return x.url; }).join(); if (k === last) return; last = k;
        var row = function (t) { return n.map(function (x) { return '<a href="' + A.url(x.url) + '" target="_blank" rel="noopener"' + (t ? ' tabindex="-1"' : '') + '><b>' + E(x.src) + '</b>' + E(x.title) + '</a>'; }).join(''); };
        box.querySelector('.nw-r').innerHTML = '<span>' + row(0) + '</span><span aria-hidden="true">' + row(1) + '</span>'; box.hidden = false;
      }).catch(function () { if (!last) box.hidden = true; });
    }
    load(); setInterval(load, 5 * 60000); setInterval(label, 15000);
  };

  /* ---- heat map: calm blue to hot red, 0 to 100. The scores come from warroom.json ---- */
  var ST = [[0, 84, 160, 255], [25, 47, 195, 234], [50, 243, 207, 69], [75, 255, 138, 51], [100, 226, 44, 34]];
  A.heat = function (v, o) { v = Math.max(0, Math.min(100, v)); var i = 0; while (i < 3 && v > ST[i + 1][0]) i++;
    var p = ST[i], q = ST[i + 1], k = (v - p[0]) / (q[0] - p[0]); return 'rgba(' + [1, 2, 3].map(function (j) { return Math.round(p[j] + (q[j] - p[j]) * k); }).join(',') + ',' + (o == null ? 1 : +o.toFixed(3)) + ')'; };
  A.level = function (h) { return ({ CALM: 'Calm', ACTIVE: 'Active', ELEVATED: 'Elevated', HOT: 'Hot' })[h.level] || (h.score >= 75 ? 'Hot' : h.score >= 50 ? 'Elevated' : h.score >= 25 ? 'Active' : 'Calm'); };
  var SHORT = { ukraine: ['Ukraine & Russia', 'r'], korea: ['Korea', 'l'], levant: ['Israel & Gaza', 'l'], caribbean: ['Venezuela', 'r'], cuba: ['Cuba', 'r'], gulf: ['Iran & Gulf', 'b'], taiwan: ['Taiwan', 'l'], southasia: ['India & Pakistan', 'r'], redsea: ['Red Sea & Yemen', 'l'] };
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
