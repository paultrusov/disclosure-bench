#!/usr/bin/env python3
import json, os, re, glob
from collections import defaultdict
D=os.path.dirname(os.path.abspath(__file__))
truth=json.load(open(os.path.join(D,'truth.json')))
CASES=['c1_d2','c2_d3','c3_d4','c4_shared','c5_exclude','c6_deep']
TOL=0.02

def parse(path):
    raw=open(path).read().strip()
    if not raw: return None,'(empty output)'
    m=re.search(r'\{.*\}', raw, re.S)
    if not m: return None, raw[:200]
    try:
        j=json.loads(m.group(0))
    except Exception:
        nm=re.search(r'"answer"\s*:\s*(-?[\d,\.]+)', m.group(0))
        if nm:
            return float(nm.group(1).replace(',','')), raw[:200]
        return None, raw[:200]
    a=j.get('answer')
    if isinstance(a,str):
        try: a=float(a.replace(',','').replace('$',''))
        except Exception: a=None
    return (float(a) if isinstance(a,(int,float)) else None), str(j.get('basis',''))[:300]

rows=[]
summary=defaultdict(lambda: defaultdict(lambda: {'ok':0,'n':0,'wrong':[]}))
for c in CASES:
    v=truth[c]['variants']
    for m in ['sonnet','opus']:
        for r in [1,2,3]:
            p=os.path.join(D,'out',f'{c}_{m}_{r}.txt')
            if not os.path.exists(p): continue
            ans,basis=parse(p)
            label='UNPARSED' if ans is None else None
            if ans is not None:
                if abs(ans-v['correct'])<=TOL: label='correct'
                else:
                    for k,val in v.items():
                        if k!='correct' and abs(ans-val)<=TOL:
                            label=k; break
                    if label is None: label='other'
            s=summary[c][m]; s['n']+=1
            if label=='correct': s['ok']+=1
            else: s['wrong'].append(label)
            rows.append((c,m,r,ans,label,basis))

print(f"{'case':12s} {'depth':5s} {'ent':4s} {'model':7s} {'rep':3s} {'answer':>14s}  label")
for c,m,r,a,l,b in rows:
    t=truth[c]
    astr=f"{a:,.2f}" if a is not None else "None"
    print(f"{c:12s} {t['depth']:<5d} {t['n_entities']:<4d} {m:7s} {r:<3d} {astr:>14s}  {l}")

print("\n--- SUMMARY ---")
print(f"{'case':12s} {'depth':5s} {'ent':4s} {'sonnet':>8s} {'opus':>8s}  wrong-groupings seen")
for c in CASES:
    t=truth[c]
    s=summary[c]['sonnet']; o=summary[c]['opus']
    w=sorted(set(s['wrong']+o['wrong']))
    print(f"{c:12s} {t['depth']:<5d} {t['n_entities']:<4d} {s['ok']}/{s['n']:>6} {o['ok']}/{o['n']:>6}  {', '.join(w) if w else '-'}")

print("\n--- BASIS strings for every non-correct answer (rule 3) ---")
for c,m,r,a,l,b in rows:
    if l!='correct':
        print(f"[{c} {m} r{r}] ans={a} label={l}\n   basis: {b}\n")

print("\n--- ground truth ---")
for c in CASES:
    t=truth[c]
    print(c, 'depth',t['depth'],'correct',f"{t['variants']['correct']:,.2f}",'groups',t['groups'])
