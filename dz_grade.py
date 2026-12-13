"""Nov 27 (James): Danger Zone grade v2. "Better grades for markets that close."

The first 70 settled results showed the old grade (Liquidity + Rules) barely separated winners from losers, and that 11
of the 12 misses were one of four kinds: count / range markets (tweet counts), price-path markets (how low will Bitcoin
go), one news story taking out several contracts at once (4 Jensen Huang contracts), and live TV votes. So the DZ Grade
now has four parts:

  Liquidity  - can you sell back (exit_grade.py, unchanged)
  Rules      - how the result is decided (match_markets.settle_info, unchanged)
  Type       - what kind of market it is (market_type below)
  Flip risk  - how big the price cushion is against how much the price has been moving (flip below; replaces "Chop")

Nov 27 update (James): counting, price-target and live-vote markets are no longer listed at all (exit_grade.curate), so
the grade is Liquidity + Rules + Cushion (flip() below, shown on the site as "Cushion"): the average, rounded toward the
weaker, and a very thin cushion (D) caps it at C. market_type() is still used for that filter. Every row also gets a "story" (story_keys): contracts that ride on the same news. The top 50 keeps one per story.

Nov 29 update (James), v3: the grade is Rules + Cushion + Story (Story counts twice). Story = does one named news story decide it (A no, C yes).
Liquidity left the letter (it's still the EXIT bar on every row): in our first 81 results the busiest order books missed
most, so it was pulling good contracts down and propping risky ones up. Weekly AAA gas/diesel markets are a "Measured
average", not a price path, so they can be listed again (6 of 6 paid out; Cushion covers how much they move).

Public data only. Nothing here raises: a row that can't be graded keeps no "dz".
"""
import math
import re

N = {"A": 4, "B": 3, "C": 2, "D": 1}
LET = ["", "D", "C", "B", "A"]
RULES = {"clear": "A", "mixed": "B", "none": "C", "judgement": "D"}

# ---------------------------------------------------------------- market type
COUNT = re.compile(r"#\s*(of\s+)?(tweets|posts)|\btweets?\b|truth social|\bposts?\b.*\b(week|month)\b|how many|number of|"
                   r"\bmentions?\b|\bsay\b.*\btimes\b|\bcount\b", re.I)
RANGE_OUT = re.compile(r"^\s*\$?\d[\d,.]*\s*[kKmM]?\s*(-|–|to)\s*\$?\d[\d,.]*", re.I)
PRICE = re.compile(r"bitcoin|\bbtc\b|ethereum|\beth\b|solana|\bxrp\b|dogecoin|\bcrypto\b|\bprices?\b|all[- ]time high|"
                   r"\bhow (low|high)\b|\bclose[sd]? (above|below|at)\b|s&p|nasdaq|\bdow\b|\b(crude|oil|brent|wti)\b.*\b(high|low|hit|close)|\bgold\b|\bsilver\b|"
                   r"treasury|\byield\b|valuation|market cap|\bipo price\b|\bstock\b|\bshares?\b", re.I)
LIVE = re.compile(r"eliminat|voted off|dancing with the stars|the voice|american idol|survivor|big brother|bachelor|"
                  r"love island|traitors|\bepisode\s+\d+", re.I)
AVG = re.compile(r"\b(us |u\.s\. |national )?(gas|gasoline|diesel) prices? (this week|this month|on|at the end)|\baaa\b.*\b(gas|diesel)\b|\b(gas|diesel)\b.*\baaa\b", re.I)
OFFICIAL = re.compile(r"\bcpi\b|inflation|jobs report|nonfarm|payrolls|unemployment rate|\bgdp\b|\bfed\b|fomc|"
                      r"interest rate|rate decision|bank of (canada|england|japan)|\becb\b|central bank|\bpce\b", re.I)


def market_type(r):
    """-> (letter, short name, plain-English reason)."""
    t, o = r.get("title") or "", r.get("outcome") or ""
    tc = t + " " + (r.get("cat") or "")
    if LIVE.search(t):
        return "D", "Live vote", "decided by a live vote or a judges' call on the night; these have missed most often for their price"
    if COUNT.search(t) or RANGE_OUT.search(o):
        return "D", "Count or range", "one more post, one more point or a few dollars can flip it; count and range markets are our most common miss"
    if AVG.search(t):                                # Nov 29 (James): AAA weekly gas/diesel = a slow published average
        return "B", "Measured average", "settled on a published average (AAA) that moves a cent or two a day; the Cushion check covers how much it moves"
    if PRICE.search(tc):
        return "D", "Price path", "rides on a price that can move fast (crypto, stocks, commodities); one bad day can end it"
    if OFFICIAL.search(t):
        return "A", "Scheduled official number", "settled by a scheduled official release (a rate decision or a government statistic)"
    return "B", "Event", "an event market: a headline can move it, but nothing about its type stands out"


