# Alpha Intel Desk: daily 15-second YouTube Short (about 20 s when it shows a trade ticket) (Nov 15, 2026). Run by .github/workflows/daily-short.yml, which posts
# the video to the Telegram channel and puts it + the YouTube text on the "daily-short" release (fixed download link).
# A phone-size screen recording of the real site: a mouse cursor moves to and clicks each link, captions say what
# you're looking at, with music + click sounds. Numbers come from today's gaps.json / expiry.json.
# Usage: python3 make_short.py <site folder> <output.mp4> [state.json]   (writes <output>.txt with title/description/tags)
from utm import tag as utm_tag   # Nov 24: YouTube description link tagged utm_source=youtube
import asyncio, json, math, os, shutil, subprocess, sys, time, wave
import numpy as np
from playwright.async_api import async_playwright

SITE, OUT = sys.argv[1], sys.argv[2]
FPS, W, H, DPR = 30, 432, 768, 2.5          # 432x768 CSS px x 2.5 = 1080x1920
FR = "/tmp/short_frames"
PORT = 8771

# ---------- today's picks (Nov 15 v3: different markets every day) ----------
import re
from datetime import datetime, timedelta, timezone
STATE = sys.argv[3] if len(sys.argv) > 3 else os.path.join(SITE, "short_state.json")
try:
    st = json.load(open(STATE))
except Exception:
    st = {"seen": {}}
now = time.time()
seen = {k for k, t in st["seen"].items() if now - t < 4 * 86400}        # don't repeat a market for 4 days
ET = timezone(timedelta(hours=-5))                                       # Eastern (standard time; fine for a weekday name)
PX = re.compile(r"bitcoin|ethereum|solana|dogecoin|\b(btc|eth|xrp|sol|doge|bnb)\b|\bprices?\b|\b(s&p|nasdaq|dow|nikkei|"
                r"ftse|wti|brent|gold|silver|treasury|yield)\b|\bclose (above|below|at)\b", re.I)
short = lambda x, n: x if len(x) <= n else x[:n - 1].rsplit(" ", 1)[0].rstrip(",:;") + "…"


def label(title, outcome, n=64):
    """'US announces end of Iranian blockade by December 31, 2026' - the outcome is never cut off"""
    if "__" in title and outcome:                   # Dec 26: "above __?" + "$20.5B" -> "above $20.5B"
        return short(re.sub(r"_{2,}", outcome, title).replace("?", "").strip(), n)
    t = re.sub(r"\s+", " ", title.replace("...", "").replace("?", "")).strip()
    if outcome in ("Yes", title) or not outcome:
        return short(t, n)
    if re.search(r"\b(by|before|in|on|after)$", t, re.I):
        return short(t, n - len(outcome) - 1) + " " + outcome
    return short(t, n - len(outcome) - 2) + ": " + outcome

gaps = json.load(open(os.path.join(SITE, "gaps.json")))["gaps"]
gk = lambda x: "gap|" + x["title"] + "|" + x["outcome"]
# Dec 21 (James): never feature an unchecked gap: rules read on both sites and $100+ tradeable. None = no gap scene (g is None).
conf = [x for x in gaps if x.get("checked") and ((x.get("fill") or {}).get("usd") or 0) >= 100]
pool = [x for x in conf if gk(x) not in seen] or conf
g = sorted(pool, key=lambda x: (not x["all3"], -x["net"]))[0] if pool else None   # all three sites first, then the biggest gap
G_TITLE = label(g["title"], g["outcome"]) if g else "none"
GAP = ("Priced on all 3 sites · %.1f¢ gap after fees" if g["all3"] else "%.1f¢ gap after fees") % g["net"] if g else ""
G_NOTE = (g or {}).get("check_note") or ""           # wording difference between the two sites
# Dec 20 (James): show the gap's TRADE TICKET in the video when the page shows one. Same choice as the page's tkFill()
# (the Alpha Arcade ticket when Alpha's book can fill a paying pair, else the normal one); the recorder also checks that
# the page really shows it (not HELD BACK) and that its STEP prices match these numbers, else the scene is skipped.
_fa = (g or {}).get("fill_alpha") or {}
TK = _fa if (_fa.get("usd") and _fa.get("buy") and _fa.get("sell")) else (g or {}).get("fill")
if not (TK and TK.get("ok") is True and (TK.get("usd") or 0) >= 25 and TK.get("buy") and TK.get("sell")):
    TK = None
