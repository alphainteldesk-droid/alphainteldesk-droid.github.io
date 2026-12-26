# Alpha Intel Desk: posts the daily digest from markets.json to the Telegram channel.
# The bot token comes from the GitHub secret TELEGRAM_BOT_TOKEN. Never put it in this file.
import json, os, re, urllib.request
from datetime import datetime, timezone
from html import escape
from zoneinfo import ZoneInfo
from topics import topic, noise

CHANNEL = "@alphainteldesk"
SITE = "https://alphainteldesk.com"
from utm import tag as utm_tag
ET = ZoneInfo("America/New_York")

def when(s):
    t = datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ET)
    return t.strftime("%b %-d, %-I:%M %p ET")

def line(m, tail):
    name = escape(m["event"])
    mk = m.get("market") or ""
    if mk and mk != m["event"] and len(mk) <= 40:
        name += " (" + escape(mk) + ")"
    icon = topic(m["event"] + " " + mk, m.get("url", ""))
    return f'{icon} <a href="{escape(m["url"])}">{name}</a>\n   <b>{m["yes"]}% Yes</b> · {tail}'

d = json.load(open("markets.json"))
venues = (("polymarket", "Polymarket"), ("kalshi", "Kalshi"))
parts = ["🛰 <b>THE DESK IS OPEN</b> · " + datetime.now(ET).strftime("%a, %b %-d")]

def gap_key(g):   # same as desk.js A.key(), so the link opens that row on the Gap Scanner
    t, h = (g["title"] + "|" + g["outcome"]).encode("utf-16-le"), 5381
    for k in range(0, len(t), 2):
        h = ((h * 33) ^ (t[k] | t[k + 1] << 8)) & 0xFFFFFFFF
    s = ""
    while True:
        h, r = divmod(h, 36)
        s = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + s
        if not h:
            return s

try:   # Dec 26 (James): the top gap leads the morning post. Same rule as the homepage: rules confirmed, $100+ to fill, largest after fees
    G = json.load(open("gaps.json"))
    age = datetime.now(timezone.utc) - datetime.fromisoformat(G["updated"].replace("Z", "+00:00"))
    ok = [g for g in G["gaps"] if not g.get("inline") and g.get("checked") and ((g.get("fill") or {}).get("usd") or 0) >= 100]
    if G.get("top") and ok and age.total_seconds() < 3 * 3600:
        g = max(ok, key=lambda x: (x["net"], x["fill"]["usd"]))
        t = g["title"]
        if "__" in t:
            t = re.sub(r"_{2,}", lambda _: g["outcome"], t)
        elif re.search(r"\b(by|before|on|in)\s*\.\.\.\s*\??$", t) and re.search(r"\d{4}", g["outcome"]):
            t = re.sub(r"\s*\.\.\.\s*\??$", " ", t) + g["outcome"]
        else:
            t += " (" + g["outcome"] + ")"
        link = utm_tag(SITE + "/gap-scanner.html#g=" + gap_key(g), "telegram", "digest_gap")
        parts.append(f'\n📐 <b>Top gap: {g["net"]:.1f}¢ after fees</b>\n<a href="{escape(link)}">{escape(t)}</a>\n   '
                     f'{g["low"]["name"]} {g["low"]["price"]:g}¢ · {g["high"]["name"]} {g["high"]["price"]:g}¢ · about ${g["fill"]["usd"]:,.0f} to fill')
        if g.get("check_note"):
            parts.append("   <i>" + escape(g["check_note"]) + "</i>")
    else:
        parts.append(f'\n📐 <b>Top gap:</b> none confirmed with $100+ to fill right now. <a href="{escape(utm_tag(SITE + "/gap-scanner.html", "telegram", "digest_gap"))}">See the Gap Scanner</a>')
except Exception as err:
    print("Top gap skipped:", err)

parts.append("\n⏳ <b>Closing soon</b>")
for key, label in venues:
    for m in (d.get("closing_soon") or {}).get(key, []):
        parts.append(line(m, label + " · ⏰ closes " + when(m["closes"])))

new = {k: [m for m in v if not noise(m["event"] + " " + (m.get("market") or ""), m.get("url", ""))]
       for k, v in (d.get("new_markets") or {}).items()}   # Dec 26: no games, esports or daily repeats
if any(new.get(k) for k, _ in venues):
    parts.append("\n🆕 <b>Just listed</b>")
    for key, label in venues:
        for m in new.get(key, []):
            parts.append(line(m, label + " · ✨ new"))

try:   # Nov 17 (James): one Danger Zone contract, linking to its highlighted row on our page (not straight to the other site)
    import dz_link, exit_grade
    top = json.load(open("expiry.json")).get("rows") or []
    pool = [r for r in top if 1 <= r["days"] <= 30 and r.get("site") != "alpha"
            and not exit_grade.PX.search(r["title"] + " " + (r.get("cat") or ""))]   # no daily crypto/price markets
    if pool:
        x = max(pool, key=exit_grade.score)
        nm = x["title"] + ("" if x["outcome"] in ("Yes", x["title"]) else " — " + x["outcome"])
        parts.append("\n🚨 <b>Danger Zone pick</b>")
        parts.append(f'<a href="{escape(utm_tag(dz_link.url(x, top), "telegram", "digest"))}">{escape(nm)}</a>\n   <b>{x["side"].upper()} at {x["ask"]:.0f}¢</b> · '
                     f'+{x["ret"]:.1f}% after fees if right · closes {when(x["close"])}')
except Exception as err:
    print("Danger Zone pick skipped:", err)
parts.append(f'\n📡 Live board, updated hourly: <a href="{utm_tag(SITE, "telegram", "digest")}">alphainteldesk.com</a>')
parts.append("<i>Not financial advice.</i>")

body = json.dumps({"chat_id": CHANNEL, "text": "\n".join(parts), "parse_mode": "HTML",
                   "link_preview_options": {"url": SITE, "prefer_large_media": True}}).encode()
token = os.environ["TELEGRAM_BOT_TOKEN"]
req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body,
                             headers={"Content-Type": "application/json"})
r = json.load(urllib.request.urlopen(req, timeout=30))
print("Posted to Telegram:", r.get("ok"))