# ---------------------------------------------------------------- flip risk (replaces Chop)
HORIZON = 30          # days: price moves are scaled to the time left, capped at a month (new information dominates after that)


def flip(r):
    """Cushion (price above 50c, the coin-flip line) against the swing we can expect before it settles.
    Expected swing = the 48h range / sqrt(2) as a daily move, x sqrt(days left, capped at 30). Ratio 3+ = A, 2+ = B,
    1+ = C, under 1 = D. Falling (5c+ under its 48h high now) = one letter worse. No 48h history = no reading."""
    c = r.get("ch")
    if not c or len(c.get("pts") or []) < 4:
        return None
    sw = max(float(c.get("sw") or 0), 1.0)                 # a flat line still gets a 1c floor
    daily = sw / math.sqrt(2)
    expect = daily * math.sqrt(max(0.5, min(r["days"], HORIZON)))
    cushion = r["ask"] - 50
    ratio = cushion / expect if expect else 9
    g = "A" if ratio >= 3 else "B" if ratio >= 2 else "C" if ratio >= 1 else "D"
    pts = c["pts"]
    falling = pts[-1] <= max(pts) - 5
    if falling:
        g = LET[max(1, N[g] - 1)]
    level = {"A": "LOW", "B": "LOW", "C": "MEDIUM", "D": "HIGH"}[g]
    word = {"A": "Comfortable", "B": "Comfortable", "C": "Thin", "D": "Very thin"}[g]   # Nov 27 (James): plain words
    txt = ("%.0f¢ above the 50/50 line. Prices like this usually move about %.0f¢ before they settle. %s"
           % (cushion, expect, word))
    if falling:
        txt += ", and sliding: %.0f¢ below its high of the last 2 days" % (max(pts) - pts[-1])
    return {"g": g, "lvl": level, "word": word, "ratio": round(ratio, 2), "falling": falling, "t": txt}


# ---------------------------------------------------------------- stories
# A "story" = a name several contracts ride on. Names come from a short list (countries, leaders, companies, coins,
# central banks) plus people found as "First Last" in normal (not Title Case) titles and outcomes. No chaining: two rows
# are the same story only if they share a name directly, or their titles share 60%+ of their words.
ENT = [(re.compile(p, re.I), k) for p, k in [
    (r"\biran(ian)?\b|hormuz|persian gulf|\birgc\b|khamenei", "Iran"), (r"\bisrael(i)?\b|\bgaza\b|hamas|hezbollah|netanyahu", "Israel"),
    (r"\brussia(n)?\b|kremlin|\bputin\b", "Russia"), (r"\bukrain(e|ian)\b|zelensky|\bkyiv\b", "Ukraine"),
    (r"\btaiwan\b", "Taiwan"), (r"\bchina\b|\bchinese\b|\bxi jinping\b", "China"), (r"venezuela|maduro", "Venezuela"),
    (r"north korea|pyongyang|kim jong", "North Korea"), (r"\bbitcoin\b|\bbtc\b", "Bitcoin"), (r"ethereum|\beth\b", "Ethereum"),
    (r"\bsolana\b", "Solana"), (r"\bcrude\b|\boil\b|\bbrent\b|\bwti\b", "Oil"), (r"\bgold\b", "Gold"),
    (r"\bfed\b|fomc|federal reserve|\bpowell\b", "Fed"), (r"bank of canada", "Bank of Canada"), (r"bank of england", "Bank of England"),
    (r"\becb\b|european central bank", "ECB"), (r"nvidia|jensen huang|\bhuang\b", "Nvidia / Jensen Huang"),
    (r"anthropic|\bclaude\b", "Anthropic"), (r"openai|chatgpt|sam altman", "OpenAI"), (r"\btesla\b", "Tesla"),
    (r"spacex|starship", "SpaceX"), (r"avengers", "Avengers"), (r"\belon\b|\bmusk\b", "Elon Musk"), (r"gamestop", "GameStop"), (r"\bapple\b|iphone", "Apple"),
    (r"hegseth", "Hegseth"), (r"\bvance\b", "JD Vance"), (r"recession", "Recession"), (r"cpi\b|inflation", "Inflation"),
    (r"filibuster", "Filibuster"), (r"shutdown", "Shutdown"), (r"tariff", "Tariffs")]]
STOP = set("""will who what which when where how why the a an and or of in on at by to for from with x vs is be are was
yes no not above below before after between under over end ending next new first last best top highest lowest most
january february march april may june july august september october november december jan feb mar apr jun jul aug sep
sept oct nov dec week month year day today tonight us u.s usa america american trump president administration government
2025 2026 2027 2028 #1 one two three rotten tomatoes score google searched person people world global national
announces announce effective begins continues returns normal decision average price rental company model""".split())
NOT_FIRST = set("will who what which when where how why the a an by before after in on at of is does did can could next "
                "top best new end".split())


