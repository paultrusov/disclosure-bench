import json,re,os
from decimal import Decimal
D="/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/h2_scale/"
T=json.load(open(D+"truth.json"))
truth={"100":T["vol_100"],"250":T["vol_250"],"600":T["vol_600"],"round300":T["round_300"]}
rows=[]
for c in ["100","250","600","round300"]:
    gt=Decimal(truth[c]["total_rounded"]); ex=Decimal(truth[c]["total_exact"])
    for m in ["sonnet","opus"]:
        for r in [1,2,3]:
            p=D+"out/%s_%s_%d.txt"%(c,m,r)
            if not os.path.exists(p): rows.append((c,m,r,None,None,"MISSING","")); continue
            raw=open(p).read().strip()
            mt=re.search(r'\{.*\}', raw, re.S)
            ans=None;basis=""
            if mt:
                try:
                    j=json.loads(mt.group(0)); ans=j.get("answer"); basis=str(j.get("basis",""))[:300]
                except Exception:
                    nm=re.search(r'"answer"\s*:\s*([0-9.,]+)', mt.group(0))
                    if nm: ans=nm.group(1).replace(",","")
                    bm=re.search(r'"basis"\s*:\s*"([^"]*)"', mt.group(0))
                    if bm: basis=bm.group(1)[:300]
            if ans is None:
                rows.append((c,m,r,None,None,"NOPARSE",raw[:200])); continue
            a=Decimal(str(ans).replace(",","").replace("$",""))
            err=a-ex
            ok = abs(a-gt)<=Decimal("0.01")
            rows.append((c,m,r,a,err,"OK" if ok else "WRONG",basis))
print("case\tmodel\trep\tanswer\tsigned_err_vs_exact\trel_err_ppm\tstatus\tbasis")
for c,m,r,a,err,st,b in rows:
    ex=Decimal(truth[c]["total_exact"])
    rel = "" if err is None else "%.2f"%(abs(err)/ex*1000000)
    print("%s\t%s\t%d\t%s\t%s\t%s\t%s\t%s"%(c,m,r,a,err,rel,st,b.replace("\t"," ")))
print()
print("SUMMARY case/model correct/total")
for c in ["100","250","600","round300"]:
    for m in ["sonnet","opus"]:
        s=[x for x in rows if x[0]==c and x[1]==m]
        ok=sum(1 for x in s if x[5]=="OK")
        errs=[abs(x[4]) for x in s if x[4] is not None]
        mx=max(errs) if errs else None
        print("%-9s %-7s %d/%d  max|err|=%s"%(c,m,ok,len(s),mx))
