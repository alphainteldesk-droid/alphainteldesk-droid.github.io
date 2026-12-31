"""Dec 27, 2026 (owner): every area the heat map watches. "Wherever the heat is, we need that area."

CORE = the nine areas watched since November (their scoring is untouched). NEW = every other trouble spot, scored with the same signals,
the same "2 signals for ELEVATED, 3 for HOT" rule and the same own-normal comparison. An area is SHOWN only while Alpha Arcade,
Polymarket or Kalshi has an open market about it (about(), used by war_odds.py and warroom.py). The others keep learning in the background,
so they are ready the day a market opens.

To add an area: one entry in NEW, one map (regions/<id>.svg + its line in regions/regions.json). boxes = (lat_min, lat_max, lon_min, lon_max),
geos = Google Trends countries, adv = names in US travel advisories, net = internet outage country codes, wiki = Wikipedia articles,
local = web endings and papers based there.
"""
import re

import private_topics

CORE = [
    {"id": "gulf", "name": "Iran & the Gulf", "lat": 27.5, "lon": 54,
     "boxes": [(22, 39, 44, 63)], "geos": ["IR", "AE", "SA", "IL"],
     "gdelt": '(Iran OR Tehran OR Hormuz OR "Persian Gulf" OR IRGC)',
     "terms": "iran, iranian, tehran, hormuz, persian gulf, irgc, khamenei, iranian blockade", "choke": ["Strait of Hormuz"]},
    {"id": "levant", "name": "Israel, Gaza & Lebanon", "lat": 32, "lon": 35.2,
     "boxes": [(29, 34.8, 33, 37)], "geos": ["IL", "LB"],
     "gdelt": '(Israel OR Gaza OR Hezbollah OR Lebanon OR "West Bank")',
     "terms": "israel, israeli, gaza, hamas, hezbollah, lebanon, lebanese, netanyahu, west bank, idf", "choke": []},
    {"id": "redsea", "name": "Red Sea & Yemen", "lat": 15, "lon": 43,
     "boxes": [(10, 22, 36, 52)], "geos": ["YE", "SA"],
     "gdelt": '(Houthi OR Houthis OR Yemen OR "Red Sea" OR "Bab el-Mandeb")',
     "terms": "houthi, houthis, yemen, yemeni, red sea, bab el-mandeb", "choke": ["Bab el-Mandeb Strait", "Suez Canal"]},
    {"id": "ukraine", "name": "Ukraine & Russia", "lat": 49, "lon": 34,
     "boxes": [(44, 57, 22, 45), (53.5, 60, 18, 30)], "geos": ["UA", "RU", "PL"],
     "gdelt": '(Ukraine OR Kyiv OR Kremlin OR Crimea OR Donbas)',
     "terms": "ukraine, ukrainian, kyiv, russia, russian, kremlin, putin, zelensky, crimea, donbas", "choke": []},
    {"id": "taiwan", "name": "Taiwan Strait & South China Sea", "lat": 22, "lon": 119,
     "boxes": [(5, 28, 105, 125)], "geos": ["TW", "PH", "JP"],
     "gdelt": '(Taiwan OR "South China Sea" OR "Taiwan Strait" OR PLA)',
     "terms": "taiwan, taiwanese, south china sea, pla, china invade, invade taiwan", "choke": []},
    {"id": "korea", "name": "Korean Peninsula", "lat": 38.5, "lon": 127.5,
     "boxes": [(33, 43, 124, 132)], "geos": ["KR", "JP"],
     "gdelt": '("North Korea" OR Pyongyang OR "Kim Jong Un")',
     "terms": "north korea, north korean, pyongyang, kim jong", "choke": []},
    {"id": "southasia", "name": "India & Pakistan", "lat": 31, "lon": 72,
     "boxes": [(23, 37, 66, 80)], "geos": ["IN", "PK"],
     "gdelt": '(Kashmir OR "India Pakistan" OR "Pakistan India" OR "Line of Control")',
     "terms": "kashmir, pakistan, pakistani, india pakistan, line of control", "choke": []},
    {"id": "caribbean", "name": "Venezuela & the Caribbean", "lat": 12, "lon": -68,
     "boxes": [(5, 19, -85, -58), (19, 27, -73.9, -58)], "geos": ["VE", "CO"],
     "gdelt": '(Venezuela OR Maduro OR Caracas)',
     "terms": "venezuela, venezuelan, maduro, caracas", "choke": ["Panama Canal"]},
    # Dec 25 (owner): Cuba is its own area. Inside the Venezuela dot its signals were averaged with Venezuela's and
    # Colombia's. The box holds the island, Guantanamo and the Florida Straits; it stops at 25N, south of Miami.
    {"id": "cuba", "name": "Cuba & the Florida Straits", "lat": 21.8, "lon": -79,
     "boxes": [(19, 25, -85.5, -73.9)], "geos": [],
     "gdelt": '(Cuba OR Havana OR Guantanamo)',
     "terms": "cuba, cuban, cubans, havana, guantanamo, guantánamo, diaz-canel, díaz-canel", "choke": []},
]


