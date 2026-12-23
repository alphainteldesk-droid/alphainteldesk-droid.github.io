import sys,os,pickle,copy
import match_markets as m
real=m.get; C=pickle.load(open('/tmp/c.pkl','rb')) if os.path.exists('/tmp/c.pkl') else {}
rec=not C
def get(u):
    if rec:
        try: r=real(u)
        except Exception as e: C[u]=('e',str(e)); raise
        C[u]=('v',pickle.dumps(r)); return r
    if u not in C or C[u][0]=='e': raise RuntimeError('not cached')
    return pickle.loads(C[u][1])
m.get=get; m.main()
if rec: pickle.dump(C,open('/tmp/c.pkl','wb'))