SHOWN_TK = False
_NM = {"polymarket": "Polymarket", "kalshi": "Kalshi", "alpha": "Alpha Arcade"}
TK_CAP = TK and "<b>Trade ticket</b><small>YES on %s at %.1f¢<br>NO on %s at %.1f¢<br>+%.1f¢ a pair after fees</small>" % (
    _NM[TK["buy"]["site"]], TK["buy"]["yes"], _NM[TK["sell"]["site"]], TK["sell"]["no"], TK["exec"])

_ex = json.load(open(os.path.join(SITE, "expiry.json")))
from private_topics import is_private             # Dec 21 (James): no markets on a real person's pregnancy, health or death in the Short
_page_rows = _ex.get("rows") or []
_ex["rows"] = [r for r in _page_rows if not is_private(r["title"], r["outcome"])]
_ex["all"] = [r for r in _ex.get("all") or [] if not is_private(r["title"], r["outcome"])]
from short_crypto import is_crypto                # Dec 8 (James): no crypto on the Danger Zone, so none in the Short either
_ok = lambda r: 7 <= r["days"] <= 14 and not PX.search(r["title"] + " " + (r.get("cat") or "")) and r["ask"] >= 80 and r["ret"] >= 5 \
    and not is_crypto(r["title"], r.get("cat"))   # James: 5%+ only
rows = [r for r in _ex["rows"] if _ok(r)] or [r for r in _ex.get("all") or [] if _ok(r)]   # Nov 15: the top-50 list first, else the full list
dk = lambda r: "dz|%s|%s|%s" % (r["title"], r["outcome"], r["side"])
# Nov 24 (James): never feature the same Danger Zone contract twice in a row. Most days only one top-50 contract
# fits 7-14 days, so look wider before repeating: top-50 -> full list -> settling in 7-21 days -> (last resort) repeat.
dseen = {k for k, t in st["seen"].items() if k.startswith("dz|") and now - t < 7 * 86400}
_ok21 = lambda r: 7 <= r["days"] <= 21 and not PX.search(r["title"] + " " + (r.get("cat") or "")) and r["ask"] >= 80 and r["ret"] >= 5
pool = []
# Dec 3: only contracts the page actually shows (the top-50 "rows"); "all" isn't on the page, so a pick from it
# left the recorder with an empty table and crashed the Dec 3 Short. Widen the window instead: 14 -> 21 -> 31 days.
_ok31 = lambda r: 7 <= r["days"] <= 31 and not PX.search(r["title"] + " " + (r.get("cat") or "")) and r["ask"] >= 80 and r["ret"] >= 5
# Dec 3 (James): never feature a shaky pick: no VERY THIN CUSHION, no SLIDING, and real buyers on the book to sell back to.
_flip = lambda r: ((r.get("dz") or {}).get("flip") or {})
_solid = lambda r: _flip(r).get("lvl") != "HIGH" and not _flip(r).get("falling") and ((r.get("ex") or {}).get("usd") or 0) >= 100
_rs = [r for r in _ex["rows"] if _solid(r)]
for cand in ([r for r in _rs if _ok(r)], [r for r in _rs if _ok21(r)], [r for r in _rs if _ok31(r)],
             [r for r in _ex["rows"] if _ok(r)], [r for r in _ex["rows"] if _ok21(r)], [r for r in _ex["rows"] if _ok31(r)]):
    pool = [r for r in cand if dk(r) not in dseen]
    if pool:
        break
