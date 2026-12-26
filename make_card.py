# Alpha Intel Desk: share-preview images ("Today on the desk") for X, Telegram, iMessage etc.
# Reads gaps.json, calendar.json, movers.json and draws:
#   card.jpg       homepage preview: a confirmed price gap (rules checked, $100+ tradeable) + next calendar event + biggest mover
#   card-gaps.jpg  Gap Scanner page preview: top confirmed price gaps (up to 3)
# Then points og:image / twitter:image in index.html and gap-scanner.html at the new images (?v=time),
# so X fetches the fresh picture when a link is shared. To keep the repo small it redraws at most
# every MIN_HOURS unless the top gap or the next event changed.
# Fonts in fonts/ (JetBrains Mono, Space Grotesk; SIL Open Font License). Public market data only.
import hashlib, json, os, re, textwrap
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1200, 630
MIN_HOURS = 3
ET = ZoneInfo("America/New_York")
NAVY, PANEL, LINE = (5, 11, 22), (10, 21, 37), (44, 70, 95)   # Dec 26, 2026: the redesign's navy, cyan and orange
CYAN, AMBER, TEXT, MUTED = (44, 199, 242), (255, 138, 51), (238, 243, 249), (166, 180, 198)
ORANGE, ON_ORANGE = (255, 122, 26), (22, 10, 0)
GREEN, RED = (61, 220, 151), (255, 143, 143)
SITE = {"polymarket": "Polymarket", "kalshi": "Kalshi", "alpha": "Alpha Arcade"}
n = datetime.now(timezone.utc)


def font(name, size):
    return ImageFont.truetype(os.path.join("fonts", name), size)


MONO, MONO_B = "JetBrainsMono-Bold.ttf", "JetBrainsMono-ExtraBold.ttf"
SANS, SANS_B = "SpaceGrotesk-Medium.ttf", "SpaceGrotesk-Bold.ttf"
GREEK = MONO_B                                      # only for the α in the logo
MONO, MONO_B = SANS, SANS_B                         # Dec 26: one font, like the site


def load(name):
    try:
        return json.load(open(name))
    except Exception:
        return {}


def full_title(g):
    """"JD Vance announces a run by...?" + "June 30, 2027" -> one readable line; None when the outcome still needs its own line."""
    if "__" in (g.get("title") or ""):
        return re.sub(r"_{2,}", g["outcome"], g["title"])
    m = re.match(r"(.*\b(?:by|before|on|in))\s*\.\.\.\s*\??$", g.get("title") or "")
    return m.group(1) + " " + g["outcome"] if m and re.search(r"\d{4}", g.get("outcome") or "") else None


def fit(d, text, fnt, width):
    """Cut text with … so it fits in width pixels."""
    if d.textlength(text, font=fnt) <= width:
        return text
    while text and d.textlength(text + "…", font=fnt) > width:
        text = text[:-1]
    return text.rstrip() + "…"


def wrap(d, text, fnt, width, lines):
    words, out, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= width:
            cur = t
        else:
            out.append(cur); cur = w
    out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = fit(d, out[-1] + " …", fnt, width)
    return out


def background():
    img = Image.new("RGB", (W, H), NAVY)
    try:                                           # Dec 26: the homepage's dotted world map (card-map.png), in place of the office photo
        m = Image.open("card-map.png").convert("RGBA")
        img.paste(m, (W - m.width, 0), m)
    except Exception:
        pass
    return img, ImageDraw.Draw(img, "RGBA")


