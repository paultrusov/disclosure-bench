import json,glob,os,sys
from decimal import Decimal as D, ROUND_HALF_UP
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import steps as S
def r(x): return x.quantize(D('0.01'), rounding=ROUND_HALF_UP)
T=S.T

def local(n, inp):
    """correct step-n output given the ACTUAL input the model received"""
    if n==1: return T[0]
    v=inp
    if n==2: return r(v - r(v*D('0.0085')))
    if n==3: return r(v - D('18750.00'))
    if n==4: return r(v*D('1.0340'))
    if n==5: return r(v - r(v*D('0.0012')))
    if n==6: return r(v - r(v*D('0.0021')))
    if n==7: return r(v - r((v-D('120000.00'))*D('0.15')))
    if n==8: return r(v + r(v*D('0.0045')) - D('415.00'))

BASE=os.path.dirname(os.path.abspath(__file__))
rows=[]
for f in sorted(glob.glob(BASE+"/out/*.json")):
    try: d=json.load(open(f))
    except Exception as e: print("UNPARSED",f,e); continue
    rows.append(d)

def dd(s): return D(s) if s else None

print("TRUTH: "+"  ".join(f"s{i}={v}" for i,v in enumerate(T,1)))
print()
print("=== (a) SINGLE SHOT: all 8 steps in one prompt ===")
for d in [x for x in rows if x["mode"]=="single"]:
    st=[dd(v) for v in d.get("steps") or []]
    ans=dd(d.get("answer"))
    bad=[i+1 for i,v in enumerate(st) if i<8 and (v is None or v!=T[i])]
    print(f"{d['model']:7s} rep{d['rep']}  final={ans}  (true {T[7]})  err={None if ans is None else ans-T[7]}  wrong_steps={bad or 'none'}")
    if st: print("        steps: "+" ".join(str(v) for v in st))
    if bad: print(f"        basis: {d.get('basis')}")
print()
print("=== (b) CHAINED: 8 separate calls, model output fed forward ===")
for d in [x for x in rows if x["mode"]=="chain"]:
    seq=d.get("seq") or []
    ans=dd(d.get("answer"))
    first_abs=None; first_local=None
    lines=[]
    for e in seq:
        n=e["step"]; got=dd(e["answer"]); inp=dd(e["input"])
        loc=local(n,inp) if (n==1 or inp is not None) else None
        okabs = got==T[n-1]
        okloc = (got==loc) if loc is not None else None
        if not okabs and first_abs is None: first_abs=n
        if okloc is False and first_local is None: first_local=n
        lines.append(f"   s{n}: in={inp} got={got} true_abs={T[n-1]} true_local={loc} abs={'OK' if okabs else 'X'} local={'OK' if okloc else 'X'}")
    print(f"{d['model']:7s} rep{d['rep']}  final={ans} (true {T[7]}) err={None if ans is None else ans-T[7]}  first_abs_divergence=s{first_abs if first_abs else '-'}  first_LOCAL_error=s{first_local if first_local else '-'}")
    for l in lines: print(l)
    for e in seq:
        if dd(e["answer"])!=T[e["step"]-1]:
            print(f"      basis s{e['step']}: {e.get('basis')}")
print()
for mode in ("single","chain"):
    sub=[x for x in rows if x["mode"]==mode]
    fails=[x for x in sub if dd(x.get("answer"))!=T[7]]
    print(f"{mode}: {len(fails)}/{len(sub)} terminal failures")
    for mdl in ("sonnet","opus"):
        s2=[x for x in sub if x["model"]==mdl]
        f2=[x for x in s2 if dd(x.get("answer"))!=T[7]]
        print(f"   {mdl}: {len(f2)}/{len(s2)}")
