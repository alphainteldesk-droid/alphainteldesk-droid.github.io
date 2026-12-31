/* Dec 27, 2026 (owner): "Alpha Arcade live" at the top of the Intel Hub, and the Signal Wire beside the map.
   Lag Radar + money bars: alpha_desk.json (alpha_desk.py). Trades, token: alpha_pulse.json. Everything refreshes by itself every 5 minutes.
   The bars use market totals only. Single trades come from alpha_pulse.json, where the owner's own are already left out. */
(function () {
  var A = window.AID, E = A.esc, $ = A.$, D = null, F = 'apart', ALL = false, still = window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches;
  if (!$('lag')) return;
  var warn = function (n) { return function (e) { if (window.console) console.warn('Alpha desk: ' + n, e); }; };
  var old = function (m) { return m < 2 ? 'just now' : m < 90 ? m + ' min ago' : m < 2880 ? Math.round(m / 60) + ' h ago' : Math.round(m / 1440) + ' days ago'; };
  var name = function (x) { return /_{2,}/.test(x.t) && x.o ? x.t.replace(/_{2,}/, x.o) : x.t.replace(/\s*(by|before|on|in)?\s*\.\.\.\??$/i, function (m, w) { return w ? ' ' + w : ''; }) + (x.o && x.o !== 'Yes' && !/_{2,}/.test(x.t) ? (/\.\.\.\??$/.test(x.t) ? ' ' : /\?$/.test(x.t) ? ' ' : ', ') + x.o : ''); };
  var utm = function (u) { return A.url(u + (u.indexOf('?') < 0 ? '?' : '&') + 'utm_source=alphainteldesk&utm_medium=intelhub'); };

  /* Dec 31 (owner): when a question closes, and how far each price moved in 24 hours */
  var ny = function (d) { return Date.parse(new Date(d).toLocaleDateString('en-US', { timeZone: 'America/New_York' }) + ' UTC'); };
  var closes = function (e) { if (!e) return ''; var n = Math.round((ny(e) - ny(Date.now())) / 864e5); if (Date.parse(e) < Date.now()) return '<span class="nm">Closed</span>'; if (n < 2) return '<span class="nm">Closes ' + (n < 1 ? 'today' : 'tomorrow') + '</span>'; if (n <= 14) return 'Closes in ' + n + ' days';
    var o = { month: 'short', day: 'numeric', timeZone: 'America/New_York' }; if (n > 300) o.year = 'numeric'; return 'Closes ' + new Date(e).toLocaleDateString('en-US', o); };
  var mv = function (v) { return Math.abs(v) < .5 ? 'no real change' : (v > 0 ? 'up ' : 'down ') + A.c(Math.abs(v)); };
  var who = function (x) { if (x.dp == null || x.da == null) return ''; return '<span class="mu lg-w">Last 24 h: ' + (Math.abs(x.dp) < .5 && Math.abs(x.da) < .5 ? 'neither price really moved' : A.NM[x.s] + ' ' + mv(x.dp) + ', Alpha ' + mv(x.da)) + (x.bh ? '. <span class="nm">Alpha hasn\u2019t caught up</span>' : '') + '</span>'; };

  /* ---- Lag Radar ---- */
  var add = 0;
  function rows() { return (D.lag || []).slice().sort(function (a, b) { return (a.idle > 1440) - (b.idle > 1440) || (Math.abs(b.d) >= 2 && b.ok) - (Math.abs(a.d) >= 2 && a.ok) || Math.abs(b.d) - Math.abs(a.d); }); }
  function lag() { if (!D) return; var r = rows(), n = function (f) { return r.filter(f).length; }, apart = function (x) { return Math.abs(x.d) >= 2; };
    var chips = [['apart', '2¢ or more apart', n(apart)], ['all', 'All', r.length]].concat(['World', 'Politics', 'Tech & AI', 'Money'].map(function (c) { return [c, c, n(function (x) { return x.c === c; })]; })).filter(function (c) { return c[2]; });
    if (!chips.some(function (c) { return c[0] === F; })) F = 'all';
    $('lag-f').innerHTML = chips.map(function (c) { return '<button type="button" data-lf="' + E(c[0]) + '" aria-pressed="' + (c[0] === F) + '">' + E(c[1]) + ' <span>' + c[2] + '</span></button>'; }).join('');
    var v = r.filter(function (x) { return F === 'all' || (F === 'apart' ? apart(x) : x.c === F); }), s = ALL ? v : v.slice(0, 6), box = $('lag'), key = function (x) { return x.u + '|' + x.o; };
    add = Math.max(0, (Date.now() - Date.parse(D.updated)) / 60000);
    var html = function (x) { var m = Math.round(x.idle + add), g = Math.abs(x.d), lo = Math.min(x.a, x.p), stale = m > 1440;
      return '<div class="lg-t"><a href="' + utm(x.u) + '" target="_blank" rel="noopener">' + E(name(x)) + '</a><span class="mu">' + closes(x.end) + (x.end ? ' · ' : '') + 'Alpha last traded <span' + (stale ? ' class="nm"' : '') + '>' + old(m) + '</span>' + (x.ok ? ' · <span class="up">rules confirmed</span>' : ' · rules unconfirmed') + '</span>' + who(x) + '</div>' +
        '<div class="lg-b"><div class="lg-x" role="img" aria-label="Alpha ' + A.c(x.a) + ', ' + A.NM[x.s] + ' ' + A.c(x.p) + '"><i class="ln" style="left:' + lo + '%;width:' + g + '%"></i><i class="b" style="left:' + x.p + '%"></i><i class="a" style="left:' + x.a + '%"></i></div><div class="lg-p"><span class="pa">Alpha <b>' + A.c(x.a) + '</b></span><a class="pb" href="' + A.url(x.pu) + '" target="_blank" rel="noopener">' + A.NM[x.s] + ' <b>' + A.c(x.p) + '</b></a></div></div>' +
        '<div class="lg-d"><strong class="' + (g >= 2 && x.ok ? 'big' : g >= 2 ? 'mid' : '') + '">' + (g < .05 ? 'even' : g.toFixed(1) + '¢') + '</strong><span class="mu">' + (g < .05 ? 'same price' : 'Alpha ' + (x.d > 0 ? 'lower' : 'higher')) + '</span></div>'; };
    /* rows that stay keep their element, so the dots slide to the new price instead of jumping */
    var have = {}; [].forEach.call(box.children, function (c) { have[c.getAttribute('data-k')] = c; });
    s.forEach(function (x, i) { var k = key(x), el = have[k], t = document.createElement('div'); t.innerHTML = html(x);
      if (el) { var was = el.querySelectorAll('.lg-x i'), now = t.querySelectorAll('.lg-x i'), st = [].map.call(now, function (n) { return n.getAttribute('style'); }); [].forEach.call(now, function (n, j) { n.setAttribute('style', was[j].getAttribute('style')); }); el.innerHTML = t.innerHTML; void el.offsetWidth; [].forEach.call(el.querySelectorAll('.lg-x i'), function (n, j) { n.setAttribute('style', st[j]); }); delete have[k]; }
      else { el = document.createElement('div'); el.className = 'lg'; el.setAttribute('data-k', k); el.innerHTML = t.innerHTML; }
      if (box.children[i] !== el) box.insertBefore(el, box.children[i] || null); });
    Object.keys(have).forEach(function (k) { have[k].remove(); });
    if (!s.length) box.innerHTML = '<p class="t2">Every Alpha price is within 2¢ of the bigger sites right now.</p>';
    $('lag-m').hidden = v.length <= 6; $('lag-m').textContent = ALL ? 'Show fewer' : 'Show ' + (v.length - 6) + ' more'; }
  $('lag-f').onclick = function (e) { var b = e.target.closest('[data-lf]'); if (b) { F = b.getAttribute('data-lf'); ALL = false; lag(); var n = $('lag-f').querySelector('[aria-pressed="true"]'); if (n) n.focus(); } };
  $('lag-m').onclick = function () { ALL = !ALL; lag(); };

  /* ---- Needs a trader (Dec 31, owner): hidden while nothing has been empty for long enough ---- */
  var MORE = false;
  function need() { var r = (D && D.need) || [], k = 4; $('need').hidden = !r.length; if (!r.length) return;
    var calm = function (w) { return w == null ? '' : '. ' + (w <= 3 ? '<span class="up">Calm</span>, moved ' + A.c(w) + ' this week' : w >= 10 ? '<span class="nm">Jumpy</span>, moved ' + A.c(w) + ' this week' : 'Moved ' + A.c(w) + ' this week'); }, k2 = function (v) { return v >= 1e6 ? '$' + (v / 1e6).toFixed(1) + 'M' : v >= 1e4 ? '$' + Math.round(v / 1e3) + 'K' : usd(v); };
    $('need-l').innerHTML = (MORE ? r : r.slice(0, k)).map(function (x) { return '<div class="nt"><div class="lg-t"><a href="' + utm(x.u) + '" target="_blank" rel="noopener">' + E(name(x)) + '</a><span class="mu">' + closes(x.end) + ' · ' + k2(x.v) + ' traded on ' + A.NM[x.s] + ' in 24 h</span><span class="mu lg-w"><a class="nt-p" href="' + A.url(x.pu) + '" target="_blank" rel="noopener">' + A.NM[x.s] + ' <b>' + A.c(x.p) + '</b></a>' + calm(x.wk) + '</span></div>' + (x.days == null ? '' : '<div class="lg-d"><strong class="nm">' + x.days + (x.days === 1 ? ' day' : ' days') + '</strong><span class="mu">since a trade</span></div>') + '</div>'; }).join('');
    $('need-m').hidden = r.length <= k; $('need-m').textContent = MORE ? 'Show fewer' : 'Show ' + (r.length - k) + ' more'; }
  $('need-m').onclick = function () { MORE = !MORE; need(); };

  /* ---- money bars: the last 24 hours on a loop (owner, Dec 27: no button). It rests on "Now" for 6 s, picks up the newest numbers, and starts again */
  var T = 24, RUN = null, FD = null, GOT = 0, N = innerWidth > 1000 ? 10 : 7, over = false, inView = !('IntersectionObserver' in window);
  var usd = function (v) { return '$' + Math.round(v).toLocaleString('en-US'); };
  function flow() { if (!FD) return; var f = FD, box = $('flow'), R = f.rows.map(function (r) { var s = 0; for (var i = 0; i < T; i++) s += r.v[i]; return { t: r.t, u: r.u, s: s, n: T ? r.v[T - 1] : 0 }; }), mx = Math.max.apply(null, f.rows.map(function (r) { return r.v.reduce(function (a, b) { return a + b; }, 0); }).concat(1));
    var ord = R.slice().sort(function (a, b) { return b.s - a.s; }), at = {}; ord.forEach(function (r, i) { at[r.u] = i; });
    R.forEach(function (r) { var el = box.querySelector('[data-u="' + r.u + '"]'), i = at[r.u]; if (!el) { el = document.createElement('a'); el.className = 'fl'; el.setAttribute('data-u', r.u); el.setAttribute('href', utm(r.u).replace(/&amp;/g, '&')); el.target = '_blank'; el.rel = 'noopener'; el.innerHTML = '<span class="fl-t"></span><span class="fl-b"><i></i></span><strong></strong><em></em>'; el.firstChild.textContent = r.t; box.appendChild(el); }
      el.style.transform = 'translateY(' + i * 46 + 'px)'; el.style.opacity = i < N && r.s > 0 ? 1 : 0; el.style.pointerEvents = i < N && r.s > 0 ? '' : 'none'; el.tabIndex = i < N && r.s > 0 ? 0 : -1;
      el.querySelector('i').style.width = Math.max(r.s ? 1.5 : 0, r.s / mx * 100) + '%'; el.querySelector('strong').textContent = usd(r.s); var em = el.querySelector('em'); em.textContent = r.n && T < 24 ? '+' + usd(r.n) : ''; el.classList.toggle('hit', !!(r.n && T < 24)); });
    box.style.height = Math.min(N, f.rows.length) * 46 + 'px';
    var d = new Date((f.start + T * 3600) * 1000), hr = function (i) { return new Date((f.start + i * 3600) * 1000).toLocaleTimeString('en-US', { hour: 'numeric' }); };
    $('flow-x').style.transform = 'scaleX(' + T / 24 + ')'; $('flow-k').style.left = T / 24 * 100 + '%';
    $('flow-h').innerHTML = [0, 6, 12, 18].map(function (i) { return '<span>' + hr(i) + '</span>'; }).join('') + '<span>Now</span>';
    $('flow-w').innerHTML = (T === 24 ? 'Now' : A.day(d) + ', ' + A.time(d)) + ' <strong>' + usd(R.reduce(function (a, r) { return a + r.s; }, 0)) + '</strong>'; }
  function fresh() { if (D && D.flow) { FD = D.flow; $('flow-u').textContent = 'Updated ' + A.time(D.updated); } }
  function desk() { GOT = Date.now(); return A.get('/alpha_desk.json').then(function (d) { D = d; lag(); need(); if (!FD || still || T === 24) { fresh(); flow(); } }).catch(warn('desk')); }
  function step() { clearTimeout(RUN); var wait = 450;
    if (FD && inView && !document.hidden && !over) { if (T >= 24) { fresh(); T = 0; } else T++; flow(); if (T === 24) { wait = 6000; if (Date.now() - GOT > 60000) desk(); } }      // the pointer on a bar holds it still, so it can be clicked
    RUN = setTimeout(step, wait); }
  $('flow').addEventListener('pointerenter', function (e) { over = e.pointerType === 'mouse'; }); $('flow').addEventListener('pointerleave', function () { over = false; }); $('flow').addEventListener('focusin', function (e) { over = e.target.matches(':focus-visible'); }); $('flow').addEventListener('focusout', function () { over = false; });
  if (!still) { if (!inView) new IntersectionObserver(function (e) { inView = e[0].isIntersecting; }, { threshold: .3 }).observe($('flow')); RUN = setTimeout(step, 1500); }

  /* ---- the strip of numbers ---- */
  var NEXT = null, P = null;
  function strip() { if (!P) return; var e = P.eco || {}, al = e.algo || {}, tk = e.token || {}, tr = P.trades || {}, k = function (n) { return n >= 1e6 ? '$' + (n / 1e6).toFixed(1) + 'M' : n >= 1e4 ? '$' + (n / 1e3).toFixed(1) + 'K' : usd(n); }, ok = function (x) { return x && x.at && Date.now() / 1000 - x.at < 86400; }, wk = P.vol7 ? P.vol7 / 7 : 0;
    var c = function (l, v, n, cl) { return '<div class="fx1"><span>' + l + '</span><strong>' + v + '</strong><small' + (cl ? ' class="' + cl + '"' : '') + '>' + n + '</small></div>'; }, h = '';
    if (ok(al)) h += c('ALGO', '$' + al.price.toFixed(3), 'Algorand coin', '');
    h += c('Traded on Alpha, 24 h', k(P.vol24), wk ? '7-day average ' + k(wk) : 'all markets');
    if (tr.fills != null && ok(tr)) h += c('Trades, 24 h', tr.fills, 'across ' + P.markets_traded24 + ' markets');
    if (ok(tk)) h += c('ALPHA token', '$' + tk.price.toFixed(5), P.holders && P.holders.n ? P.holders.n.toLocaleString('en-US') + ' holders' : 'in trading pools');
    if (NEXT) { var m = Math.max(0, Math.round((Date.parse(NEXT.date) - Date.now()) / 60000)); h += '<a class="fx1 nx" href="/calendar.html"><span>Next big event</span><strong>' + (m < 60 ? m + ' min' : m < 1440 ? Math.floor(m / 60) + ' h ' + m % 60 + ' min' : Math.floor(m / 1440) + ' days') + '</strong><small>' + E(NEXT.name) + '</small></a>'; }
    $('al-s').innerHTML = h; }

  /* ---- Signal Wire: headlines, Alpha trades, new price gaps, and what the sky shows, newest first ---- */
  var W = {}, WF = 'all', KIND = { news: ['News', '#2cc7f2'], alpha: ['Alpha trade', '#ff8a33'], gap: ['New price gap', '#3ddc97'], sky: ['Flights and fires', '#ffd166'], heat: ['Heat rising', '#ff6a58'] };
  function wire() { var all = [].concat(W.news || [], W.alpha || [], W.gap || [], W.sky || []).filter(function (x) { return x.at && Date.now() - x.at < 864e5; }).sort(function (a, b) { return b.at - a.at; }), g = { all: 'All', news: 'News', alpha: 'Alpha', sky: 'Flights, fires' }, on = function (x, f) { return f === 'all' || (f === 'news' ? x.k === 'news' : f === 'alpha' ? x.k === 'alpha' || x.k === 'gap' : x.k === 'sky' || x.k === 'heat'); };
    $('wire-f').innerHTML = Object.keys(g).map(function (f) { return '<button type="button" data-wf="' + f + '" aria-pressed="' + (f === WF) + '">' + g[f] + '</button>'; }).join('');
    var v = all.filter(function (x) { return on(x, WF); }).slice(0, 30);
    $('wire').innerHTML = v.length ? v.map(function (x) { var K = KIND[x.k], m = Math.max(0, Math.round((Date.now() - x.at) / 60000)); return '<a class="wi" href="' + A.url(x.u) + '"' + (/^\//.test(x.u) ? '' : ' target="_blank" rel="noopener"') + ' style="--k:' + K[1] + '"><span><b>' + K[0] + '</b>' + old(m) + '</span>' + E(x.t) + '</a>'; }).join('') : '<p class="t2">Nothing here in the last 24 hours.</p>'; }
  $('wire-f').onclick = function (e) { var b = e.target.closest('[data-wf]'); if (b) { WF = b.getAttribute('data-wf'); wire(); $('wire-f').querySelector('[aria-pressed="true"]').focus(); } };
  function side(w) { ['wire', 'area'].forEach(function (k) { $('sd-' + k).hidden = k !== w; $('sb-' + k).setAttribute('aria-selected', k === w ? 'true' : 'false'); }); if (w === 'area' && window.hubRoom) window.hubRoom(); }
  $('sb-wire').onclick = function () { side('wire'); }; $('sb-area').onclick = function () { side('area'); };
  /* an area was picked: open its brief, and bring it into view when it is below the screen. Runs first, because hub.js redraws the boxes */
  document.addEventListener('click', function (e) { if (!e.isTrusted || !e.target.closest('#mv [data-a], #ab-all [data-a]')) return; side('area');
    setTimeout(function () { var r = $(innerWidth > 1000 ? 'sd-area' : 'hm').getBoundingClientRect(); if (r.bottom > innerHeight || r.top < 60) $('mv').scrollIntoView({ block: 'start', behavior: still ? 'auto' : 'smooth' }); }, 60); }, true);

  function all() {
    desk();
    A.get('/alpha_pulse.json').then(function (d) { P = d; strip(); W.alpha = (((d.trades || {}).wire) || []).map(function (f) { return { k: 'alpha', at: f.t * 1000, u: f.url, t: usd(f.usd) + ' of ' + (f.yes ? 'YES' : 'NO') + ' at ' + A.c(f.price) + ': ' + f.title + (f.outcome ? ', ' + f.outcome : '') }; }); wire(); }).catch(warn('pulse'));
    A.get('/desk.json').then(function (d) { W.news = (d.conflict || []).filter(function (x) { return x.title && /^https?:/.test(x.url || ''); }).map(function (x) { return { k: 'news', at: Date.parse(x.time), u: x.url, t: x.source + ': ' + x.title }; }); wire(); }).catch(warn('news'));
    A.get('/gaps.json').then(function (d) { W.gap = (d.gaps || []).filter(function (g) { return g.first && !g.inline; }).map(function (g) { return { k: 'gap', at: g.first * 1000, u: location.origin + '/gap-scanner.html#g=' + A.key(g), t: name({ t: g.title, o: g.outcome }) + ', ' + A.c(g.net) + ' after fees' }; }); wire(); }).catch(warn('gaps'));
    A.get('/warroom.json').then(function (d) { var at = Date.parse(d.updated), o = []; (d.hotspots || []).forEach(function (h) { var t = h.trend || {}, say = function (k, pat) { var w = (h.why || []).filter(function (x) { return x.k === pat; })[0]; if (w && (h.parts || {})[pat] >= 25) o.push({ k: k, at: at, u: w.u || location.origin + '/intel-hub.html', t: h.name + ': ' + w.t }); }; ['station', 'flights', 'fires', 'airspace', 'netout'].forEach(function (p) { say('sky', p); }); if (t.d1 >= 10) o.push({ k: 'heat', at: at, u: location.origin + '/intel-hub.html#heat-map', t: h.name + ' heat is up ' + t.d1 + ' to ' + h.score + ' in 24 hours' }); }); W.sky = o; wire(); }).catch(warn('sky'));
    A.get('/calendar.json').then(function (d) { NEXT = (d.items || []).filter(function (x) { return !x.allday && Date.parse(x.date) > Date.now(); }).sort(function (a, b) { return Date.parse(a.date) - Date.parse(b.date); })[0]; strip(); }).catch(warn('calendar'));
  }
  all(); setInterval(all, 5 * 60000); setInterval(function () { strip(); lag(); wire(); }, 60000);
})();