def header(d, sub, stamp=True):
    cx, cy, r = 62, 62, 22                          # α in a crosshair
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=CYAN, width=3)
    for a, b in (((cx - r - 7, cy), (cx - r + 7, cy)), ((cx + r - 7, cy), (cx + r + 7, cy)),
                 ((cx, cy - r - 7), (cx, cy - r + 7)), ((cx, cy + r - 7), (cx, cy + r + 7))):
        d.line([a, b], fill=CYAN, width=3)
    d.text((cx, cy - 1), "α", font=font(GREEK, 34), fill=AMBER, anchor="mm")   # JetBrains Mono has the Greek α
    d.text((100, 36), "Alpha Intel Desk", font=font(MONO_B, 30), fill=TEXT)
    d.text((100, 76), sub, font=font(MONO, 15), fill=MUTED)
    if not stamp:
        return
    stamp = n.astimezone(ET).strftime("%b %-d, %-I:%M %p ET")
    f = font(MONO_B, 20)
    w = d.textlength(stamp, font=f)
    d.ellipse([W - 70 - w - 22, 52, W - 70 - w - 10, 64], fill=CYAN)
    d.text((W - 62 - w, 47), stamp, font=f, fill=CYAN)


def footer(d):
    d.text((44, H - 46), "alphainteldesk.com", font=font(MONO_B, 20), fill=CYAN)
    d.text((W - 44, H - 44), "Polymarket, Kalshi, Alpha Arcade. Not financial advice",
           font=font(MONO, 15), fill=MUTED, anchor="ra")


def price_boxes(d, g, x, y, bw=150, bh=78, gap=12):
    for i, s in enumerate(("polymarket", "kalshi", "alpha")):
        bx = x + i * (bw + gap)
        p = (g.get("prices") or {}).get(s)
        edge = CYAN if s == g["low"]["site"] else LINE
        d.rounded_rectangle([bx, y, bx + bw, y + bh], 8, fill=PANEL, outline=edge, width=2)
        d.text((bx + bw / 2, y + 16), SITE[s], font=font(MONO, 16), fill=MUTED, anchor="mm")
        if p is None:
            d.text((bx + bw / 2, y + 50), "not listed", font=font(MONO, 16), fill=MUTED, anchor="mm")
        else:
            col = CYAN if s == g["low"]["site"] else TEXT   # cheapest in cyan, like the site
            d.text((bx + bw / 2, y + 50), ("%.1f" % p).replace(".0", "") + "¢", font=font(MONO_B, 34), fill=col, anchor="mm")
    return x + 3 * (bw + gap)


def gap_pill(d, g, x, y, h=78):
    d.rounded_rectangle([x, y, x + 168, y + h], 8, fill=ORANGE)
    d.text((x + 84, y + 32), "%.1f¢" % g["net"], font=font(MONO_B, 34), fill=ON_ORANGE, anchor="mm")
    d.text((x + 84, y + 61), "gap after fees", font=font(MONO_B, 18), fill=ON_ORANGE, anchor="mm")


def until(iso):
    s = int((datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) - n).total_seconds())
    if s <= 0:
        return "now"
    dd, hh, mm = s // 86400, s % 86400 // 3600, s % 3600 // 60
    return ("in %dd %dh" % (dd, hh)) if dd else ("in %dh %dm" % (hh, mm))


