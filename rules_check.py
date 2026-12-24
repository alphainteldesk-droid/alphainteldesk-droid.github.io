# Dec 22, 2026 (James): one place where every feature gets our own rules checks (verified_pairs.json).
# "Fix all three, add filters going forward to all the checks": a pair we read and found DIFFERENT must not be shown as the
# same question anywhere (Gap Scanner, Also on Alpha Arcade, Momentum "also", Danger Zone other-site prices, Alpha Pulse,
# Upcoming expirations, Conflict Radar...). They all read matches.json, so it is cleaned once, right after matching.
#   clean(rows)                    -> (rows to keep, rows/sites taken out, for the Rule Risk page)
#   confirmed(title, outcome, sites) -> "YYYY-MM-DD" when we read the rules on all those sites and they match, else None
# verified_pairs.json entry: "sites" = the two sites read; "result" same/different; "only": true = that outcome only;
# "odd": "<site>" (Dec 22) = on a market listed on all three sites, the one whose rules differ from the other two.
import copy
import json
from datetime import datetime, timezone

CHECK_DAYS = 14                        # same as make_gaps.py


def load():
    try:
        return json.load(open("verified_pairs.json")).get("pairs", {})
    except Exception as err:
        print("Rules check: verified_pairs.json not read:", err)
        return {}


def confirmed(title, outcome, sites, ver=None):
    v = (load() if ver is None else ver).get("%s|%s" % (title, outcome)) or {}
    if v.get("result") != "same" or len(sites) < 2 or not set(sites) <= set(v.get("sites") or []):
        return None
    try:
        age = (datetime.now(timezone.utc) - datetime.strptime(v["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)).days
    except Exception:
        return None
    return v["date"] if age <= CHECK_DAYS else None


def _drop_sites(row, v):
    """Which site(s) of this row must go so that no two sites with different rules are left side by side."""
    have, read = set(row["sites"]), set(v.get("sites") or [])
    if len(read) != 2 or not read <= have:
        return set()
    if len(have) == 2:
        return have                                        # nothing left to compare
    if v.get("odd") in have:
        return {v["odd"]}
    if "alpha" in read:
        return read - {"alpha"}
    twin = [s for s in read if ((row["sites"][s].get("fine") or {}).get("twin"))]   # same words as Alpha's rules
    return read - {twin[0]} if len(twin) == 1 else read   # can't tell which one Alpha matches: compare with neither


def _reprice(row):
    ps = {s: p for s, p in (row.get("prices") or {}).items() if s in row["sites"]}
    row["prices"] = ps
    v = [p for p in ps.values() if p is not None]
    row["gap"] = round(max(v) - min(v), 1) if len(v) >= 2 else None


def clean(rows, ver=None):
    ver = load() if ver is None else ver
    diff, same = {}, {}
    for k, v in ver.items():
        t, o = k.rsplit("|", 1)
        if v.get("result") == "different":
            diff.setdefault(t, []).append((o, v))
        elif v.get("result") == "same":
            same.setdefault(t, set()).add(o)
    keep, out = [], []
    for row in rows:
        gone = False
        for o, v in diff.get(row.get("title"), []):
            drop = _drop_sites(row, v)
            if not drop:
                continue
            ok = same.get(row["title"], set())
            if v.get("only") or (ok and not v.get("odd")):                        # only some outcomes differ: take those prices out, keep the rest
                for s in (drop if len(drop) < len(row["sites"]) else sorted(drop)[:1]):
                    outs = row["sites"][s].get("outcomes") or {}
                    for x in [x for x in outs if (x == o if v.get("only") else (x not in ok or s == v.get("odd")))]:
                        del outs[x]
                    if (row.get("prices") or {}).get(s) is not None and row.get("outcome") not in outs:
                        row["prices"].pop(s)
                        _reprice(row)
                continue
            was = copy.deepcopy(row)
            was["rules_note"], was["rules_sites"] = v.get("note") or "", sorted(v.get("sites") or [])
            out.append(was)
            if len(row["sites"]) - len(drop) < 2:
                gone = True
                break
            row["not_compared"] = {s: row["sites"][s].get("url") for s in drop}
            for s in drop:
                del row["sites"][s]
            left = [x for s, x in row["sites"].items() if s != "alpha" and x.get("score") is not None]
            if "alpha" in row["sites"] and left:           # Dec 23: judge the row on the sites that are still compared
                row["score"] = min(x["score"] for x in left)
                row["label"] = "SAME" if row["score"] >= 90 else "SIMILAR"
                row["flags"] = list(dict.fromkeys(f for x in left for f in x.get("flags") or []))
            _reprice(row)
        if not gone:
            keep.append(row)
    return keep, out
