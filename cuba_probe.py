import json,time,urllib.request,datetime as D
UA={"User-Agent":"AlphaIntelDesk/1.0","Accept":"application/json"}
def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read())
print("ZZ NOW",D.datetime.utcnow())
for q in ("cuba","cuban","guantanamo","havana"):
    try:
        d=get("https://gamma-api.polymarket.com/public-search?q=%s&limit_per_type=50&events_status=active"%q)
        for e in d.get("events",[]):
            if e.get("closed"):continue
            print("ZZ E",e.get("slug"),"|",e.get("title"),"|",round(float(e.get("volume") or 0)))
            for m in e.get("markets",[]):
                if m.get("closed"):continue
                print("ZZ   M",m.get("groupItemTitle") or m.get("question"),m.get("outcomePrices"),"bid",m.get("bestBid"),"ask",m.get("bestAsk"),"d1",m.get("oneDayPriceChange"),"w1",m.get("oneWeekPriceChange"),"end",m.get("endDate"),"vol",round(float(m.get("volume") or 0)))
            if "strike" in (e.get("slug") or "") or "invade" in (e.get("slug") or "") or "military" in (e.get("slug") or ""):
                print("ZZ   RULES",(e.get("description") or (e.get("markets") or [{}])[0].get("description") or "")[:1800].replace("\n"," "))
    except Exception as x: print("ZZ err",q,x)
try:
    cur="";n=0
    for _ in range(60):
        d=get("https://api.elections.kalshi.com/trade-api/v2/events?status=open&with_nested_markets=true&limit=200&cursor="+cur)
        for e in d["events"]:
            if any(w in e["title"].lower() for w in("cuba","guantanamo","díaz-canel")):
                print("ZZ K",e["event_ticker"],e["title"],[(m.get("yes_sub_title"),m.get("yes_bid_dollars"),m.get("yes_ask_dollars"),m.get("close_time"),m.get("volume_fp")) for m in e.get("markets",[])])
        cur=d.get("cursor") or ""
        if not cur:break
except Exception as x: print("ZZ kerr",x)
import match_markets as M, war_odds as W
s={"polymarket":M.load_poly(),"kalshi":M.load_kalshi()}
r=W.build(s,time.time(),"/tmp/w.json")
for x in r: print("ZZ W",x["site"],x["price"],x["title"],"|",x["label"],x["vol"])