def next_event(cal):
    best = None
    for x in cal.get("items") or []:
        if x.get("allday") or x.get("kind") == "resolves" or (x.get("impact") or 1) < 2:
            continue
        try:
            t = datetime.strptime(x["date"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except (KeyError, ValueError):
            continue
        if t > n and (best is None or t < best[0]):
            best = (t, x)
    return best[1] if best else None


def confirmed(gl):
    """Dec 21 (James): never feature an unchecked gap. Rules read on both sites (make_gaps.py "checked") and $100+ tradeable."""
    return [x for x in gl if x.get("checked") and ((x.get("fill") or {}).get("usd") or 0) >= 100]


def featured(gl):
    """Nov 10: rotate the featured gap every 3 hours among the top 6, so share previews change.
    Dec 21: only confirmed gaps. None = the card shows its general headline, plus the next calendar event as always."""
    pool = confirmed(gl)[:6]
    return pool[int(n.timestamp() // 10800) % len(pool)] if pool else None


def home_card(gaps, cal, mov):
    img, d = background()
    header(d, "Same question. Different price.")
    gl = gaps.get("gaps") or []
    g = featured(gl)
    y = 128
    if g:
        d.text((44, y), "Price gap " + ("on all 3 sites" if g.get("all3") else "right now, rules confirmed"), font=font(MONO_B, 20), fill=CYAN)
        ft = full_title(g)
        lines = wrap(d, ft or g["title"], font(SANS_B, 40), 1110, 2)
        for i, ln in enumerate(lines):
            d.text((44, y + 26 + i * 46), ln, font=font(SANS_B, 40), fill=TEXT)
        y2 = y + 30 + len(lines) * 46
        if not ft:
            d.text((44, y2), fit(d, "Outcome: " + g["outcome"], font(SANS, 20), 700), font=font(SANS, 20), fill=MUTED)
        xe = price_boxes(d, g, 44, y2 + 36)
        gap_pill(d, g, xe + 8, y2 + 36)
        if g.get("check_note"):                        # Dec 21: wording difference between the two sites
            d.text((44, y2 + 121), fit(d, g["check_note"], font(SANS, 17), 1110), font=font(SANS, 17), fill=AMBER)
        y = y2 + 140
    else:
        d.text((44, y), "Price gaps across Polymarket, Kalshi and Alpha Arcade", font=font(MONO_B, 20), fill=CYAN)
        d.text((44, y + 30), "Live price-gap scanner, updated every 20 minutes", font=font(SANS_B, 36), fill=TEXT)
        d.text((44, y + 84), "Fees included. Rules checked twice a day. Free, no sign-up.", font=font(SANS, 22), fill=MUTED)
        y += 120
    # bottom row: next event (left) and biggest mover (right)
    yb = max(y + 8, 420)
    ev = next_event(cal)
    d.rounded_rectangle([44, yb, 590, yb + 118], 8, fill=PANEL, outline=LINE, width=2)
    d.text((62, yb + 14), "Next up on the calendar", font=font(MONO_B, 17), fill=CYAN)
    if ev:
        d.text((62, yb + 38), fit(d, ev["name"], font(SANS_B, 26), 510), font=font(SANS_B, 26), fill=TEXT)
        when = datetime.strptime(ev["date"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).astimezone(ET)
        d.text((62, yb + 76), when.strftime("%a %b %-d, %-I:%M %p ET"), font=font(MONO, 17), fill=MUTED)
        d.text((572, yb + 76), until(ev["date"]), font=font(MONO_B, 20), fill=AMBER, anchor="ra")
    else:
        d.text((62, yb + 40), "Economic data, the Fed, earnings & more", font=font(SANS_B, 24), fill=TEXT)
    ml = (mov.get("movers") or [])[:3]                 # Nov 10: rotate among the top 3 movers every 3 hours
    mv = ml[int(n.timestamp() // 10800) % len(ml)] if ml else None
    d.rounded_rectangle([610, yb, W - 44, yb + 118], 8, fill=PANEL, outline=LINE, width=2)
    d.text((628, yb + 14), "Biggest move, last 24 hours", font=font(MONO_B, 17), fill=CYAN)
    if mv:
        ch = mv["change"]
        d.text((628, yb + 38), fit(d, mv["title"], font(SANS_B, 24), 510), font=font(SANS_B, 24), fill=TEXT)
        d.text((628, yb + 76), fit(d, mv["outcome"] + ", " + mv["name"], font(MONO, 16), 360), font=font(MONO, 16), fill=MUTED)
        d.text((W - 62, yb + 72), "%+d¢" % round(ch), font=font(MONO_B, 30), fill=GREEN if ch > 0 else RED, anchor="ra")
    footer(d)
    return img


def gaps_card(gaps):
    img, d = background()
    header(d, "Gap Scanner")
    gl = confirmed(gaps.get("gaps") or [])[:3]
    d.text((44, 120), "Top confirmed price gaps, after fees", font=font(MONO_B, 19), fill=CYAN)
    y = 152
    for g in gl:
        d.rounded_rectangle([44, y, W - 44, y + 132], 10, fill=PANEL,
                            outline=LINE if g.get("all3") else LINE, width=2)
        tag = "All 3 sites  " if g.get("all3") else ""
        if tag:
            d.rounded_rectangle([62, y + 14, 62 + d.textlength("All 3", font=font(MONO_B, 13)) + 14, y + 34], 3, fill=AMBER)
            d.text((69, y + 17), "All 3", font=font(MONO_B, 13), fill=ON_ORANGE)
        tx = 62 + (d.textlength("All 3", font=font(MONO_B, 13)) + 24 if tag else 0)
        d.text((tx, y + 12), fit(d, full_title(g) or g["title"], font(SANS_B, 24), W - 44 - 18 - tx), font=font(SANS_B, 24), fill=TEXT)
        if g.get("check_note"):
            for i, ln in enumerate(wrap(d, g["check_note"], font(SANS, 14), 226, 4)):
                d.text((62, y + 44 + i * 18), ln, font=font(SANS, 14), fill=AMBER)
        elif not full_title(g):
            d.text((62, y + 98), fit(d, g["outcome"], font(SANS, 18), 230), font=font(SANS, 18), fill=MUTED)
        price_boxes(d, g, 300, y + 46, bw=170, bh=72)
        gap_pill(d, g, W - 44 - 18 - 168, y + 46, h=72)
        y += 146
    if not gl:
        d.text((44, 200), "No confirmed gap right now. See the live board.", font=font(SANS_B, 34), fill=TEXT)
        y = 270
    if len(gl) < 3:                                    # Dec 21: fill the rest with what "confirmed" means
        d.text((62, y + 8), "To get on this card, a gap needs", font=font(MONO_B, 18), fill=CYAN)
        for i, ln in enumerate(("Its rules read on both sites", "$100+ that can really be traded")):
            d.text((62, y + 40 + i * 36), "✓", font=font(GREEK, 22), fill=CYAN)
            d.text((94, y + 38 + i * 36), ln, font=font(SANS_B, 23), fill=TEXT)
        if len(gl) < 2:
            d.text((62, y + 120), "More gaps are on the live board, marked confirmed or pending", font=font(SANS, 20), fill=MUTED)
    footer(d)
    return img


def point(page, img_url):
    """Point a page's og:image / twitter:image at the new picture."""
    try:
        h = open(page).read()
    except Exception:
        return
    h2 = re.sub(r'(<meta property="og:image" content=")[^"]*(")', r"\g<1>" + img_url + r"\2", h)
    if 'name="twitter:image"' in h2:
        h2 = re.sub(r'(<meta name="twitter:image" content=")[^"]*(")', r"\g<1>" + img_url + r"\2", h2)
    else:
        h2 = h2.replace('<meta name="twitter:card"', '<meta name="twitter:image" content="' + img_url + '">\n<meta name="twitter:card"', 1)
    if h2 != h:
        open(page, "w").write(h2)


def main():
    gaps, cal, mov = load("gaps.json"), load("calendar.json"), load("movers.json")
    gl = gaps.get("gaps") or []
    top = featured(gl) or {}
    ev = next_event(cal) or {}
    key = hashlib.md5(json.dumps([top.get("title"), top.get("outcome"), ev.get("name"), int(n.timestamp() // 10800),
                                  [g.get("title") for g in confirmed(gl)[:3]]]).encode()).hexdigest()[:10]
    st = load("card_state.json")
    age = (n.timestamp() - st.get("ts", 0)) / 3600
    if st.get("key") == key and age < MIN_HOURS and os.path.exists("card.jpg"):
        print("Card: unchanged, %.1fh old - not redrawn" % age)
        return
    home_card(gaps, cal, mov).save("card.jpg", quality=84, optimize=True, progressive=True)
    gaps_card(gaps).save("card-gaps.jpg", quality=84, optimize=True, progressive=True)
    v = n.strftime("%Y%m%d%H%M")
    point("index.html", "https://alphainteldesk.com/card.jpg?v=" + v)
    point("gap-scanner.html", "https://alphainteldesk.com/card-gaps.jpg?v=" + v)
    json.dump({"key": key, "ts": n.timestamp(), "v": v}, open("card_state.json", "w"))
    print("Card: redrawn (v=%s) | top gap: %s | next: %s" % (v, top.get("title", "-")[:50], ev.get("name", "-")))


if __name__ == "__main__":
    main()
