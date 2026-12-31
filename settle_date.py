# Alpha Intel Desk: settle_date.py (Dec 27, 2026, owner). The date an option of a "...by...?" market really settles.
# The feeds stamp every option with one date for the whole event (its first or its last), so "March 31, 2027" could show
# "settles Dec 31, 2026". For these markets the option IS a date: 11:59 PM ET that day is the last moment it can settle.
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

_BY = re.compile(r"\b(by|before|through|until)\s*(\.{3}|…|_{2,})", re.I)
F = "%Y-%m-%dT%H:%M:%SZ"


def settle(title, outcome, close):
    if not _BY.search(title or ""):
        return close
    try:
        d = datetime.strptime(str(outcome).strip(), "%B %d, %Y").replace(hour=23, minute=59, tzinfo=ZoneInfo("America/New_York"))
        return d.astimezone(timezone.utc).strftime(F)
    except ValueError:
        return close


def latest(row):
    """The last date any option of this market can settle: is the market still worth reading at all?"""
    outs = {o for s in (row.get("sites") or {}).values() for o in (s.get("outcomes") or {})}
    return max([row["close"]] + [settle(row.get("title"), o, row["close"]) for o in outs])