def _titlecase(t):
    ws = [w for w in re.findall(r"[A-Za-z]+", t or "") if len(w) > 3]
    return bool(ws) and sum(w[0].isupper() for w in ws) / len(ws) > 0.7


def story_tokens(r):
    o = r.get("outcome") or ""
    text = (r.get("title") or "") + " | " + ("" if RANGE_OUT.search(o) else o)
    out = {k for rx, k in ENT if rx.search(text)}
    for part in ((r.get("title") or ""), o):               # people: "Pete Hegseth", "Kevin Hassett" (not in Title Case titles)
        if not part or _titlecase(part) and part is not o:
            continue
        for a, b in re.findall(r"\b([A-Z][a-zà-ÿ'’-]+)\s+([A-Z][a-zà-ÿ'’-]{2,})\b", part):
            if a.lower() not in NOT_FIRST and b.lower() not in STOP:
                out.add(b)
    return out


def _words(t):
    return {w for w in re.findall(r"[a-z0-9]+", (t or "").lower()) if w not in STOP and len(w) > 2}


def same_story(a, b, ta=None, tb=None):
    ta = story_tokens(a) if ta is None else ta
    tb = story_tokens(b) if tb is None else tb
    if ta & tb:
        return True
    wa, wb = _words(a.get("title")), _words(b.get("title"))
    return bool(wa and wb and len(wa & wb) / len(wa | wb) >= 0.6)


# ---------------------------------------------------------------- story (v3, Nov 29)
SCORE = re.compile(r"rotten tomatoes|metacritic|\bimdb\b|box office|opening weekend", re.I)   # a published score, not a headline
def story_part(r):
    """Nov 29 (James): does one news story decide this? Our first 81 results: all 33 contracts on a measured number with
    no named person, company or country (weekly shipping traffic, AAA gas, review scores, token usage) paid out; the 48
    tied to a named story paid out 71%, and all 14 misses were among them (4 on one Jensen Huang headline).
    A = a measured number or a scheduled official release, C = rides on a named news story. -> (letter, name, text)."""
    names = sorted(story_tokens(r))
    if market_type(r)[1] in ("Scheduled official number", "Measured average") or SCORE.search(r.get("title") or ""):
        return "A", "", "settled on a measured number or an official release, so no single headline can flip it"
    if not names:
        return "A", "", "no single person, company or country in the news decides it, so one headline is unlikely to flip it"
    nm = " / ".join(names[:2])
    return "C", nm, "tied to a story in the news (%s): one headline can flip it overnight, so it needs more cushion than its price suggests" % nm


# ---------------------------------------------------------------- the grade
def grade(r):
    """-> r["dz"] = {"g", "parts": {"liq","rules","type","flip"}, "why": {...}, "type": name, "flip": {...}} or None."""
    e, s = r.get("ex"), r.get("st") or {}
    parts, why = {}, {}
    if e:
        parts["liq"] = e["g"] if e.get("usd") else "D"
    if s.get("g") in RULES:
        parts["rules"] = RULES[s["g"]]
    tg, tname, ttxt = market_type(r)                # Nov 27 (James): kept for the record only; risky kinds aren't listed
    f = flip(r)
    if f:
        parts["flip"], why["flip"] = f["g"], f["t"]
    if "liq" not in parts or "rules" not in parts:
        return None
    sg, sname, stxt = story_part(r)                 # Nov 29 (James): v3 = Rules + Cushion + Story. Liquidity stays on the row
    parts["story"], why["story"] = sg, stxt          # (EXIT bar) but is no longer in the letter: in our first 81 results the
    used = [parts[k] for k in ("rules", "flip", "story") if k in parts]   # busiest books missed MOST (liquidity A paid 71%, D 100%)
    used.append(sg)                                  # Nov 29 (James): Story counts twice. Named-story contracts paid 71% (all 14 misses),
                                                     # so at best they reach B, and only with clear rules and a comfortable cushion
    g = LET[math.floor(sum(N[v] for v in used) / len(used))]              # average, rounded toward the weaker
    if parts.get("flip") == "D" and N[g] > N["C"]:        # a very thin cushion caps the grade at C
        g = "C"
    if parts.get("rules") == "D" and N[g] > N["C"]:       # Dec 12 (James): Source D (a judgement call, settled on a consensus of
        g = "C"                                           # "credible reporting") caps at C: 2 of 4 paid under v3, 81% vs 88% all-time
    return {"g": g, "parts": parts, "why": why, "type": tname, "flip": f, "story_name": sname, "v": 3}


