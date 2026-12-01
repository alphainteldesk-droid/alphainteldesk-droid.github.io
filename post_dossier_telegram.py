# Alpha Intel Desk: announce one Dossier on the Telegram channel (Dec 1, 2026).
# Usage: python3 post_dossier_telegram.py <slug>   (run by the "Telegram: post a Dossier" workflow, started by hand)
# Text comes from dossier.json, plus an optional hand-written "tg" field on the item. Same bot as the 7 AM digest.
import json, os, sys, urllib.request
from html import escape
from utm import tag as utm_tag

CHANNEL = "@alphainteldesk"
SITE = "https://alphainteldesk.com"

slug = sys.argv[1]
it = next(x for x in json.load(open("dossier.json"))["items"] if x["slug"] == slug)
url = utm_tag("%s/dossier/%s.html" % (SITE, slug), "telegram", "dossier")
parts = ["🗂 <b>THE DOSSIER · No. %d</b>" % it["n"], "", "<b>%s</b>" % escape(it["title"], quote=False), ""]
parts.append(escape(it.get("tg") or it["dek"], quote=False))
if it.get("call"):
    parts += ["", "📌 <b>Our call:</b> " + escape(it["call"], quote=False)]
parts += ["", '👉 <a href="%s">Read the dossier</a> · free, no sign-up' % escape(url),
          "<i>Opinion, not financial advice. The author may hold positions in markets discussed.</i>"]

body = json.dumps({"chat_id": CHANNEL, "text": "\n".join(parts), "parse_mode": "HTML",
                   "link_preview_options": {"url": url, "prefer_large_media": True}}).encode()
req = urllib.request.Request("https://api.telegram.org/bot%s/sendMessage" % os.environ["TELEGRAM_BOT_TOKEN"], data=body,
                             headers={"Content-Type": "application/json"})
r = json.load(urllib.request.urlopen(req, timeout=30))
print("Telegram:", "posted dossier %s" % slug if r.get("ok") else r)