pool = pool or rows or [r for r in _ex["rows"] if _ok31(r)] or _ex["rows"]
score = lambda r: min(r["ret"], 20) * min(1, math.log10(max(r["volume"], 10)) / 5.3)   # good return AND a busy market
d = max(pool, key=score)
D_DAY = datetime.strptime(d["close"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).astimezone(ET)
D_WHEN = D_DAY.strftime("%a %b ") + str(D_DAY.day)   # Nov 21: picks now settle in 7-14 days, so a date ("Fri Nov 28"), not a weekday
D_TITLE = label(d["title"], d["outcome"])
import dz_link
D_LINK = dz_link.url(d, _page_rows)   # Nov 17 (James): the post opens the Danger Zone page at this contract
if g:
    st["seen"][gk(g)] = now
st["seen"][dk(d)] = now
st["seen"] = {k: t for k, t in st["seen"].items() if now - t < 14 * 86400}

OVERLAY = """
(() => { if (document.getElementById('aid-cur')) return;
  document.documentElement.style.scrollBehavior = 'auto';
  const st = document.createElement('style'); st.textContent = `
  #aid-cur{position:fixed;left:0;top:0;width:30px;height:30px;z-index:99999;pointer-events:none;transform-origin:3px 3px;filter:drop-shadow(0 2px 4px rgba(0,0,0,.6))}
  #aid-rip{position:fixed;width:16px;height:16px;margin:-8px 0 0 -8px;border:3px solid #3fdbe6;border-radius:50%;z-index:99998;pointer-events:none;opacity:0}
  #aid-cap{position:fixed;left:6%;right:6%;top:67%;z-index:99997;text-align:center;pointer-events:none;transition:none}
  #aid-cap div{display:inline-block;background:rgba(6,11,18,.88);border:1px solid #1f3044;border-radius:14px;padding:12px 16px;
     font:700 23px/1.25 "Space Grotesk",sans-serif;color:#fff;box-shadow:0 8px 30px rgba(0,0,0,.5)}
  #aid-cap b{color:#ffb347} #aid-cap small{display:block;margin-top:6px;font:700 15px "JetBrains Mono",monospace;color:#3fdbe6}
  .aid-hi{outline:3px solid #3fdbe6 !important;outline-offset:3px;border-radius:8px}`;
  document.head.appendChild(st);
  const c = document.createElement('div'); c.id = 'aid-cur';
  c.innerHTML = '<svg viewBox="0 0 24 24" width="30" height="30"><path d="M3 2l15 11-6.5 1.2L15 21l-3 1.4-3.3-6.8L3 20z" fill="#fff" stroke="#000" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  const r = document.createElement('div'); r.id = 'aid-rip';
  const cap = document.createElement('div'); cap.id = 'aid-cap';
  document.body.append(c, r, cap);
})()"""

SET = """([x, y, press, rip, rx, ry, cap, capA, sy, hi]) => {
  window.scrollTo(0, sy);
  const c = document.getElementById('aid-cur');
  c.style.transform = `translate(${x}px,${y}px) scale(${press})`; c.style.display = x < 0 ? 'none' : 'block';
  const r = document.getElementById('aid-rip');
  r.style.left = rx + 'px'; r.style.top = ry + 'px'; r.style.opacity = rip > 0 ? 1 - rip : 0; r.style.transform = `scale(${1 + rip * 4})`;
  const k = document.getElementById('aid-cap'); k.innerHTML = cap ? '<div>' + cap + '</div>' : ''; k.style.opacity = capA;
  k.style.transform = `translateY(${(1 - capA) * 14}px)`;
  document.querySelectorAll('.aid-hi').forEach(e => e.classList.remove('aid-hi'));
  if (hi) { const e = document.querySelector(hi); if (e) e.classList.add('aid-hi'); }
}"""

ease = lambda t: 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, t)))


def lerp(a, b, t):
    return a + (b - a) * ease(t)


async def rect(pg, sel):
    return await pg.evaluate("s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();"
                             "return [b.x+b.width/2,b.y+b.height/2,b.y+window.scrollY,b.height]}", sel)


NO_BTN = [W / 2, 560, 560, 40]   # Dec 29: where the cursor rests when a page no longer has the button we look for: skip the click, never crash

CTA_HTML = """<!doctype html><meta charset=utf-8><style>
  body{margin:0;height:100vh;background:radial-gradient(circle at 50% 38%,#12324a 0,#0b1420 60%);color:#e8eef5;
       display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:"Space Grotesk",sans-serif;text-align:center}
  h1{font-size:34px;margin:0 0 6px} p{font-size:18px;color:#95a8bc;margin:0 0 8px}
  .u{font:800 24px "JetBrains Mono",monospace;color:#3fdbe6;margin:4px 0 26px}
  .b{width:250px;padding:14px 0;border-radius:40px;font-weight:700;font-size:24px;margin:7px 0}
  .l{border:3px solid #e8eef5;background:#1e2c3e} .s{background:#cc0000;border:3px solid #ff2020;color:#fff;letter-spacing:.04em}
  .h{font-size:17px;color:#95a8bc;margin-top:12px}
  </style><h1>Like what you see?</h1><p>Want more intel like this?</p><div class=u>alphainteldesk.com</div>
  <div class="b l">Hit LIKE</div><div class="b s">SUBSCRIBE</div><div class=h>@alphainteldesk</div>"""


