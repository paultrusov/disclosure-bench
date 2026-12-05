import json,re,os
from decimal import Decimal
D=os.path.dirname(os.path.abspath(__file__))+"/"
T=json.load(open(D+"truth.json"))
truth={"100":T["vol_100"],"250":T["vol_250"],"600":T["vol_600"],"round300":T["round_300"]}
res={}
for c in ["100","250","600","round300"]:
    gt=Decimal(truth[c]["total_rounded"]); ex=Decimal(truth[c]["total_exact"])
    for m in ["sonnet","opus"]:
        for r in [1,2,3]:
            raw=open(D+"out/%s_%s_%d.txt"%(c,m,r)).read()
            ans=None
            for mt in re.finditer(r'"answer"\s*:\s*\$?([0-9][0-9,._]*)', raw):
                ans=mt.group(1).replace(",","").rstrip("."); break
            if ans is None:
                mt=re.search(r'"answer_unchanged"\s*:\s*\$?([0-9][0-9,.]*)', raw)
                ans=mt.group(1).replace(",","") if mt else None
            if ans is None: res[(c,m,r)]=("NOPARSE",None,None); continue
            a=Decimal(ans)
            res[(c,m,r)]=("EXACT" if a==gt else "OFF", a, a-gt)
print("%-9s %-7s %-9s %-14s %-12s %s"%("case","model","exact/3","answers","max_cent_dev","rel_err"))
for c in ["100","250","600","round300"]:
    gt=Decimal(truth[c]["total_rounded"])
    for m in ["sonnet","opus"]:
        s=[res[(c,m,r)] for r in [1,2,3]]
        ok=sum(1 for x in s if x[0]=="EXACT")
        devs=[abs(x[2]) for x in s if x[2] is not None]
        mx=max(devs) if devs else "n/a"
        rel = "%.3g"%(float(mx)/float(gt)*1e6)+" ppm" if devs else ""
        print("%-9s %-7s %d/3       %-14s %-12s %s"%(c,m,ok,",".join(str(x[1]) for x in s),mx,rel))
print()
print("truth:", {c:truth[c]["total_rounded"] for c in truth})
print("round300 naive(round-each-then-sum) =", T["round_300"]["naive_round_each_then_sum"], "delta =", T["round_300"]["delta_conventions"])
naive=Decimal(T["round_300"]["naive_round_each_then_sum"])
hit=[k for k,v in res.items() if k[0]=="round300" and v[1]==naive]
print("runs matching the WRONG rounding convention:", hit)
