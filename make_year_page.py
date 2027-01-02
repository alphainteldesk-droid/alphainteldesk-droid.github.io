"""2027-dates.html (Jan 2, 2027, owner): "a 2027 big dates page with live odds beside each date".
The dates are written into the page from year_dates.json (so search engines and people without scripts see them); year-dates.js fills in the odds
from calendar.json. Run by hand after changing year_dates.json: python3 make_year_page.py"""
import html, json
from datetime import datetime, timedelta, timezone

E = html.escape
URL = "https://alphainteldesk.com/2027-dates.html"
TITLE, DESC = "2027 Big Dates, With Live Odds | Alpha Intel Desk", "Fed decisions, elections, the US funding deadline, the trade truce and the Oscars: 2027's big dates, with live odds from Polymarket, Kalshi and Alpha Arcade."


def et(ev):
    """Eastern time. Daylight time runs Mar 14 to Nov 7 in 2027."""
    d = datetime.strptime(ev["date"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    off = 4 if datetime(2027, 3, 14, 7, tzinfo=timezone.utc) <= d < datetime(2027, 11, 7, 6, tzinfo=timezone.utc) else 5
    return d - timedelta(hours=off)


def row(ev):
    d = et(ev)
    when = ('<b>%s</b><small>date to come</small>' % ev["when"][:3]) if ev.get("when") else '<small>%s</small><b>%d</b><small>%s</small>' % (d.strftime("%b"), d.day, d.strftime("%a"))
    return ('<li class="yd" id="%s" data-k="%s" data-t="%s"%s><div class="yd-d">%s</div><div class="yd-n"><h3>%s%s</h3><p>%s</p></div><div class="yd-o">%s</div></li>'
            % (ev["k"], ev["k"], ev["date"], ' data-est="1"' if ev.get("when") else "", when, E(ev["name"]),
               ' <span class="yd-m">Moved. Was %s</span>' % E(ev["was"]) if ev.get("was") else "", E(ev["note"]),
               '<p class="mu">Loading odds&hellip;</p>' if ev.get("m") else '<p class="mu">No market on this yet</p>'))


def main():
    evs = json.load(open("year_dates.json", encoding="utf-8"))["events"]
    s = open("top-traders.html", encoding="utf-8").read()
    import re
    s = re.sub(r"<title>.*?</title>", "<title>%s</title>" % E(TITLE), s, count=1)
    s = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % E(DESC), s, count=1)
    s = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + E("2027 Big Dates, With Live Odds"), s)
    s = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + E(DESC), s)
    s = s.replace("https://alphainteldesk.com/top-traders.html", URL).replace('<script src="/sites.js?v=2" defer></script>\n', "")
    s = re.sub(r"<style>\n\.dk \.cols.*?</style>", "", s, flags=re.S)
    s = re.sub(r"/desk\.css\?v=\d+", "/desk.css?v=" + re.search(r"desk\.css\?v=(\d+)", open("index.html").read()).group(1), s)
    a, b, c = s.index("<main"), s.index("<footer"), s.index("</footer>") + 9
    moved = [e for e in evs if e.get("was")]
    gcal = "https://calendar.google.com/calendar/render?cid=webcal%3A%2F%2Falphainteldesk.com%2Fcatalyst-calendar.ics"
    body = ('<main class="pg">\n  <h1>2027 big dates, with live odds</h1>\n'
            '  <p class="ld">Dates move. Prices move more. Bookmark this page and check what traders expect before each one. <span class="mu" id="yd-u"></span></p>\n'
            '  <div class="pn yd-x" id="yd-x" hidden></div>\n'
            '  <ol class="yd-l">' + "".join(row(e) for e in evs) + '</ol>\n'
            '  <div class="pn yd-c"><div><h2 class="h">Keep these on your phone</h2><p class="t2">Our free calendar adds dates as they get close, about 45 days ahead. If one moves, yours updates too.</p></div>'
            '<div class="yd-b"><a class="bs c" href="%s" target="_blank" rel="noopener" data-goatcounter-click="year-cal-google">Google Calendar</a><a class="bs" href="webcal://alphainteldesk.com/catalyst-calendar.ics" data-goatcounter-click="year-cal-apple">Apple Calendar</a><button type="button" class="bs" id="yd-s">Share this page</button></div></div>\n'
            '  <details class="dp"><summary>How this page works</summary><div class="ddb">'
            '<div class="qa"><b>What do the odds mean?</b><span>50¢ means traders see about a 50%% chance. Prices update about every 20 minutes.</span></div>'
            '<div class="qa"><b>Do all three sites ask the same question?</b><span>Not always. Rules can differ in ways that change who gets paid. Our <a class="ac" href="/rule-risk.html">Rules Check</a> shows where.</span></div>'
            '<div class="qa"><b>Why do some dates say &ldquo;Moved&rdquo;?</b><span>The date changed after it was first set. %d of these already have.</span></div>'
            '<div class="qa"><b>Where do the dates come from?</b><span>%s. Checked January 2, 2027.</span></div></div></details>\n'
            '  <p class="t2" style="margin:18px 0 0">For the next two weeks, day by day, see the <a class="ac" href="/calendar.html">Catalyst Calendar</a>.</p>\n'
            '  <p class="mu sm" style="margin:12px 0 0">Odds are what traders pay, not a forecast from us. Always check each site\'s rules before you trade.</p>\n</main>\n\n'
            % (gcal, len({e["name"].split(",")[0] for e in moved}), ", ".join(dict.fromkeys(e["src"] for e in evs if not e["src"].startswith("Estimate")))))
    s = s[:a] + body + s[b:c] + '\n\n<script src="/year-dates.js?v=1"></script>\n</body>\n</html>\n'
    open("2027-dates.html", "w", encoding="utf-8").write(s)
    print("2027 dates page:", len(evs), "events,", len(moved), "moved")


main()
