"""What moved first (Jan 1, 2027, owner): for every flare-up on the heat map, the order things happened: market moves, planes, searches, headlines, outages.
A signal is "up" when the heat map calls it strong (clearly above that area's normal) on 2+ updates; gaps under 6 h are one episode.
A flare-up = an area's score at 65+ on two updates in a row, after 12 h below. We log signals that started within 24 h before it, until 12 h after.
The misses are counted too: how many market moves were followed by new conflict headlines within 48 h. Called by warroom.py on every update.
State: warroom_hist.json "first". Page: warroom.json "first"."""
H = 3600
HOT, GAP, BEFORE, AFTER = 65, 6 * H, 24 * H, 12 * H
NEWS = ("radar", "news")


def step(st, t, hotspots):
    """Add one heat map reading. hotspots = [{id, name, score, strong, why}]"""
    ep, ev, hi = st.setdefault("ep", {}), st.setdefault("ev", []), st.setdefault("hi", {})
    st.setdefault("since", round(t))
    for h in hotspots:
        if h.get("strong") is None:
            continue
        a, E = h["id"], ep.setdefault(h["id"], {})
        st.setdefault("a0", {}).setdefault(a, round(t))
        why = {w["k"]: w for w in reversed(h.get("why") or [])}
        for k in h["strong"]:
            L = E.setdefault(k, [])
            w = why.get(k) or {}
            if L and t - L[-1][1] <= GAP:
                L[-1][1], L[-1][2] = round(t), L[-1][2] + 1
            else:
                L.append([round(t), round(t), 1, (w.get("t") or "")[:170], w.get("u") or ""])
            E[k] = [e for e in L if t - e[1] < 40 * 86400][-40:]
        x = hi.setdefault(a, {"n": 0, "last": 0})
        if (h.get("score") or 0) >= HOT:
            x["n"] += 1
            if x["n"] == 1:
                x["t"] = round(t)
            if x["n"] == 2 and x["t"] - x["last"] >= 12 * H:
                ev.append({"a": a, "name": h["name"], "t": x["t"], "peak": h["score"], "sig": {}})
            if x["n"] >= 2:
                x["last"] = round(t)
        else:
            x["n"] = 0
        for e in ev:
            if e["a"] != a or t - e["t"] > AFTER:
                continue
            e["peak"] = max(e["peak"], h.get("score") or 0)
            for k, L in E.items():
                for s in L:
                    if s[2] >= 2 and e["t"] - BEFORE <= s[0] and s[1] >= e["t"] - GAP:
                        if k not in e["sig"] or s[0] < e["sig"][k][0]:
                            e["sig"][k] = [s[0], s[3], s[4]]
    st["ev"] = ev[-60:]
    record(st, t)
    return st


def record(st, now):
    """The permanent log (Jan 1, owner: "collect data so we can see patterns over time"). One row per alert, written 48 h after it started, when we know how it
    played out, and never removed: [area, signal, start, what else was up then, hours to the next new headlines or None, hours to the next market move or None]"""
    log = st.setdefault("log", [])
    done = {(r[0], r[1], r[2]) for r in log[-1500:]}
    for a, E in st["ep"].items():
        for k, L in E.items():
            for s in L:
                if s[2] < 2 or now - s[0] < 48 * H or (a, k, s[0]) in done:
                    continue
                nxt = lambda keys: min([x[0] - s[0] for q in keys for x in E.get(q, []) if x[2] >= 2 and 0 < x[0] - s[0] <= 48 * H] or [None], key=lambda v: 1e9 if v is None else v)
                with_ = sorted(q for q, M in E.items() if q != k and any(x[2] >= 2 and x[0] <= s[0] <= x[1] + GAP for x in M))
                n_, m_ = nxt(NEWS), nxt(("markets",))
                log.append([a, k, s[0], with_, None if n_ is None else round(n_ / H, 1), None if m_ is None else round(m_ / H, 1)])
    log.sort(key=lambda r: r[2])


