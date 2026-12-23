import copy,json,re,io,contextlib
import match_markets as m, rules_check
memo={}
def wrap(name):
    f=getattr(m,name)
    def g(*a,**k):
        if name=="alpha_first":
            if name not in memo:
                r=f(*a,**k); memo[name]=(copy.deepcopy(r),copy.deepcopy(a)); return r
            r,args=memo[name]
            for x,y in zip(a,args):
                if isinstance(x,list): x[:]=copy.deepcopy(y)
                elif isinstance(x,dict): x.clear(); x.update(copy.deepcopy(y))
            return copy.deepcopy(r)
        key=(name,repr(a)[:200])
        if key not in memo: memo[key]=copy.deepcopy(f(*a,**k))
        return copy.deepcopy(memo[key])
    setattr(m,name,g)
for x in("load_alpha","load_poly","load_kalshi","kalshi_fees","alpha_first"): wrap(x)
seen=memo; real=m.RULE_WITHIN; never=re.compile(r"(?!)"); clean=rules_check.clean
def go(rule,cl):
    m.RULE_WITHIN=real if rule else never; rules_check.clean=clean if cl else (lambda rows,ver=None:(rows,[])); m.REVIEW[:]=[]
    b=io.StringIO()
    with contextlib.redirect_stdout(b): m.main()
    return {r["title"]:r for r in json.load(open("matches.json"))["matches"]}
sig=lambda r:None if not r else (r["label"],{k:(v.get("label"),v.get("score"),v["url"][-30:]) for k,v in r["sites"].items() if k!="alpha"},r.get("prices"))
warm=go(False,True)
for nm,cl in(("VERDICTS ON",True),("VERDICTS OFF",False)):
    o,o2,n=go(False,cl),go(False,cl),go(True,cl)
    print("ONCE",nm,"control (old vs old) differences:",sum(sig(o.get(t))!=sig(o2.get(t)) for t in set(o)|set(o2)),"| counts",len(o),len(n))
    for t in sorted(set(o)|set(n)):
        if sig(o.get(t))!=sig(n.get(t)): print("ONCE  CHANGED",t,"| OLD",sig(o.get(t)),"| NEW",sig(n.get(t)))
    print("ONCE  FLAGGED",[t for t,r in n.items() if any("months" in f for v in r["sites"].values() for f in v.get("flags") or [])])