async def main():
    global SHOWN_TK
    shutil.rmtree(FR, ignore_errors=True); os.makedirs(FR)
    srv = subprocess.Popen(["python3", "-m", "http.server", str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    n = [0]
    clicks, swooshes = [], []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=shutil.which("google-chrome") or "/usr/bin/google-chrome")
        ctx = await b.new_context(viewport={"width": W, "height": H}, device_scale_factor=DPR,
                                  timezone_id="America/New_York", locale="en-US")   # GitHub runs on UTC: show Eastern times
        pg = await ctx.new_page()

        async def go(path):
            await pg.goto("http://localhost:%d/%s" % (PORT, path), wait_until="domcontentloaded")
            await pg.wait_for_timeout(2200)
            await pg.evaluate(OVERLAY)

        async def shoot(secs, fn):
            """fn(t 0..1, s seconds) -> args for SET"""
            k = int(round(secs * FPS))
            for i in range(k):
                await pg.evaluate(SET, fn(i / max(1, k - 1), i / FPS))
                await pg.screenshot(path="%s/%04d.jpg" % (FR, n[0]), type="jpeg", quality=90)
                n[0] += 1

        # ---- 1. homepage: hook, then click Gap Scanner (0 - 3.2 s)
        await go("index.html")
        gs_ok = await rect(pg, '.t4 a[href="/gap-scanner.html"]' if g else '.t4 a[href="/expiry-returns.html"]')   # Dec 29: the homepage tool boxes (the hero buttons were removed Dec 27). No confirmed gap: straight to the Danger Zone
        gs = gs_ok or NO_BTN
        if not gs_ok: print("WARNING: homepage button not found, click skipped")
        cap1 = "Same question.<br><b>%.1f¢ apart</b> after fees." % g["net"] if g else "80¢+ contracts.<br><b>One wrong call</b> can cost it all."
        def s1(t, s):
            if not gs_ok:
                return [-99, -99, 1, 0, 0, 0, cap1, min(1, s / 0.3), 0, None]
            x, y = lerp(300, gs[0], (s - 0.8) / 1.5), lerp(560, gs[1], (s - 0.8) / 1.5)
            pr = 0.85 if 2.55 <= s < 2.75 else 1
            rp = (s - 2.6) / 0.5 if 2.6 <= s < 3.1 else 0
            return [x, y, pr, rp, gs[0], gs[1], cap1, min(1, s / 0.3), 0, None]
        if gs_ok: clicks.append(n[0] / FPS + 2.6)
        await shoot(3.2, s1)

        # ---- 2. Gap Scanner: scroll to the board, hover the top gap, click Danger Zone (3.2 - 8.6 s)
        if g:
            swooshes.append(n[0] / FPS)
            await go("gap-scanner.html")
            await pg.evaluate("t=>{const c=[...document.querySelectorAll('#board .gp')].find(e=>e.innerText.includes(t));"
                              "document.querySelectorAll('#board .gp').forEach(e=>e.id='');if(c)c.id='aid-pick';else document.querySelector('#board .gp').id='aid-pick'}",
                              g["title"][:40] if g else "")
            bd = await rect(pg, "#aid-pick")
            dz_ok = await rect(pg, '.hd-m')   # Dec 26: the menu button in the sticky header
            dz = dz_ok or NO_BTN
            if not dz_ok: print("WARNING: menu button not found, click skipped")
            sy = max(0, bd[2] - 100)
            bd[1] = bd[2] + 40              # point at the card's title line
            cap2 = "<b>Gap Scanner</b><small>%s<br>%s%s</small>" % (G_TITLE, GAP, "<br>" + G_NOTE if G_NOTE else "")
            def s2(t, s):
                scr = lerp(0, sy, (s - 0.3) / 1.4)
                if s < 2.2:
                    x, y = lerp(gs[0], W * 0.55, s / 2.0), lerp(gs[1], bd[1] - sy, s / 2.0)
                else:
                    x, y = lerp(W * 0.55, dz[0], (s - 3.6) / 1.0), lerp(bd[1] - sy, dz[1], (s - 3.6) / 1.0)
                pr = 0.85 if 4.75 <= s < 4.95 else 1
                rp = (s - 4.8) / 0.5 if 4.8 <= s < 5.3 else 0
                if not dz_ok: pr, rp = 1, 0
                hi = "#aid-pick" if 2.0 <= s < 3.7 else None
                return [x, y, pr, rp, dz[0], dz[1], cap2 if s > 1.6 else "", min(1, max(0, (s - 1.6) / 0.3)), scr, hi]
            tk = None
            if TK:   # the ticket's summary bar, only if the page shows a real ticket whose STEP prices match ours
                tk = await pg.evaluate("p=>{const d=document.querySelector('#aid-pick details.tk');if(!d)return null;"
                                       "const s=d.querySelector('.tk-s');if(!s||!p.every(x=>s.textContent.includes(x)))return null;"
                                       "d.id='aid-tk';d.querySelector('summary').id='aid-tks';return 1}",
                                       ["%.1f¢" % TK["buy"]["yes"], "%.1f¢" % TK["sell"]["no"], _NM[TK["buy"]["site"]], _NM[TK["sell"]["site"]]])
                tk = tk and await rect(pg, "#aid-tks")
            if not tk:
                if dz_ok: clicks.append(n[0] / FPS + 4.8)
                await shoot(5.4, s2)
            else:
                # 2a. hover the card, then click TRADE TICKET (3.6 s)
                syt = max(sy, tk[2] - 0.42 * H)   # the TRADE TICKET bar sits above the caption when it's clicked
                def s2a(t, s):
                    scr = lerp(0, sy, (s - 0.3) / 1.4) if s < 2.2 else lerp(sy, syt, (s - 2.2) / 0.7)
                    if s < 2.2:
                        x, y = lerp(gs[0], W * 0.55, s / 2.0), lerp(gs[1], bd[1] - sy, s / 2.0)
                    else:
                        x, y = lerp(W * 0.55, tk[0] - 60, (s - 2.2) / 0.8), lerp(bd[1] - sy, tk[2] - syt, (s - 2.2) / 0.8)
                    pr = 0.85 if 3.05 <= s < 3.25 else 1
                    rp = (s - 3.1) / 0.5 if 3.1 <= s < 3.6 else 0
                    return [x, y, pr, rp, tk[0] - 60, tk[2] - syt, cap2 if s > 1.6 else "", min(1, max(0, (s - 1.6) / 0.3)), scr, "#aid-pick" if 2.0 <= s < 3.1 else None]
                clicks.append(n[0] / FPS + 3.1)
                await shoot(3.6, s2a)
                # 2b. the ticket opens: scroll to STEP 1-2 and the money picture, then click Danger Zone (4.4 s)
                await pg.evaluate("()=>{document.getElementById('aid-tk').open=true}")
                await pg.wait_for_timeout(300)
                tb = await rect(pg, "#aid-tk")
                sy2 = max(0, tb[2] - 165)   # STEP 1 just under the sticky menu
                def s2b(t, s):
                    scr = lerp(syt, sy2, s / 0.9)
                    if s < 2.8:
                        x, y = lerp(tk[0] - 60, W * 0.5, s / 0.9), lerp(tk[2] - syt, tb[2] - sy2 + 120, s / 0.9)
                    else:
                        x, y = lerp(W * 0.5, dz[0], (s - 2.8) / 0.9), lerp(tb[2] - sy2 + 120, dz[1], (s - 2.8) / 0.9)
                    pr = 0.85 if 3.75 <= s < 3.95 else 1
                    rp = (s - 3.8) / 0.5 if 3.8 <= s < 4.3 else 0
                    if not dz_ok: pr, rp = 1, 0
                    return [x, y, pr, rp, dz[0], dz[1], TK_CAP if s > 0.5 else "", min(1, max(0, (s - 0.5) / 0.3)), scr, "#aid-tk" if 0.9 <= s < 3.0 else None]
                if dz_ok: clicks.append(n[0] / FPS + 3.8)
                await shoot(4.4, s2b)
                SHOWN_TK = True

        # ---- 3. Danger Zone: scroll to the table, point at the return column (8.6 - 12.8 s)
        swooshes.append(n[0] / FPS)
        await go("expiry-returns.html")
        await pg.evaluate("k=>window.dzShow&&window.dzShow(k)", dz_link.ckey(d))   # Dec 26: the page lists 8 contracts first; this brings the pick into the list
        await pg.wait_for_timeout(400)
        await pg.evaluate("([t,o,k])=>{const own=document.getElementById('c-'+k);if(own){own.id='aid-row';return}const rs=[...document.querySelectorAll('#x-rows tr')];"
                          "const r=rs.find(e=>e.innerText.includes(t)&&e.innerText.includes(o))||rs.find(e=>e.innerText.includes(t))||rs.find(e=>e.children.length>=4)||rs[0];r.id='aid-row'}",
                          [d["title"][:40], d["outcome"][:20], dz_link.ckey(d)])
        tw = await rect(pg, "#aid-row td:nth-child(4)") or await rect(pg, "#x-rows") or [W / 2, 400, 400, 40]   # never crash on a missing row
        sy3 = max(0, tw[2] - 200)
        dz2 = await rect(pg, '.hd-m') or NO_BTN
        cap3 = "<b>Danger Zone</b> · closes %s<small>%s<br>%s at %.0f¢ · %+.1f%% if right</small>" % (
            D_WHEN, D_TITLE, d["side"].upper(), d["ask"], d["ret"])
        def s3(t, s):
            scr = lerp(0, sy3, (s - 0.2) / 1.5)
            x, y = lerp(dz2[0], tw[0] - 12, (s - 1.6) / 1.0), lerp(dz2[1], tw[2] + 36 - sy3, (s - 1.6) / 1.0)   # just under the return figure
            hi = "#aid-row" if s > 2.6 else None
            return [x, y, 1, 0, 0, 0, cap3 if s > 0.9 else "", min(1, max(0, (s - 0.9) / 0.3)), scr, hi]
        await shoot(4.2 if g else 7.2, s3)            # no gap scene: hold the Danger Zone longer

        # ---- 4. end card (12.8 - 15 s)
        swooshes.append(n[0] / FPS)
        end = os.path.join(SITE, "_short_end.html")
        open(end, "w").write("""<!doctype html><meta charset=utf-8><style>
          body{margin:0;height:100vh;background:radial-gradient(circle at 50% 38%,#12324a 0,#0b1420 60%);color:#e8eef5;
               display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:"Space Grotesk",sans-serif;text-align:center}
          img{width:110px} h1{font-size:40px;margin:18px 0 4px} .u{font:800 22px "JetBrains Mono",monospace;color:#3fdbe6;margin:6px 0 22px}
          .t{font-size:19px;color:#ffb347;font-weight:700;letter-spacing:.06em} .d{position:absolute;bottom:150px;left:30px;right:30px;font-size:13px;color:#8fa3b8}
          </style><img src="logo.svg"><h1>Alpha Intel Desk</h1><div class=u>alphainteldesk.com</div>
          <div class=t>FREE · NO SIGN-UP · LIVE</div>
          <div class=d>Not financial advice. Always check each site's rules before you trade.</div>""")
        await go("_short_end.html")
        await shoot(2.2, lambda t, s: [-99, -99, 1, 0, 0, 0, "", 0, 0, None])
        os.remove(end)

        # ---- 5. like + subscribe card (James, Nov 24, 2026: at the end of every YouTube video)
        swooshes.append(n[0] / FPS)
        cta = os.path.join(SITE, "_short_cta.html")
        open(cta, "w").write(CTA_HTML)
        await go("_short_cta.html")
        await shoot(2.6, lambda t, s: [-99, -99, 1, 0, 0, 0, "", 0, 0, None])
        os.remove(cta)
        await b.close()
    srv.terminate()
    total = n[0] / FPS
    make_audio("/tmp/short_audio.wav", total, clicks, swooshes)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", FR + "/%04d.jpg", "-i", "/tmp/short_audio.wav",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", "-movflags", "+faststart", OUT], check=True)
    json.dump(st, open(STATE, "w"), separators=(",", ":"))
    title = "Your Daily Gap: %.1f¢ + a Potential +%d%% Expiring Market Alert 🚨" % (g["net"], int(d["ret"])) if g else \
        "A Potential +%d%% Expiring Market Alert 🚨" % int(d["ret"])   # James, Nov 15
    lead = "Today's biggest confirmed prediction market price gap after fees: %s.%s Plus a" % (G_TITLE, " " + G_NOTE if G_NOTE else "") if g else "A"
    desc = ("%s Danger Zone contract that closes %s: %s, %s at %.0f¢.\n"
            "See it on Alpha Intel Desk: %s\nNot financial advice." % (lead, D_WHEN, D_TITLE, d["side"].upper(), d["ask"], utm_tag(D_LINK, "youtube", "short")))
    tags = "#predictionmarkets #polymarket #kalshi #alphaarcade #algorand #trading #markets #shorts"
    open(OUT.rsplit(".", 1)[0] + ".txt", "w").write("TITLE\n%s\n\nDESCRIPTION\n%s\n\nHASHTAGS\n%s\n\nLINK\n%s\n" % (title, desc, tags, D_LINK) +
        ("\nTICKET\n%s | %s\n" % (re.sub(r"<[^>]+>", " ", TK_CAP).replace("  ", " ").strip(), g["title"]) if SHOWN_TK else "\nTICKET\nnone\n"))   # Dec 20: for the 7:30 AM double check
    print("Short: %s (%.1f s) | gap: %s | danger zone: %s (%s)" % (OUT, total, G_TITLE, D_TITLE, D_WHEN))


