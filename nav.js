/* Dec 26, 2026: the menu button on phones and small windows */
document.addEventListener('click', function (e) {
  var b = document.querySelector('.hd-m'), n = document.getElementById('menu'); if (!b || !n) return;
  var open = b.contains(e.target) ? !n.classList.contains('open') : n.contains(e.target) && !e.target.closest('a') && n.classList.contains('open');
  n.classList.toggle('open', open); b.setAttribute('aria-expanded', open ? 'true' : 'false');
});
document.addEventListener('keydown', function (e) { if (e.key !== 'Escape') return;
  var b = document.querySelector('.hd-m'), n = document.getElementById('menu'); if (b && n && n.classList.contains('open')) { n.classList.remove('open'); b.setAttribute('aria-expanded', 'false'); b.focus(); } });
/* Nov 28, 2026 (owner): every page's heading block (tag, title, intro lines) is centered on the page. Marks the
   elements at the top of <main class="wrap"> up to the first box, table or section heading; site.css centers them.
   Leading tag labels are grouped on one centered line. Runs again when a page fills itself in (Market of the Week). */
(function () {
  var m = document.querySelector('main.wrap'); if (!m) return;
  function center() {
    var k = m.firstElementChild;
    while (k && k.classList.contains('tabs')) k = k.nextElementSibling;   // Market of the Week tabs stay where they are
    if (k && k.tagName === 'SPAN') {                                       // tag labels -> one centered line
      var row = document.createElement('div'); row.className = 'pg-head pg-tags'; m.insertBefore(row, k);
      while (row.nextElementSibling && row.nextElementSibling.tagName === 'SPAN') row.appendChild(row.nextElementSibling);
      k = row;
    }
    for (; k; k = k.nextElementSibling) {
      var t = k.tagName;
      if (t === 'H1' || t === 'P' || k.classList.contains('howpay') || k.classList.contains('pg-tags')) k.classList.add('pg-head');
      else break;
    }
  }
  center();
  if (window.MutationObserver) { var mo = new MutationObserver(function () { mo.disconnect(); center(); mo.observe(m, { childList: true }); }); mo.observe(m, { childList: true }); }
})();
