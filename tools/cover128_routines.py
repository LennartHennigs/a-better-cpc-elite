#!/usr/bin/env python3
"""Never-run code bytes per routine (entry = a label that is the target of a call), with the routines that call it, from COVDIR/covered.json (tools/cover128.py, cover128_scen.py) and the listings cx.lst, c2.lst.
usage: P=COVDIR python3 -I cover128_routines.py   Routines are entered by jumps and fall-through too, so a count belongs to the stretch up to the next call target, not to one clean function. docs/_cold_code_survey.md.
"""
import os,re,sys,json
from collections import defaultdict
P=os.environ.get("P") or os.environ.get("COVDIR", "work/cover128")
cov={int(k):v for k,v in json.load(open(P+"/covered.json")).items()}
executed=set()
for pc,ln in cov.items():
    for i in range(ln): executed.add(pc+i)
DATA={"db","dw","ds","defb","defw","defs","dd","dz","block","dc"}
def load(path,lo,hi):
    labels={}; ins=[]  # (addr, nbytes, kind, text)
    prev_kind="code"
    for line in open(path,errors="replace"):
        m=re.match(r"^\s*\d+[+]*\s+([0-9A-F]{4})\s?(.*)$",line.rstrip("\n"))
        if not m: continue
        a=int(m.group(1),16); toks=m.group(2).split(); by=0; i=0
        while i<len(toks) and re.fullmatch(r"[0-9A-F]{2}",toks[i]): by+=1; i+=1
        if i<len(toks) and toks[i]=="~": i+=1
        text=" ".join(toks[i:])
        if by==0:
            lm=re.match(r"^([A-Za-z_@.][\w.@]*):",text)
            if lm and lo<=a<hi: labels[lm.group(1)]=a
            continue
        w=re.split(r"[\s;]",text.strip(),maxsplit=1)[0].lower() if text.strip() and not text.startswith(";") else ""
        k=prev_kind if (w=="" and not text.strip()) else ("data" if w in DATA else "code")
        prev_kind=k
        if lo<=a<hi: ins.append((a,by,k,text))
    return labels,ins
regions=[("bank0","cx.lst",0x1A40,0x3F60),("bank2","cx.lst",0x8000,0xA600),("bank7","c2.lst",0xC000,0x10000)]
allrows=[]
for name,lst,lo,hi in regions:
    labels,ins=load(P+"/"+lst,lo,hi)
    addr2label={a:n for n,a in labels.items()}
    # call targets
    targets=set()
    calls=[]  # (from_addr, target label)
    for a,by,k,text in ins:
        if k!="code": continue
        m=re.match(r"^(call|jp)\s+(?:[a-z]+\s*,\s*)?([A-Za-z_]\w*)",text.strip(),re.I)
        if m and m.group(1).lower()=="call" and m.group(2) in labels: targets.add(m.group(2)); calls.append((a,m.group(2)))
    entries=sorted((labels[t],t) for t in targets)
    ea=[a for a,_ in entries]
    import bisect
    def enclosing(a):
        i=bisect.bisect_right(ea,a)-1
        return entries[i][1] if i>=0 else "(before first)"
    stat=defaultdict(lambda:[0,0])
    for a,by,k,text in ins:
        if k!="code": continue
        r=enclosing(a)
        stat[r][0]+=by
        if a in executed: stat[r][1]+=by
    callers=defaultdict(set)
    for a,t in calls: callers[t].add(enclosing(a))
    for r,(tot,ex) in stat.items():
        allrows.append((tot-ex,tot,ex,r,name,sorted(callers.get(r,[]))[:3]))
allrows.sort(reverse=True)
json.dump(allrows,open(P+"/routine_rows.json","w"))
print("routines:",len(allrows),"cold total",sum(r[0] for r in allrows))
for c,t,e,r,reg,cl in allrows[:70]:
    print(f"{c:4d}/{t:4d} {reg:5s} {r:34s} <- {', '.join(cl)}")