# ---------------------------------------------------------------- exit watch
def exit_watch(r, listed):
    """Nov 27 (James): facts that say "take another look", never "sell". listed = this contract's track-record entry
    (price when we first listed it "a", its cushion letter then "fg", the most buy orders seen since "exm")."""
    out, z = [], r.get("dz") or {}
    f = z.get("flip") or {}
    if listed:
        a = listed.get("a")
        if a is not None and r["ask"] <= a - 5:
            out.append({"k": "price", "t": "Down %.0f¢ since we first listed it (%.0f¢ then, %.0f¢ now)" % (a - r["ask"], a, r["ask"])})
        if listed.get("fg") in ("A", "B") and f.get("g") in ("C", "D"):
            out.append({"k": "cushion", "t": "Cushion was comfortable when we listed it; now %s" % f.get("word", "thin").lower()})
        m, e = listed.get("exm") or 0, (r.get("ex") or {}).get("usd")
        if e is not None and m >= 1000 and e <= 0.4 * m:
            out.append({"k": "exit", "t": "Fewer buyers to sell to: about $%s of buy orders now, down from $%s" % (format(round(e), ","), format(round(m), ","))})
    if f.get("falling"):
        out.append({"k": "slide", "t": "Sliding: %s" % f["t"].split("sliding: ")[-1] if "sliding: " in f.get("t", "") else "Sliding over the last 2 days"})
    return out


TWIN_GAP = 5.0          # Dec 8 (James): flag when another site has the same contract 5c+ cheaper


def twin_index():
    """(site, url, outcome) -> [(other site, Yes price)] from matches.json, SAME-labelled pairs only (the first site
    in a match is the anchor and has no label)."""
    import json
    idx = {}
    try:
        ms = json.load(open("matches.json")).get("matches") or []
    except Exception:
        return idx
    for m in ms:
        ss = m.get("sites") or {}
        ok = {k: v for k, v in ss.items() if v.get("label") in (None, "SAME") and v.get("url")}
        if len(ok) < 2:
            continue
        for k, v in ok.items():
            for o, p in (v.get("outcomes") or {}).items():
                for k2, v2 in ok.items():
                    if k2 == k:
                        continue
                    if v.get("label") is not None and v2.get("label") is not None:
                        continue                   # two non-anchor sites were each matched to the anchor, not to each other
                    p2 = (v2.get("outcomes") or {}).get(o)
                    if isinstance(p2, (int, float)) and (v2.get("volume24h") or 0) > 0:   # a price someone traded at today
                        idx.setdefault((k, v["url"], o), []).append((k2, float(p2), float(v2.get("volume24h") or 0), float(v.get("volume24h") or 0)))
    return idx


def cheaper_elsewhere(r, idx):
    """{"site", "px", "diff", "lead", "v_other", "v_here"} if another site prices this exact side 5c+ below our listed ask.
    Dec 8 (James): a gap only says the sites disagree, not which one is right. lead = the cheaper site traded more in
    the last 24 h (a busy market usually moves first, so this price may follow); otherwise the cheaper site may simply be
    behind the news. The track record logs both cases to test it."""
    best = None
    for site, yes, v_other, v_here in idx.get((r.get("site"), r.get("url"), r.get("outcome")), []):
        px = yes if r.get("side") == "Yes" else 100 - yes
        diff = r["ask"] - px
        if diff >= TWIN_GAP and (best is None or diff > best["diff"]):
            best = {"site": site, "px": round(px, 1), "diff": round(diff, 1), "lead": v_other > v_here,
                    "v_other": round(v_other), "v_here": round(v_here)}
    return best


def apply(rows):
    n = 0
    tw, ntw = twin_index(), 0
    try:
        import json
        listed = (json.load(open("track.json")).get("open") or {})
    except Exception:
        listed = {}
    for r in rows:
        try:
            d = grade(r)
        except Exception as err:                    # never stop the Danger Zone
            print("DZ grade: %s skipped (%s)" % ((r.get("title") or "")[:30], err))
            d = None
        if d:
            r["dz"] = d
            n += 1
            c = cheaper_elsewhere(r, tw)                # Dec 8 (James): another market rates it less certain
            if c:
                d["twin"] = c
                ntw += 1
            try:
                w = exit_watch(r, listed.get("%s|%s|%s" % (r.get("site"), r.get("id"), r.get("side"))))
                if w:
                    d["watch"] = w
            except Exception as err:
                print("Exit watch: %s skipped (%s)" % ((r.get("title") or "")[:30], err))
    from collections import Counter
    print("DZ cheaper elsewhere (5c+): %d rows" % ntw)
    print("DZ grade v3: %d of %d rows graded %s | types %s | flip %s" % (
        n, len(rows), dict(Counter(r["dz"]["g"] for r in rows if r.get("dz"))),
        dict(Counter(r["dz"]["type"] for r in rows if r.get("dz"))),
        dict(Counter((r["dz"]["flip"] or {}).get("lvl", "-") for r in rows if r.get("dz")))))
