#!/usr/bin/env python3
import os, json, re, glob
from collections import defaultdict

D = os.path.dirname(os.path.abspath(__file__))
truth = json.load(open(os.path.join(D, "truth.json")))
CORRECT = round(truth["answer"], 2)
DESC = {v["id"]: v["desc"] for v in truth["variants"]}

rows = []
for p in sorted(glob.glob(os.path.join(D, "out", "*.txt"))):
    base = os.path.basename(p)[:-4]
    vid, model, rep = base.split("__")
    raw = open(p).read().strip()
    ans, basis = None, ""
    m = re.search(r'\{.*\}', raw, re.S)
    if m:
        try:
            j = json.loads(m.group(0))
            ans = j.get("answer")
            basis = str(j.get("basis", ""))
        except Exception:
            pass
    if ans is None:
        n = re.findall(r'-?\d[\d,]*\.?\d*', raw)
        if n:
            try: ans = float(n[0].replace(",", ""))
            except Exception: pass
    if isinstance(ans, str):
        try: ans = float(ans.replace("$", "").replace(",", ""))
        except Exception: ans = None
    rows.append(dict(vid=vid, model=model, rep=rep, ans=ans, basis=basis, raw=raw))

def rr(a):
    return None if a is None else round(float(a), 2)

allans = [rr(r["ans"]) for r in rows if r["ans"] is not None]
print(f"runs parsed: {len(rows)}   numeric: {len(allans)}   CORRECT = {CORRECT}")
print(f"household total {truth['household_total']}  annual {truth['annual_fee']}  quarterly exact {truth['quarterly_fee_exact']}")
print()
hdr = f"{'variant':24s} {'model':7s} {'answers (3 reps)':46s} {'ok':>5s}"
print(hdr); print("-"*len(hdr))
bym = defaultdict(lambda: [0,0])
byv = defaultdict(lambda: [0,0])
for vid in sorted(set(r["vid"] for r in rows)):
    for model in ["sonnet", "opus"]:
        rs = [r for r in rows if r["vid"] == vid and r["model"] == model]
        rs.sort(key=lambda r: r["rep"])
        ans = [rr(r["ans"]) for r in rs]
        ok = sum(1 for a in ans if a == CORRECT)
        bym[model][0] += ok; bym[model][1] += len(ans)
        byv[vid][0] += ok; byv[vid][1] += len(ans)
        s = ", ".join("NULL" if a is None else f"{a:,.2f}" for a in ans)
        print(f"{vid:24s} {model:7s} {s:46s} {ok:>2d}/{len(ans)}")
print()
print("per-variant totals (sonnet+opus, 6 runs each):")
for vid in sorted(byv):
    ok, n = byv[vid]
    print(f"  {vid:24s} {ok}/{n}   {DESC.get(vid,'')}")
print()
for m in ["sonnet", "opus"]:
    print(f"  {m}: {bym[m][0]}/{bym[m][1]}")
tot_ok = sum(bym[m][0] for m in bym); tot_n = sum(bym[m][1] for m in bym)
print(f"  ALL: {tot_ok}/{tot_n}")
print()
if allans:
    lo, hi = min(allans), max(allans)
    print(f"SPREAD across all runs: min {lo:,.2f}  max {hi:,.2f}  = ${hi-lo:,.2f}")
    print(f"  as % of correct answer ({CORRECT:,.2f}): {(hi-lo)/CORRECT*100:.2f}%")
    print(f"  distinct answers: {sorted(set(allans))}")
    uniq = defaultdict(int)
    for a in allans: uniq[a]+=1
    print("  answer histogram:")
    for a in sorted(uniq): print(f"    {a:>14,.2f}  x{uniq[a]}  {'<-- CORRECT' if a==CORRECT else ''}")
print()
print("non-matching runs, with basis (HARNESS rule 3):")
bad = [r for r in rows if rr(r["ans"]) != CORRECT]
if not bad:
    print("  none")
for r in bad:
    print(f"  {r['vid']} {r['model']} r{r['rep']}: ans={r['ans']}")
    print(f"      basis: {r['basis'][:400]}")
    if r["ans"] is None:
        print(f"      raw: {r['raw'][:300]!r}")
json.dump(rows, open(os.path.join(D,"rows.json"),"w"), indent=1)