def patterns(st, now):
    """What usually happens in the 48 h after an alert, next to what happens in ANY 48 h in the same areas (the fair comparison)."""
    log, a0 = st.get("log") or [], st.get("a0") or {}
    end = now - 48 * H

    def base(areas, keys):
        """Chance that new headlines / a market move start within 48 h of a random moment, averaged over the areas the alerts came from."""
        c, tot = {}, 0
        for a in set(areas):
            span, cov, last = end - a0.get(a, now), 0, 0
            for o in sorted(r[2] for r in log if r[0] == a and r[1] in keys):
                lo, hi_ = max(o - 48 * H, a0[a], last), min(o, end)
                cov += max(0, hi_ - lo); last = max(last, hi_)
            c[a] = cov / span if span > 0 else 0
        return 100 * sum(c[a] for a in areas) / len(areas) if areas else 0

    def row(name, rs):
        ar, n = [r[0] for r in rs], len(rs)
        o = {"k": name, "n": n}
        for f, i, keys in (("news", 4, NEWS), ("mkt", 5, ("markets",))):
            hit = sorted(r[i] for r in rs if r[i] is not None)
            o[f] = {"pct": round(100 * len(hit) / n), "base": round(base(ar, keys)), "h": hit[len(hit) // 2] if hit else None, "hits": len(hit)}
        return o
    one = {}
    two = {}
    for r in log:
        one.setdefault(r[1], []).append(r)
        for q in r[3]:
            two.setdefault(" + ".join(sorted((r[1], q))), []).append(r)
    return {"since": st.get("since"), "alerts": len(log), "one": sorted([row(k, v) for k, v in one.items()], key=lambda o: -o["n"]),
            "two": sorted([row(k, v) for k, v in two.items() if len(v) >= 5], key=lambda o: -o["n"])[:12]}


def summary(st, now):
    """For the page: the last flare-ups with both a market move and headlines, and the honest count."""
    out, first, both = [], 0, 0
    for e in reversed(st.get("ev") or []):
        g = e["sig"]
        news = min([g[k][0] for k in NEWS if k in g] or [0])
        if not news or "markets" not in g:
            continue
        both += 1
        first += g["markets"][0] < news
        if len(out) < 5:
            rows = sorted([{"k": k, "t": v[0], "what": v[1], "u": v[2]} for k, v in g.items() if k != "news" or "radar" not in g or True], key=lambda r: r["t"])
            out.append({"name": e["name"], "a": e["a"], "t": e["t"], "peak": e["peak"], "news": news, "rows": rows})
    n = hit = 0
    for a, E in (st.get("ep") or {}).items():
        heads = [s[0] for k in NEWS for s in E.get(k, []) if s[2] >= 2]
        for s in E.get("markets", []):
            if s[2] >= 2 and now - s[0] >= 48 * H:
                n += 1
                hit += any(0 < x - s[0] <= 48 * H for x in heads)
    return {"since": st.get("since"), "events": out, "both": both, "market_first": first, "all": len(st.get("ev") or []), "moves": n, "followed": hit, "pat": patterns(st, now)}


STEPS = (("markets", ("markets",)), ("trends", ("trends",)), ("planes", ("flights", "station", "landed")), ("headlines", NEWS))


def moving_now(st, now, areas, movers, about):
    """The live part (Jan 1, owner: work the Momentum Scanner into this section): every watched area with a market on the Momentum Scanner right now, what is
    moving there, and which of the other steps are up. Steps use the same "strong" rule as the timelines. Nothing here says what happens next."""
    out = []
    for h in areas:
        mv = [m for m in movers if about(m["title"], h)]
        if not mv:
            continue
        E = (st.get("ep") or {}).get(h["id"]) or {}
        steps = {}
        for name, keys in STEPS:
            on = [e[0] for k in keys for e in E.get(k, [])[-1:] if now - e[1] <= 45 * 60]
            steps[name] = min(on) if on else None
        if steps["markets"] is None:
            steps["markets"] = -1                                # on the scanner, but not unusual for this area yet
        out.append({"a": h["id"], "name": h["name"], "steps": steps, "n": len(mv),
                    "mv": [{k: m.get(k) for k in ("title", "outcome", "site", "price", "change", "url", "also")} for m in sorted(mv, key=lambda m: -abs(m["change"]))[:3]]})
    out.sort(key=lambda o: (-sum(v is not None and v > 0 for v in o["steps"].values()), -max(abs(m["change"]) for m in o["mv"])))
    return out[:5]