def _a(id, name, lat, lon, boxes, terms, geos=(), adv=(), net=(), wiki=(), local=(), exclude=""):
    q = [w.strip() for w in terms.split(",")][:5]
    return {"id": id, "name": name, "lat": lat, "lon": lon, "boxes": boxes, "geos": list(geos), "terms": terms, "choke": [], "own": True, "exclude": exclude,
            "gdelt": "(%s)" % " OR ".join('"%s"' % w if " " in w or "-" in w else w for w in q), "adv": list(adv), "net": list(net), "wiki": list(wiki), "local": tuple(local)}


NEW = [
    # Europe
    _a("balkans", "The Balkans", 43.5, 20.5, [(39.6, 46.5, 13.5, 23)], "serbia, serbian, kosovo, bosnia, bosnian, republika srpska, belgrade, pristina, sarajevo, montenegro, vucic, vučić, dodik",
       adv=["Serbia", "Kosovo", "Bosnia"], net=["RS", "XK", "BA"], wiki=["Kosovo", "Serbia", "Republika_Srpska"], local=("rs", "ba", "me", "mk", "al", "hr", "balkaninsight.com", "b92.net", "n1info.com", "sarajevotimes.com")),
    _a("baltics", "The Baltics", 57, 24, [(53.9, 59.9, 20, 28.3)], "estonia, estonian, latvia, latvian, lithuania, lithuanian, baltic states, baltic sea, kaliningrad, suwalki",
       adv=["Estonia", "Latvia", "Lithuania"], net=["EE", "LV", "LT"], wiki=["Baltic_states", "Kaliningrad", "Suwałki_Gap"], local=("ee", "lv", "lt")),
    _a("caucasus", "Armenia, Azerbaijan & Georgia", 41, 45, [(38.8, 43.7, 40, 50.5)], "armenia, armenian, azerbaijan, azerbaijani, karabakh, baku, yerevan, tbilisi, georgian dream, abkhazia, south ossetia, aliyev, pashinyan",
       adv=["Armenia", "Azerbaijan", "Georgia"], net=["AM", "AZ", "GE"], wiki=["Armenia–Azerbaijan_relations", "Nagorno-Karabakh"], local=("am", "az", "ge", "oc-media.org", "civil.ge")),
    _a("turkey", "Turkey", 39, 35, [(35.9, 42.1, 25.8, 44.8)], "turkey, turkish, türkiye, ankara, erdogan, erdoğan, pkk, imamoglu, imamoğlu, cyprus",
       geos=["TR"], adv=["Turkey", "Türkiye", "Cyprus"], net=["TR"], wiki=["Turkey", "Recep_Tayyip_Erdoğan"], local=("tr", "dailysabah.com", "hurriyetdailynews.com", "duvarenglish.com")),
    _a("greenland", "Greenland & the Arctic", 72, -40, [(59, 82, -72, -12), (74, 81, 10, 34)], "greenland, greenlandic, nuuk, svalbard, arctic",
       adv=["Greenland"], net=["GL"], wiki=["Greenland", "Proposed_United_States_acquisition_of_Greenland"], local=("gl", "sermitsiaq.ag", "highnorthnews.com", "arctictoday.com")),
    # Middle East and North Africa
    _a("syria", "Syria", 35, 38.5, [(32.3, 37.4, 35.7, 42.4)], "syria, syrian, damascus, aleppo, idlib, al-sharaa, sdf",
       adv=["Syria"], net=["SY"], wiki=["Syria", "Ahmed_al-Sharaa"], local=("sy", "enabbaladi.net", "syriadirect.org", "northpressagency.com")),
    _a("egypt", "Egypt & Sinai", 27.5, 31, [(22, 31.7, 25, 34.9)], "egypt, egyptian, cairo, sinai, sisi, el-sisi",
       geos=["EG"], adv=["Egypt"], net=["EG"], wiki=["Egypt", "Sinai_Peninsula"], local=("eg", "madamasr.com", "egyptindependent.com")),
    _a("libya", "Libya", 28, 17, [(20, 33.6, 9.5, 25)], "libya, libyan, tripoli, benghazi, haftar", adv=["Libya"], net=["LY"], wiki=["Libya", "Khalifa_Haftar"], local=("ly", "libyaobserver.ly", "libyaherald.com", "libyaupdate.com")),
    _a("maghreb", "Algeria & Morocco", 31, -3, [(21, 37.2, -17, 9.5)], "algeria, algerian, morocco, moroccan, western sahara, polisario, algiers, rabat, tunisia, tunisian",
       adv=["Algeria", "Morocco", "Tunisia"], net=["DZ", "MA"], wiki=["Western_Sahara", "Algeria–Morocco_relations"], local=("dz", "ma", "tn", "hespress.com", "moroccoworldnews.com")),
    # Africa
    _a("horn", "Sudan & Ethiopia", 13, 35, [(3.4, 22.2, 21.8, 36), (3.4, 18, 36, 43)], "sudan, sudanese, khartoum, darfur, el fasher, rapid support forces, rsf, ethiopia, ethiopian, eritrea, eritrean, tigray, amhara, addis ababa",
       adv=["Sudan", "South Sudan", "Ethiopia", "Eritrea"], net=["SD", "ET", "SS"], wiki=["Sudan", "Rapid_Support_Forces", "Ethiopia"], local=("sd", "et", "er", "sudantribune.com", "dabangasudan.org", "addisstandard.com", "borkena.com", "radiotamazuj.org")),
    _a("somalia", "Somalia", 6, 46.5, [(-2, 12.2, 41, 51.6)], "somalia, somali, somaliland, mogadishu, al-shabaab, puntland", adv=["Somalia"], net=["SO"], wiki=["Somalia", "Al-Shabaab_(militant_group)", "Somaliland"], local=("so", "garoweonline.com", "hiiraan.com", "shabellemedia.com")),
    _a("sahel", "The Sahel", 16, 0, [(9.4, 25, -12.3, 3), (12.5, 23.6, 3, 16)], "mali, malian, bamako, niger, niamey, burkina faso, ouagadougou, sahel, jnim, traore, traoré",
       adv=["Mali", "Niger", "Burkina Faso"], net=["ML", "NE", "BF"], wiki=["Mali", "Jama'at_Nasr_al-Islam_wal_Muslimin", "Burkina_Faso"], local=("ml", "ne", "bf", "maliweb.net", "studiotamani.org", "lefaso.net")),
    _a("nigeria", "Nigeria", 9, 8, [(4, 14, 2.7, 14.7)], "nigeria, nigerian, abuja, boko haram, iswap, tinubu", geos=["NG"], adv=["Nigeria"], net=["NG"], wiki=["Nigeria", "Boko_Haram"], local=("ng", "punchng.com", "premiumtimesng.com", "vanguardngr.com", "dailytrust.com", "saharareporters.com")),
    _a("chad", "Chad & Central Africa", 10, 19, [(2.2, 23.5, 13.5, 24)], "n'djamena, chadian, lake chad, central african republic, bangui, cameroon, cameroonian, yaounde", adv=["Chad", "Central African Republic", "Cameroon"], net=["TD", "CF", "CM"], wiki=["Chad", "Central_African_Republic"], local=("td", "cf", "cm")),
    _a("drcongo", "DR Congo & Rwanda", -2, 28, [(-13, 5.3, 12.2, 31)], "congo, congolese, kinshasa, goma, m23, drc, rwanda, rwandan, kagame, tshisekedi, burundi", adv=["Democratic Republic of the Congo", "Rwanda", "Burundi"], net=["CD", "RW", "BI"], wiki=["Democratic_Republic_of_the_Congo", "March_23_Movement"], local=("cd", "rw", "bi", "actualite.cd", "radiookapi.net", "newtimes.co.rw")),
    _a("mozambique", "Mozambique", -17, 36, [(-26.9, -10.4, 30.2, 41)], "mozambique, mozambican, maputo, cabo delgado", adv=["Mozambique"], net=["MZ"], wiki=["Mozambique", "Insurgency_in_Cabo_Delgado"], local=("mz", "clubofmozambique.com", "zitamar.com")),
    # Asia and the Pacific
    _a("afghanistan", "Afghanistan", 34, 66, [(29.3, 38.5, 60.8, 71.6)], "afghanistan, afghan, taliban, kabul, bagram, kandahar, ttp, durand line", adv=["Afghanistan"], net=["AF"], wiki=["Afghanistan", "Taliban"], local=("af", "tolonews.com", "khaama.com", "amu.tv", "pajhwok.com")),
    _a("centralasia", "Central Asia", 41, 67, [(36, 52, 51, 82)], "kazakhstan, kazakh, uzbekistan, uzbek, kyrgyzstan, kyrgyz, tajikistan, tajik, turkmenistan", adv=["Kazakhstan", "Uzbekistan", "Kyrgyz Republic", "Tajikistan", "Turkmenistan"], net=["KZ", "KG", "TJ"], wiki=["Kazakhstan", "Kyrgyzstan–Tajikistan_relations"], local=("kz", "uz", "kg", "tj", "tm", "eurasianet.org", "timesca.com")),
    _a("bangladesh", "Bangladesh", 23.7, 90.3, [(20.5, 26.7, 88, 92.7)], "bangladesh, bangladeshi, dhaka, hasina, rohingya", geos=["BD"], adv=["Bangladesh"], net=["BD"], wiki=["Bangladesh", "Sheikh_Hasina"], local=("bd", "thedailystar.net", "bdnews24.com", "dhakatribune.com", "prothomalo.com")),
    _a("myanmar", "Myanmar", 21, 96, [(9.6, 28.6, 92.2, 101.2)], "myanmar, burma, burmese, naypyidaw, arakan army, aung san suu kyi", adv=["Burma"], net=["MM"], wiki=["Myanmar", "Myanmar_civil_war_(2021–present)"], local=("mm", "irrawaddy.com", "mizzima.com", "frontiermyanmar.net")),
    _a("thaicam", "Thailand & Cambodia", 13.5, 102.5, [(5.6, 20.5, 97.3, 107.7)], "thailand, thai, bangkok, cambodia, cambodian, phnom penh, hun sen, hun manet, preah vihear", geos=["TH"], adv=["Thailand", "Cambodia"], net=["TH", "KH"], wiki=["Cambodia–Thailand_relations", "Preah_Vihear_Temple"], local=("th", "kh", "bangkokpost.com", "nationthailand.com", "khmertimeskh.com", "phnompenhpost.com")),
    _a("philippines", "The Philippines", 12, 122, [(4.6, 21.2, 116.5, 127)], "philippines, philippine, filipino, manila, scarborough shoal, second thomas shoal, marcos, duterte", geos=["PH"], adv=["Philippines"], net=["PH"], wiki=["Philippines", "Scarborough_Shoal"], local=("ph", "inquirer.net", "rappler.com", "philstar.com", "gmanetwork.com")),
    _a("japan", "Japan", 36, 138, [(24, 45.7, 128.5, 146)], "japan, japanese, tokyo, senkaku, okinawa, takaichi", geos=["JP"], adv=["Japan"], net=["JP"], wiki=["Japan_Self-Defense_Forces", "Senkaku_Islands"], local=("jp", "japantimes.co.jp")),
    _a("pacific", "Indonesia & Papua", -4, 125, [(-11, 6, 95, 151)], "indonesia, indonesian, jakarta, west papua, papua new guinea, prabowo", geos=["ID"], adv=["Indonesia", "Papua New Guinea"], net=["ID", "PG"], wiki=["Indonesia", "Papua_conflict"], local=("id", "pg", "thejakartapost.com", "jakartaglobe.id", "antaranews.com")),
    # Americas
    _a("mexico", "Mexico", 23, -102, [(14.5, 32.6, -117.2, -86.7)], "mexico, mexican, cartel, cartels, sinaloa, cjng, sheinbaum", geos=["MX"], adv=["Mexico"], net=["MX"], wiki=["Mexican_drug_war", "Jalisco_New_Generation_Cartel", "Sinaloa_Cartel"], local=("mx", "eluniversal.com.mx", "mexiconewsdaily.com", "borderreport.com"), exclude="new mexico"),
    _a("colombia", "Colombia & Ecuador", 2.5, -76, [(-5, 12.6, -81.1, -67)], "colombia, colombian, bogota, bogotá, ecuador, ecuadorian, noboa, farc, eln", geos=["CO"], adv=["Colombia", "Ecuador"], net=["CO", "EC"], wiki=["Colombian_conflict", "Ecuador"], local=("co", "ec", "eltiempo.com", "elespectador.com", "eluniverso.com", "primicias.ec"), exclude="british columbia"),
    _a("haiti", "Haiti", 19, -72.5, [(17.6, 20.3, -74.6, -68.3)], "haiti, haitian, port-au-prince", adv=["Haiti"], net=["HT"], wiki=["Haiti", "Gang_war_in_Haiti"], local=("ht", "haitiantimes.com", "lenouvelliste.com", "miamiherald.com")),
    _a("andes", "Peru & Bolivia", -14, -70, [(-22.9, 0, -81.4, -57.5)], "peru, peruvian, bolivia, bolivian, la paz", geos=["PE"], adv=["Peru", "Bolivia"], net=["PE", "BO"], wiki=["Peru", "Bolivia"], local=("pe", "bo", "andina.pe", "larepublica.pe")),
]

