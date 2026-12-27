import io,zipfile,json,time,urllib.request,collections,sys
from datetime import datetime,timedelta,timezone
import war_areas as W, gdelt_files as G, war_pts as P
def get(u):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'AID/1.0'}),timeout=60).read()
        except Exception as e: time.sleep(2)
def rows(b):
    z=zipfile.ZipFile(io.BytesIO(b)); 
    for l in io.TextIOWrapper(z.open(z.namelist()[0]),encoding='utf-8',errors='replace'): yield l.rstrip('\n').split('\t')
H=W.CORE+W.NEW
y=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)-timedelta(days=1)
def collect(rs,v2):
    out={h['id']:[] for h in H}
    for r in rs:
        if len(r)<(61 if v2 else 58) or r[28] not in G.CONFLICT: continue
        gt,pl,la,lo,u=(r[51],r[52],r[56],r[57],r[60]) if v2 else (r[49],r[50],r[53],r[54],r[57])
        try: la,lo=float(la),float(lo)
        except: continue
        core=False
        for h in H:
            if core and not h.get('own'): continue
            if G._inside(la,lo,h['boxes']):
                core=core or not h.get('own')
                if G.is_state(G._domain(u)): continue
                out[h['id']].append(dict(id=r[0],root=r[25],code=r[26],rc=r[28],a1=r[6],t1=r[12],a2=r[16],t2=r[22],c1=r[7],c2=r[17],ment=r[31],src=r[32],art=r[33],gt=gt,pl=pl,u=u,day=r[1]))
    return out
def m(L):
    u={x['u'] for x in L}; ok=[x for x in L if not G.noise_url(x['u'])]
    ab=[x for x in ok if (lambda hl: hl and P.ABOUT.search(hl))(P.headline(x['u']))]
    nohl=sum(1 for q in {x['u'] for x in ok} if not P.headline(q))
    return dict(ev=len(L),urls=len(u),root=sum(x['root']=='1' for x in L),city=sum(x['gt'] in('3','4') for x in L),about_urls=len({x['u'] for x in ab}),nohl=nohl,places=len({(x['pl'],x['rc']) for x in L}),pl2=len({(x['pl'],x['rc']) for x in ab}))
v2=[]; n=0
for i in range(96):
    b=get(G.BASE+'gdeltv2/'+(y+timedelta(minutes=15*i)).strftime('%Y%m%d%H%M%S')+'.export.CSV.zip')
    if b: v2+=[r for r in rows(b) if len(r)>28 and r[28] in G.CONFLICT]; n+=1
A=collect(v2,1); D=collect(rows(get(G.BASE+'events/'+y.strftime('%Y%m%d')+'.export.CSV.zip') or b''),0) 
print('day',y,'files',n)
for h in H: print('CMP',h['id'],'v2',m(A[h['id']]),'| daily',m(D[h['id']]))
import random; random.seed(1)
for k in ('ukraine','levant','gulf','cuba','southasia','taiwan','caribbean','nigeria','horn','mexico','balkans'):
    L=A[k]; c=collections.Counter(x['u'] for x in L); print('\n##',k,'codes',collections.Counter(x['code'] for x in L).most_common(12),'top urls',c.most_common(4)); print('   places',collections.Counter(x['pl'] for x in L).most_common(10))
    us=list(c); random.shuffle(us)
    for u in us[:28]:
        x=next(z for z in L if z['u']==u); print('  ',c[u],x['code'],x['a1'][:14],'/',x['a2'][:14],'|',x['pl'][:28],'|',(P.headline(u) or '-')[:90],'|',G._domain(u))
