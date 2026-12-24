/* Dec 24, 2026 (James): each site has ONE color everywhere: Alpha Arcade orange, Polymarket blue, Kalshi green.
   Finds every label that is just a site's name (and the price beside it) and gives it that site's color (site.css .vc-*).
   Works for rows drawn later too. Solid tags already carry their own color and are skipped. */
(function () {
  var RE = /^(alpha(?: arcade)?|poly(?:market)?|kalshi)(?:[^a-z]{0,14})$/i, OD = /^\d+¢ (Alpha|Poly|Kalshi)\b/;
  var SKIP = 'h1,h2,nav,footer,script,style,textarea,input,.wr-tabs,.s.alpha,.s.polymarket,.s.kalshi,.ib-sites';
  var BOX = '.px,.mv-o,.mv-site';
  function cls(t) { t = t.charAt(0).toLowerCase(); return t === 'a' ? 'vc-alpha' : t === 'p' ? 'vc-poly' : 'vc-kalshi'; }
  function set(el, c) { if (!el.classList.contains(c)) { el.classList.remove('vc-alpha', 'vc-poly', 'vc-kalshi'); el.classList.add('vc', c); } }
  function scan(root) {
    var w = document.createTreeWalker(root, 4), n, m, e, b;
    while ((n = w.nextNode())) {
      m = RE.exec(n.nodeValue.trim()); if (!m) continue;
      e = n.parentElement; if (!e || e.closest(SKIP)) continue;
      set(e, cls(m[1])); b = e.closest(BOX); if (b && b !== e) set(b, cls(m[1]));
    }
    (root.querySelectorAll ? root.querySelectorAll('.cal-odds') : []).forEach(function (o) { var k = OD.exec(o.textContent); if (k) set(o, cls(k[1])); });
  }
  function go() {
    scan(document.body); var q = [], t = 0;
    new MutationObserver(function (ms) {
      ms.forEach(function (x) { x.addedNodes.forEach(function (a) { q.push(a.nodeType === 1 ? a : a.parentElement); }); });
      if (!t && q.length) t = requestAnimationFrame(function () { t = 0; var d = q; q = []; d.forEach(function (a) { if (a && a.isConnected) scan(a); }); });
    }).observe(document.body, { childList: true, subtree: true });
  }
  if (document.body) go(); else document.addEventListener('DOMContentLoaded', go);
})();
