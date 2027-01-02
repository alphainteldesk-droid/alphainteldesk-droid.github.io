"""Early signals and the Signal Grade (Jan 1, 2027, owner: "make it like a grading system ... connect the dots and give a grade of a probability with enough
data collected"). COLLECTING ONLY: nothing here is on the site and nothing here touches the heat score.

match_markets.py calls snapshot() with every Polymarket, Kalshi and Alpha price it already holds; warroom.py calls run() at the end of its work.
Each watched area gets points for seven factors, 0 to 100. The points below are a FIRST GUESS (version 1). Every 12 hours, and whenever a grade goes up, a row is
logged with the factors; 48 h later the row gets its outcome: did new headlines start, and how far did conflict prices move after 6, 24 and 48 h. The quiet
rows matter as much as the loud ones: they are the usual rate a grade has to beat. A grade gets a percentage only after 30 finished rows, measured, never guessed.
State: warroom_hist.json "early". Change a weight or a rule = raise V, so old and new rows are never mixed.
"""
import hashlib, json, re
H, V = 3600, 2                                              # 2 = Jan 2: politics and "where will they meet" left out, one-hour blips left out, GPS history kept
SNAP = "early_px.json"                                      # written and read inside one update, never saved to the site
MAXP = {"speed": 20, "linked": 20, "near": 15, "money": 10, "traders": 15, "planes": 10, "searches": 10}
GRADES = (("A", 70), ("B", 50), ("C", 30), ("D", 15))
MINV = {"polymarket": 5000, "kalshi": 2000, "alpha": 100}   # money traded in 24 h (Kalshi: contracts) before a move counts
NEED = 30


def grade(s):
    return next((g for g, m in GRADES if s >= m), "-")


def rules():
    """The direction rules live in warroom.py; read them from there so the two can never drift apart."""
    src = open("warroom.py", encoding="utf-8").read()
    ns = {"re": re}
    for name in ("PEACE", "NO_DIRECTION", "NOT_CONFLICT"):
        i = src.index("\n" + name + " = re.compile(") + 1
        d, j = 0, src.index("(", i)
        while True:                                         # to the bracket that closes re.compile( ... ), skipping strings
            c = src[j]
            if c in "\"'":
                q = c; j += 1
                while src[j] != q:
                    j += 2 if src[j] == "\\" else 1
            elif c == "#":
                j = src.index("\n", j)
            elif c == "(":
                d += 1
            elif c == ")":
                d -= 1
                if not d:
                    break
            j += 1
        exec(src[i:j + 1], ns)
    return ns


# Questions tied to an area that say nothing about fighting: elections, cabinets, courts, EU membership, budgets, recognition, and which place or country.
SKIP = re.compile(r"(?i)^(?:where|which|how much)\b|×|\b(?:prime minister|presidential|president of|next government|new government|government sworn|cabinet|parliament|budget|schengen|join the e\.?u\.?|referendum|"
                  r"nomination|file to run|parties|dissolved|prison|be arrested|arrested by|recogniz\w*|open its land border|ratify)\b")
_R = None


def toward(title):
    """+1 if a rising price means more conflict, -1 if it means calm, 0 if neither."""
    global _R
    if SKIP.search(title or ""):
        return 0
    _R = _R or rules()
    if _R["NO_DIRECTION"].search(title or "") or _R["NOT_CONFLICT"].search(title or ""):
        return 0
    return -1 if _R["PEACE"].search(title or "") else 1


MORE = re.compile(r"(?i)\b(leadership|regime|embassy|evacuat\w*|martial law|coup|assassinat\w*|killed|captured|in (?:us )?custody|nuclear)\b")


def in_area(title, h):
    """war_areas.about() plus the questions it leaves out: "Iran leadership change by...?" was the biggest Iran mover on Jan 1 and was tied to no area."""
    import war_areas as W
    return W.about(title, h) or bool(MORE.search(title or "") and not W.BAD.search(title or "") and W.names(title, h["terms"]) and not W.names(title, h.get("exclude") or ""))


