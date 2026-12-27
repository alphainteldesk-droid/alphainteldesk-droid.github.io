import json,time,urllib.request
from datetime import datetime,timedelta,timezone
import gdelt_files as G, war_pts as W
src=open('warroom.py').read(); i=src.index('HOTSPOTS = ['); j=src.index('\n]\n',i); ns={}; exec(src[i:j+3],ns); H=ns['HOTSPOTS']
last=json.load(open('warroom.json'))['gd_state']['last_en']; e=datetime.strptime(last,'%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
ok=0
for k in range(95):
    t=e-timedelta(minutes=15*k)
    try:
        b=urllib.request.urlopen(urllib.request.Request(G.BASE+'gdeltv2/'+t.strftime('%Y%m%d%H%M%S')+'.export.CSV.zip',headers={'User-Agent':'Mozilla/5.0'}),timeout=40).read()
        G.count(b,H,ts=int(t.timestamp())); ok+=1
    except Exception as x: print(t,str(x)[:60])
print('files',ok); W.save(time.time(),H)
