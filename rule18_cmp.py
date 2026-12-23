import json
o,n=[{r["title"]:r for r in json.load(open(f))["matches"]} for f in("old.json","new.json")]
print("CMP counts",len(o),len(n),"SAME",sum(r["label"]=="SAME" for r in o.values()),sum(r["label"]=="SAME" for r in n.values()))
for t in sorted(set(o)|set(n)):
    a,b=o.get(t),n.get(t)
    d=lambda r:None if not r else (r["label"],{k:(v.get("label"),v.get("score")) for k,v in r["sites"].items() if k!="alpha"},r.get("prices"))
    fl=[] if not b else [x for v in b["sites"].values() for x in (v.get("flags") or []) if "months" in x]
    if fl or (d(a) or [0,0])[:2]!=(d(b) or [0,0])[:2]: print("CMP",t,"| OLD",d(a),"| NEW",d(b),"|",sorted(set(fl)))