def snapshot(alpha, sites, now, out=SNAP):
    import war_areas
    try:
        cfg = json.load(open("warroom_config.json"))
    except Exception:
        cfg = {}
    areas, rows = war_areas.configured(cfg), []
    for site, L in (("polymarket", sites.get("polymarket") or []), ("kalshi", sites.get("kalshi") or []), ("alpha", alpha or [])):
        for e in L:
            t = e.get("title") or ""
            at = [h["id"] for h in areas if in_area(t, h)]
            d = toward(t) if at else 0
            if not d:
                continue
            for lab, p in (e.get("outcomes") or {}).items():
                end = (e.get("ends") or {}).get(lab) or e.get("end") or 0
                sp = (e.get("spr") or {}).get(lab)
                v = (e.get("v24") or {}).get(lab) if site != "alpha" else e.get("volume24h")
                if p is None or end < now + 12 * H or (sp is not None and sp > 10) or (site == "alpha" and p == 50):
                    continue
                rows.append([at, site, t[:110], lab[:40], round(p, 1), round(v or 0), round(end), d, e.get("url") or ""])
    rows.sort(key=lambda r: -r[5])
    n, keep = {}, []
    for r in rows:
        if any(n.get(a, 0) < 30 for a in r[0]):
            keep.append(r)
            for a in r[0]:
                n[a] = n.get(a, 0) + 1
    json.dump({"at": now, "rows": keep}, open(out, "w"))
    print("Early signals: %d prices in %d areas" % (len(keep), len(n)))


def _then(s, now, ago, slack):
    """The reading closest to `ago` seconds back, or None if there is none within `slack`."""
    c = [x for x in s if abs(now - x[0] - ago) <= slack]
    return min(c, key=lambda x: abs(now - x[0] - ago)) if c else None


def factors(px, now, area, ctx):
    """Points per factor for one area, and what was seen."""
    P, seen = dict.fromkeys(MAXP, 0), {}
    mv = []
    for key, q in px.items():
        if area not in q["a"] or not q["s"] or now - q["s"][-1][0] > 45 * 60:
            continue
        _, p, v = q["s"][-1]
        one, three = _then(q["s"], now, H, 25 * 60), _then(q["s"], now, 3 * H, 40 * 60)
        c1 = (p - one[1]) * q["d"] if one else None
        c3 = (p - three[1]) * q["d"] if three else None
        mv.append({"u": q.get("u") or "", "d": q["d"], "t": q["t"], "l": q["l"], "site": q["site"], "p": p, "v": v, "end": q["end"], "c1": c1, "c3": c3, "v3": three[2] if three else None, "ok": v >= MINV[q["site"]]})
    for m in mv:                                            # a one-hour jump that the 3-hour reading doesn't back up is a blip, or one thin trade
        if m["c1"] is not None and m["c3"] is not None and m["c3"] < m["c1"] / 2:
            m["c1"] = max(0, m["c3"])
    live = [m for m in mv if m["ok"]]
    f1, f3 = max([m["c1"] for m in live if m["c1"] is not None] or [0]), max([m["c3"] for m in live if m["c3"] is not None] or [0])
    P["speed"] = 20 if f1 >= 10 or f3 >= 15 else 10 if f1 >= 5 or f3 >= 8 else 0
    up = [m for m in live if (m["c3"] or 0) >= 4]
    q_ = {re.sub(r"[^a-z]+", " ", m["t"].lower()).strip() for m in up}      # different QUESTIONS, not the dates of one question
    P["linked"] = 20 if len(q_) >= 3 else 12 if len(q_) == 2 else 0
    near, far = [m["c3"] for m in live if m["c3"] is not None and m["end"] - now <= 14 * 24 * H], [m["c3"] for m in live if m["c3"] is not None and m["end"] - now > 30 * 24 * H]
    seen["nf"] = round((max(near) - max(far)) * 10) if near and far else None
    if near and far:
        P["near"] = 15 if max(near) - max(far) >= 8 and max(near) >= 8 else 8 if max(near) - max(far) >= 4 and max(near) >= 4 else 0
    quiet = [m for m in live if m["v3"] and m["v"] >= 1.5 * m["v3"] and m["v"] - m["v3"] >= 2 * MINV[m["site"]] and abs(m["c3"] or 0) < 3 and 5 <= m["p"] <= 95]
    P["money"] = 10 if quiet else 0
    b = (ctx.get("bets") or {}).get(area) or {}
    P["traders"] = min(15, (10 if b.get("regulars") else 0) + (5 if b.get("new", 0) >= 2 else 0))
    strong = ctx.get("strong", {}).get(area) or []
    P["planes"] = 10 if any(k in strong for k in ("flights", "station", "landed")) else 0
    P["searches"] = 10 if "trends" in strong else 0
    seen.update(c1=round(f1, 1), c3=round(f3, 1), q=len(q_), regulars=b.get("regulars", 0), new=b.get("new", 0), lag=(ctx.get("lag") or {}).get(area),
                outages=int("netout" in strong), gps=int("jam" in strong), n=len(live))
    top = max(live, key=lambda m: (max(m["c1"] or 0, m["c3"] or 0), m["v"]), default=None)
    best = {}
    for m in live:                                          # for the page: the biggest mover of each question, real cents (not turned around)
        c = m["c3"] if m["c3"] is not None else m["c1"] or 0
        if abs(c) >= 3 and abs(c) > abs(best.get(m["t"], {"c": 0})["c"]):
            best[m["t"]] = {"site": m["site"], "t": m["t"], "l": m["l"], "p": m["p"], "c": round(c * m["d"], 1), "up": c > 0, "u": m["u"], "v": m["v"]}
    movers = sorted(best.values(), key=lambda m: (not m["up"], -abs(m["c"])))[:2]
    for m in movers:                                        # the same question on Alpha Arcade, if it is listed there
        al = next((q for q in px.values() if q["site"] == "alpha" and q["t"] == m["t"] and q["l"] == m["l"] and q["s"]), None)
        if al and m["site"] != "alpha":
            m["al"], m["au"] = al["s"][-1][1], al.get("u") or ""
    return P, seen, top, movers