# ---- which markets count as "about" an area: war, politics or borders there. Not sport, weather, prices, culture or central banks.
GEO = re.compile(r"(?i)\b(strikes?|struck|military|clash\w*|conflict|war|invad\w*|invasion|troops|forces|offensive|attacks?|bomb\w*|missiles?|drones?|nuclear|blockades?|airspace|hostage\w*|"
                 r"cease-?fire|truce|peace|treaty|normali[sz]\w*|recogni[sz]\w*|sovereign\w*|independen\w*|secede|secession|annex\w*|territor\w*|border|borders|capture[sd]?|captured?|control|acquire\w*|"
                 r"coup|regime|martial law|state of emergency|sanctions?|terror\w*|cartels?|rebels?|insurgen\w*|genocide|extradit\w*|"
                 r"elections?|president\w*|prime minister|parliament\w*|referendum|chancellor|government|coalition|cabinet|supreme leader|leader|dictator|impeach\w*|resign\w*|oust\w*|out (?:by|as|before|in)|arrest\w*|jail\w*|prison\w*|"
                 r"visit|meet|summit|diplomat\w*|embassy|nato|join|leave|withdraw\w*|protests?|unrest|assassinat\w*|killed)\b")
BAD = re.compile(r"(?i)\b(vs\.?|v\.|cup|league|championship\w*|qualif\w*|football|soccer|cricket|tennis|golf|boxing|ufc|mma|olympic\w*|medals?|grand prix|formula|f1|nba|wbc|baseball|rugby|esports|sumo|matches?|"
                 r"goals?|score|playoffs?|tournament|open winner|super ?lig|liga|serie|eurovision|oscars?|grammy\w*|miss universe|miss world|movie|film|song|album|spotify|netflix|box office|anime|"
                 r"temperature|weather|rain\w*|snow\w*|hurricane|typhoon|cyclone|earthquake|magnitude|volcan\w*|"
                 r"interest rates?|rate (?:cut|hike|decision)|bank of|central bank|banxico|boj|bps|inflation|cpi|gdp|unemployment|exchange rate|usd\w*|yen|lira|peso|nikkei|stocks?|shares?|ipo|bitcoin|crypto|tariffs?|oil price|population|"
                 r"mentions?|say|says|tweets?|posts?)\b")
