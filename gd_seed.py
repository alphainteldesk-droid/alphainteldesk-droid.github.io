import json,time,collections,random,urllib.request
from datetime import datetime,timedelta,timezone
import war_areas as W, gdelt_files as G, news_filter as N, war_pts as P
def get(u,raw=True,timeout=60,tries=3,wait=2):
    for i in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'AID/1.0'}),timeout=timeout).read()
        except Exception: time.sleep(wait)
H=[dict(h) for h in W.CORE+W.NEW]; now=time.time()
st={"v":5,"slots":{},"days":{},"seen":{},"local":{},"daydone":[],"boxes":{h["id"]:repr(h["boxes"]) for h in H}}
for d in range(1,G.BACKFILL_DAYS+1):
    k=(datetime.fromtimestamp(now,timezone.utc)-timedelta(days=d)).strftime('%Y%m%d'); b=get(G.BASE+'events/'+k+'.export.CSV.zip',timeout=120)
    if b:
        for hid,ks in G.count(b,H).items(): st["days"].setdefault(hid,{})[k]=len(ks)
        st["daydone"].append(k)
latest=G._latest(lambda u,**k:get(u),'lastupdate.txt'); t=datetime.strptime(latest,'%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
allrows=[]
for i in range(103,-1,-1):
    s=(t-timedelta(minutes=15*i)); k=s.strftime('%Y%m%d%H%M%S'); b=get(G.BASE+'gdeltv2/'+k+'.export.CSV.zip',tries=2)
    if not b: continue
    ts=int(s.timestamp())
    for hid,ks in G.count(b,H,ts=ts).items():
        sn=st["seen"].setdefault(hid,{}); fr=[q for q in ks if q not in sn]; sn.update({q:ts for q in fr}); st["slots"].setdefault(hid,[]).append([ts,len(fr)])
    if i<96: allrows+=[r for r in G._rows(b) if len(r)>=61 and r[28] in G.CONFLICT]
st["last_en"]=latest; json.dump(st,open('gd_seed.json','w'),separators=(',',':'))
print('days',len(st["daydone"]),'latest',latest)
for h in H:
    i=h['id']; ds=st['days'][i]; day=sum(n for a,n in st['slots'][i] if now-a<=86400)
    print('NEW',i,'last24h',day,'normal',G._normal(list(ds.values())),'days',[ds[k] for k in sorted(ds)])
random.seed(2); keep=collections.defaultdict(dict); drop=collections.defaultdict(dict)
for r in allrows:
    f=G._fields(r)
    try: la,lo=float(f[3]),float(f[4])
    except: continue
    for h in H:
        if G._inside(la,lo,h['boxes']) and not G.is_state(G._domain(f[5])):
            k=None if G.noise_url(f[5]) else N.story(f[5],h['id'],r[53],(r[12],r[22])); (keep if k else drop)[h['id']][k or f[5]]=(P.headline(f[5]) or 'NOHEAD '+f[5][-60:])
for h in H:
    i=h['id']
    for nm,D in (('KEEP',keep),('DROP',drop)):
        v=sorted(set(D[i].values())); random.shuffle(v); print('##',nm,i,len(v)); [print('   ',x[:118]) for x in v[:22 if nm=='KEEP' else 9]]
import os
for f in ('war_pts_state.json','gd_pts_seed.json'):
    if os.path.exists(f): os.remove(f)
P.save(now,H); os.rename('war_pts_state.json','gd_pts_seed.json')
a=json.load(open('war_pts.json'))['areas']
for i in ('ukraine','levant','gulf','cuba','horn','southasia'): print('PTS',i,[(e[0],e[3],len(e[4])) for e in a[i]['ev']][:9])
