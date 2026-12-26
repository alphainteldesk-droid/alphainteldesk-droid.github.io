/* Dec 26, 2026: writes the latest numbers into index.html (between the <!--b:key--> marks), using the same code as the page (home.js),
   so search engines and slow phones see real numbers instead of an empty box. Run by update-markets.yml after the data files are ready.
   If a data file is missing or broken, that part keeps what it had. Never fails the update. */
const fs = require('fs');
require('./desk.js'); require('./home.js');
const H = global.HOME, J = (f) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { return null; } };
const parts = {}, add = (n, fn) => { try { Object.assign(parts, fn()); } catch (e) { console.log('bake: skipped', n, e.message); } };
const g = J('gaps.json'), t = J('track.json'), m = J('movers.json'), x = J('expiry.json'), mt = J('most_traded.json'), tr = J('traders.json') || {}, w = J('warroom.json');
if (g) add('gaps', () => H.gaps(g));
if (t) add('track', () => H.track(t));
if (m) add('movers', () => H.movers(m));
if (x) add('danger zone', () => H.dz(x));
if (mt) add('most traded', () => H.most(mt, tr, 'alpha'));
if (w && (w.hotspots || []).length) add('hub', () => Object.assign(H.hub(w), { 'hm-c': H.area(w.hotspots.slice().sort((a, b) => b.score - a.score)[0]) }));
add('week', () => H.week(J('motw.json'), J('dossier.json'), J('calendar.json')));
function write(file, p) {
  let h; try { h = fs.readFileSync(file, 'utf8'); } catch (e) { return; }
  const old = h; let n = 0;
  for (const k of Object.keys(p)) {
    const m = '<!--b:' + k + '-->', a = h.indexOf(m); if (a < 0) continue;
    const s = a + m.length, e = h.indexOf('<!--/b-->', s); if (e < 0) continue;
    h = h.slice(0, s) + String(p[k]).replace(/<!--|-->/g, '') + h.slice(e); n++;
  }
  if (h.length > 5000 && h.includes('</html>') && h !== old) fs.writeFileSync(file, h);
  console.log('bake:', file, n + ' parts');
}
write('index.html', parts);
if (g) try { write('gap-scanner.html', H.board(g)); } catch (e) { console.log('bake: gap board', e.message); }
if (x) try { write('expiry-returns.html', Object.assign(H.dzList(x), t ? H.dzFacts(t, x) : {})); } catch (e) { console.log('bake: danger zone page', e.message); }