def make_audio(path, secs, clicks, swooshes, sr=44100):
    """Calm bed with no noise anywhere (Nov 15 v2: v1 sounded like scratching: hard chord cut-offs + noise hats).
    Pads cross-fade bar to bar, soft sine bass + gentle low pulse, soft 'tock' clicks, airy sine sweeps on page changes."""
    t = np.arange(int(secs * sr)) / sr
    out = np.zeros_like(t)
    beat = 60 / 96
    bar = 4 * beat
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 55, 60, 64], [55, 59, 62, 67]]   # Am7 Fmaj7 C G
    def seg(s0, length, att, rel):
        """smooth envelope: raised-cosine attack and release, so nothing ever starts or stops abruptly"""
        tt = t - s0
        e = np.zeros_like(t)
        m = (tt >= 0) & (tt < length)
        x = tt[m]
        a = np.where(x < att, 0.5 - 0.5 * np.cos(np.pi * x / att), 1.0)
        r = np.where(x > length - rel, 0.5 + 0.5 * np.cos(np.pi * (x - (length - rel)) / rel), 1.0)
        e[m] = a * r
        return e, tt
    k = 0
    while k * bar < secs:
        ch = chords[k % 4]
        e, tt = seg(k * bar - 0.4, bar + 0.8, 0.6, 0.6)                    # overlaps the next bar: a cross-fade
        for note in ch:
            f = hz(note)
            out += 0.045 * e * (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.004 * tt + 1.0)
                                + 0.15 * np.sin(2 * np.pi * 2 * f * tt))
        eb, tb = seg(k * bar, bar, 0.05, 0.3)
        out += 0.11 * eb * np.sin(2 * np.pi * hz(ch[0] - 24) * tb)       # sine bass
        k += 1
    for b in range(int((secs - 2.2) / beat)):                            # soft low pulse, stops before the end card
        e, tt = seg(b * beat, 0.22, 0.004, 0.18)
        out += 0.22 * e * np.sin(2 * np.pi * (48 + 40 * np.exp(-np.maximum(tt, 0) * 25)) * tt)
    for c in clicks:                                                      # soft "tock"
        e, tt = seg(c, 0.06, 0.002, 0.055)
        out += 0.30 * e * np.sin(2 * np.pi * 1150 * tt) * np.exp(-np.maximum(tt, 0) * 60)
    for sw in swooshes:                                                   # airy rising sweep, pure tones
        e, tt = seg(sw - 0.3, 0.6, 0.25, 0.3)
        f = 300 + 900 * np.clip(tt / 0.6, 0, 1) ** 2
        out += 0.06 * e * np.sin(2 * np.pi * np.cumsum(f) / sr)
    a = 0.12                                                              # gentle one-pole low-pass: rounds off any edge
    try:
        from scipy.signal import lfilter
        y = lfilter([a], [1, a - 1], out)
    except ImportError:
        from itertools import accumulate
        y = np.array(list(accumulate(out * a, lambda p, x: p * (1 - a) + x)))
    fade = np.clip(t / 0.4, 0, 1) * np.clip((secs - t) / 1.5, 0, 1)
    y = y * fade
    y = y / max(1e-9, np.abs(y).max()) * 0.8
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((y * 32767).astype(np.int16).tobytes())


asyncio.run(main())