SKIP = re.compile(r"(?i)^(sports?|weather|climate.*|culture|entertainment|economics|economy|financials|crypto|mentions|esports|soccer|companies)$")
WHICH = re.compile(r"(?i)\b(which|what|next) (?:countr\w*|nations?)|\bcountries\b")
FIGHT = re.compile(r"(?i)\b(strikes?|military|invad\w*|invasion|attacks?|bomb\w*|troops|war|coup|regime|clash)\b")
_rx = {}


def names(text, terms):
    """Whole-word match against a comma-separated list."""
    if terms not in _rx:
        w = [re.escape(x.strip()) for x in terms.split(",") if x.strip()]
        _rx[terms] = re.compile(r"(?i)(?<![a-z])(?:%s)(?![a-z])" % "|".join(w)) if w else None
    return bool(_rx[terms] and _rx[terms].search(text or ""))


def about(title, h):
    """A market title that is about this area's war, politics or borders."""
    return bool(GEO.search(title or "")) and not BAD.search(title or "") and names(title, h["terms"]) and not names(title, h.get("exclude") or "")


def configured(cfg):
    """All areas with warroom_config.json's extra words applied."""
    out = [dict(h) for h in CORE + NEW + (cfg.get("new_hotspots") or [])]
    for h in out:
        x = (cfg.get("hotspots") or {}).get(h["id"]) or {}
        if x.get("add_terms"):
            h["terms"] += ", " + x["add_terms"]
        h["exclude"] = x.get("exclude") or h.get("exclude") or ""
    return out


