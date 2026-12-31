# Dec 21, 2026 (owner): markets about a real person's pregnancy, divorce, health or death are never featured in the daily Short
# or the daily Danger Zone X post (bad look for the brand). They stay on the Danger Zone page like any other contract.
# Used by make_short.py and by the daily Short / X post scheduled task.
import re

PRIVATE = re.compile(
    r"\b(divorc\w*|pregnan\w*|miscarr\w*|gives? birth|(have|has|having|expecting) a (baby|child)|baby (born|before|by)|"
    r"hospitali[sz]\w*|diagnos\w*|(has|have|get|gets) cancer|illness|terminally ill|in a coma|overdos\w*|rehab|suicide|"
    r"dies|die (by|before|in)|dead (by|before|in)|death of|passes away|assassinat\w*|"
    r"(health|medical|cognitive) (condition|issue|problem|emergency|event|test|exam|records?))\b", re.I)


def is_private(title, outcome=""):
    return bool(PRIVATE.search((title or "").replace("...", " in").replace("…", " in") + " " + (outcome or "")))