def bets(rows, now):
    """Traders, per area, last 6 h (fresh_wallets.py keeps the list; wallets are stored as short codes, never names).
    regulars = put $2,500+ toward conflict now, and did the same in this area on 3+ earlier days. new = first trade under 30 days ago."""
    out = {}
    for a in {r[1] for r in rows}:
        mine = [r for r in rows if r[1] == a and r[2] > 0]
        now_ = [r for r in mine if now - r[4] <= 6 * H]
        days = {}
        for r in mine:
            if now - r[4] > 24 * H:
                days.setdefault(r[0], set()).add(int(r[4] // (24 * H)))
        out[a] = {"regulars": len({r[0] for r in now_ if len(days.get(r[0], ())) >= 3}), "new": len({r[0] for r in now_ if r[5]})}
    return out


def gps(st, jam, now):
    """Keep GPS readings for 90 days, added up in 6-hour blocks (jam = warroom.py's hourly looks of the last 24 h). Returns per area: share of planes with poor
    GPS in the last 6 h, planes, the area's own usual share (everything older than 24 h), and days on file. The CHANGE is the signal: the Gulf is jammed on most days."""
    L, out = st.setdefault("gps", {}), {}
    for a, looks in (jam or {}).items():
        rows, last = L.setdefault(a, []), st.setdefault("gps_at", {}).get(a, 0)
        for t, n, bad in looks:
            if t <= last:
                continue
            b = int(t // (6 * H)) * 6 * H
            if not rows or rows[-1][0] != b:
                rows.append([b, 0, 0])
            rows[-1][1] += n; rows[-1][2] += bad; st["gps_at"][a] = t
        L[a] = rows = [x for x in rows if now - x[0] <= 90 * 24 * H]
        rec, old = [x for x in looks if now - x[0] <= 6.2 * H], [x for x in rows if now - x[0] > 30 * H]
        n, n0 = sum(x[1] for x in rec), sum(x[1] for x in old)
        out[a] = {"pct": round(100 * sum(x[2] for x in rec) / n) if n >= 20 else None, "n": n, "usual": round(100 * sum(x[2] for x in old) / n0) if n0 >= 100 else None,
                  "days": round((now - rows[0][0]) / (24 * H), 1) if rows else 0}
    return out


def run(st, now, hot, ep, areas_shown, jam=None):
    """st = the saved state. hot = the heat map's areas. ep = first_moves.py's alert episodes (for the outcomes)."""
    try:
        snap = json.load(open(SNAP))
    except Exception:
        snap = {"at": 0, "rows": []}
    px = st.setdefault("px", {})
    st.setdefault("since", round(now))
    if now - snap["at"] < H:
        for a, site, t, l, p, v, end, d, u in snap["rows"]:
            k = hashlib.sha1((site + t + l).encode()).hexdigest()[:10]
            q = px.setdefault(k, {"s": []})
            q.update(a=a, site=site, t=t, l=l, end=end, d=d, u=u)
            q["s"].append([round(now), p, v])
    for k in list(px):                                      # every reading for 4 h, then one an hour for 50 h
        s, keep, last = px[k]["s"], [], 0
        for x in s:
            if now - x[0] <= 4 * H or (now - x[0] <= 50 * H and x[0] - last >= 50 * 60):
                keep.append(x); last = x[0]
        px[k]["s"] = keep
        if not keep:
            del px[k]
    def load(f, d):
        try:
            return json.load(open(f))
        except Exception:
            return d
    import war_areas
    B = bets(load("fresh_state.json", {}).get("bets") or [], now)
    lag = {}
    for r in load("alpha_desk.json", {}).get("lag") or []:  # recorded, no points: it says where a visitor could still trade, not what will happen
        for h in war_areas.CORE + war_areas.NEW:
            if in_area(r.get("t"), h) and abs(r.get("dp") or 0) >= 3 and abs(r.get("da") or 0) < 2:
                lag[h["id"]] = max(lag.get(h["id"], 0), round(abs(r.get("d") or 0), 1))
    ctx = {"bets": B, "strong": {h["id"]: h.get("strong") or [] for h in hot}, "lag": lag}
    G = gps(st, jam, now)
    if st.get("v") != V:                                    # new rules: every area starts fresh, so old grades don't block new ones
        st["v"], st["cur"] = V, {}
    rows, cur, log = [], st.setdefault("cur", {}), st.setdefault("log", [])
    for h in hot:
        a = h["id"]
        if a not in areas_shown:
            continue
        P, seen, top, mk = factors(px, now, a, ctx)
        s, c = sum(P.values()), cur.setdefault(a, {"best": 0, "at": 0, "q": 0})
        g = grade(s)
        seen["gpsp"] = [(G.get(a) or {}).get("pct"), (G.get(a) or {}).get("usual")]      # recorded, no points until it proves itself
        news = any(k in ctx["strong"][a] for k in ("radar", "news"))
        rows.append((a, s, g, P, seen, news, mk))
        if now - c["at"] > 24 * H:
            c["best"] = 0                                   # a day without a higher grade: a new alert can start
        rise = s >= 15 and "-DCBA".index(g) > "-DCBA".index(grade(c["best"]))
        if rise or now - c["q"] >= 12 * H:
            log.append({"v": V, "a": a, "t": round(now), "why": "up" if rise else "clock", "s": s, "g": g, "P": P, "x": seen, "news": int(news),
                        "mk": [top["site"], top["t"], top["l"], top["p"]] if top else None, "out": None})
            if rise:
                c["best"], c["at"] = s, round(now)
            else:
                c["q"] = round(now)
    settle(log, px, ep, now)
    st["now"] = {a: [s, g, {k: v for k, v in P.items() if v}] for a, s, g, P, seen, n_, mk in rows if s}
    print("Early signals (collecting):", sorted([(a, s, g, {k: v for k, v in P.items() if v}) for a, s, g, P, seen, n_, mk in rows if s], key=lambda r: -r[1])[:8],
          "| log", len(log), "finished", sum(r["out"] is not None and "h" in r["out"] for r in log), "| prices", len(px))
    tape(st, now, rows, ctx["strong"])
    st["page"] = page(st, now, rows, {h["id"]: h["name"] for h in hot}, G)
    return st


TAPE = ["t", "c1", "c3", "questions", "near minus far x10", "money", "regulars", "new wallets", "signals", "gps %", "gps usual %", "alpha lag", "news", "score"]


def tape(st, now, rows, strong):
    """One line an hour for every area with anything going on, kept 60 days: raw readings, not points, so any signal can be added, dropped or re-weighted later
    and tested on the same past. An hour with no line = all quiet. st["hours"] counts the hours on file, so quiet time can be counted too."""
    if now - st.get("tape_at", 0) < 55 * 60:
        return
    st["tape_at"], T = round(now), st.setdefault("tape", {})
    st["hours"] = [x for x in st.get("hours") or [] if now - x <= 60 * 24 * H] + [round(now)]
    for a, s, g, P, x, news, mk in rows:
        sig = ",".join(sorted(strong.get(a) or []))
        p, u = x["gpsp"]
        v = [round(now), x["c1"], x["c3"], x["q"], x["nf"], int(P["money"] > 0), x["regulars"], x["new"], sig, p, u, x["lag"] or 0, int(news), s]
        L = T.setdefault(a, [])
        if sig or s or x["c1"] >= 2 or x["c3"] >= 2 or x["regulars"] or x["new"] or v[11]:
            L.append(v)
        T[a] = [y for y in L if now - y[0] <= 60 * 24 * H]


def page(st, now, rows, names, G):
    """What the site would show. Graded areas first, then anything whose best grade was in the last 24 h. Parts are lit or half lit; the points stay here."""
    L = []
    for a, s, g, P, seen, news, mk in rows:
        best = max([r for r in st["log"] if r["a"] == a and r["v"] == V and r["why"] == "up" and now - r["t"] <= 24 * H], key=lambda r: r["s"], default=None)
        if g == "-" and not best:
            continue
        j = G.get(a) or {}
        L.append({"a": a, "name": names.get(a, a), "g": g, "s": s, "news": int(news), "on": {k: 2 if v >= 0.7 * MAXP[k] else 1 for k, v in P.items() if v}, "mk": mk,
                  "best": {"g": best["g"], "t": best["t"], "news": best["news"]} if best and best["s"] > s else None,
                  "gps": {k: j.get(k) for k in ("pct", "usual", "days")} if j.get("pct") is not None else None, "out": seen["outages"]})
    L.sort(key=lambda x: (-x["s"], -(x["best"] or {"t": 0})["t"]))
    done = [r for r in st["log"] if r["v"] == V and r["why"] == "up" and r["out"] and "h" in r["out"]]
    return {"rows": L[:5], "since": st["since"], "logged": sum(r["v"] == V and r["why"] == "up" for r in st["log"]), "done": len(done), "need": NEED, "watched": len(rows), "table": table(st) if len(done) >= NEED else None}


def settle(log, px, ep, now):
    """Outcomes. m6 / m24 / m48 = cents the alert's own market moved toward conflict by then. news = hours to the next NEW headline surge within 48 h."""
    by = {(q["site"], q["t"], q["l"]): q for q in px.values()}
    for r in log:
        age = now - r["t"]
        if age > 51 * H or (r["out"] and "h" in r["out"]):
            continue
        o = r["out"] = r["out"] or {}
        q = by.get(tuple(r["mk"][:3])) if r["mk"] else None
        for h in (6, 24, 48):
            if q and "m%d" % h not in o and age >= h * H:
                x = _then(q["s"], now, age - h * H, 70 * 60)
                if x:
                    o["m%d" % h] = round((x[1] - r["mk"][3]) * q["d"], 1)
        if age >= 48 * H:
            on = [e[0] - r["t"] for k in ("radar", "news") for e in (ep.get(r["a"]) or {}).get(k, []) if e[2] >= 2 and 0 < e[0] - r["t"] <= 48 * H]
            o["h"] = round(min(on) / H, 1) if on else -1


def table(st):
    """What each grade was followed by. pct stays None until NEED finished rows; "usual" is every clock row, whatever its grade."""
    done = [r for r in st.get("log") or [] if r["v"] == V and r["out"] and "h" in r["out"] and not r["news"]]
    def line(rs):
        n = len(rs); hit = sum(r["out"]["h"] >= 0 for r in rs); m = sorted(r["out"]["m24"] for r in rs if "m24" in r["out"])
        return {"n": n, "news": hit, "pct": round(100 * hit / n) if n >= NEED else None, "m24": m[len(m) // 2] if m else None}
    out = {g: line([r for r in done if r["g"] == g and r["why"] == "up"]) for g, _ in GRADES}
    out["usual"] = line([r for r in done if r["why"] == "clock"])
    for k in MAXP:
        out["with " + k] = line([r for r in done if r["P"][k]])
    return out