def markets(sites, now, cfg):
    """{area id: up to 4 open Polymarket / Kalshi markets about it, busiest first}. $1,000+ traded, not past its end."""
    out = {}
    for h in configured(cfg):
        rows = []
        for site in ("polymarket", "kalshi"):
            for e in sites.get(site) or []:
                t = e.get("title") or ""
                if (e.get("volume") or 0) < 1000 or any(SKIP.search(str(c)) for c in e.get("categories") or []) or private_topics.is_private(t):
                    continue
                oc = {k: v for k, v in (e.get("outcomes") or {}).items() if v is not None and ((e.get("ends") or {}).get(k) or e.get("end") or 0) > now}
                lab = None
                if about(t, h):
                    if oc:
                        lab = max(oc, key=lambda k: oc[k]) if len(oc) > 1 else next(iter(oc))
                elif WHICH.search(t) and FIGHT.search(t) and not BAD.search(t):      # "Which countries will the US strike?": the area is one of the answers
                    lab = next((k for k in oc if names(k, h["terms"])), None)
                if lab is None:
                    continue
                one = lab == "Yes" or lab.rstrip("?").lower() in t.lower()
                rows.append({"site": site, "title": t if one else lab if len(lab) > 25 and lab.endswith("?") else t + " · " + lab, "price": oc[lab], "move": 0, "url": e.get("url"), "vol": round(e.get("volume") or 0)})
        rows.sort(key=lambda r: (r["price"] >= 99, -r["vol"]))      # all but decided (99c+) goes last
        if rows:
            out[h["id"]] = rows[:4]
    return out
