import json,urllib.request,time
def get(u):
    for i in range(4):
        try:return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"AlphaIntelDesk/1.0"}),timeout=40).read())
        except Exception as x: e=x; time.sleep(4+8*i)
    print("ZZ fail",u[:90],e)
for s in("us-strike-on-cuba-by","will-the-us-invade-cuba-in-2026"):
    ev=get("https://gamma-api.polymarket.com/events?slug="+s)[0]
    for m in ev["markets"]:
        if m.get("closed"):continue
        t=json.loads(m["clobTokenIds"])[0]
        h=get("https://clob.polymarket.com/prices-history?market=%s&interval=1m&fidelity=360"%t)["history"]
        print("ZZH",s,m.get("groupItemTitle"),m["outcomePrices"],ev["volume"],json.dumps([[p["t"],round(p["p"]*100,1)] for p in h]))
cur="";hit=0;n=0
for _ in range(70):
    d=get("https://api.elections.kalshi.com/trade-api/v2/events?status=open&limit=200&cursor="+cur)
    if not d:break
    n+=len(d["events"])
    for e in d["events"]:
        if any(w in e["title"].lower() for w in("cuba","guant","canel")):print("ZZK",e["event_ticker"],e["title"])
    cur=d.get("cursor") or ""
    time.sleep(.6)
    if not cur:break
print("ZZ kalshi events read",n)
