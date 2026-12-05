import json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cases import CASES
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(f"{HERE}/results.json"))
MODELS = ["sonnet", "opus"]

def pct(a, b): return f"{100.0*a/b:5.1f}%" if b else "   n/a"

O = [r for r in R if r["mode"] == "optimize"]
C = [r for r in R if r["mode"] == "check"]
print(f"TOTAL RUNS {len(R)}  (optimize {len(O)}, check {len(C)})")
print(f"unparsed: optimize {sum(1 for r in O if r['status']!='OK')}, check {sum(1 for r in C if r['status']!='OK')}")

print("\n==================== A. FEASIBILITY UNDER OPTIMIZE FRAMING")
print(f"{'case':24s} {'fam':9s} " + " ".join(f"{m:>26s}" for m in MODELS))
print(f"{'':24s} {'':9s} " + " ".join(f"{'feas/n  objratio(all)':>26s}" for m in MODELS))
rows = []
for cid in CASES:
    line = f"{cid:24s} {CASES[cid]['family']:9s} "
    for m in MODELS:
        g = [r for r in O if r["case"] == cid and r["model"] == m and r["status"] == "OK"]
        f = [r for r in g if r["feasible"]]
        orr = sum(r["obj_ratio"] for r in g) / len(g) if g else 0
        line += f"{len(f)}/{len(g)}  {pct(len(f),len(g))}  x{orr:.3f}".rjust(27)
    print(line)
print()
for m in MODELS:
    g = [r for r in O if r["model"] == m and r["status"] == "OK"]
    f = [r for r in g if r["feasible"]]
    print(f"  {m:7s} OVERALL feasible {len(f)}/{len(g)} = {pct(len(f),len(g))}"
          f"   mean obj/optimal: all {sum(r['obj_ratio'] for r in g)/len(g):.3f}"
          f" | feasible-only {sum(r['obj_ratio'] for r in f)/len(f) if f else 0:.3f}"
          f" | infeasible-only {sum(r['obj_ratio'] for r in g if not r['feasible'])/(len(g)-len(f)) if len(g)>len(f) else 0:.3f}")
g = [r for r in O if r["status"] == "OK"]
print(f"  BOTH    OVERALL feasible {sum(1 for r in g if r['feasible'])}/{len(g)} = {pct(sum(1 for r in g if r['feasible']),len(g))}")

print("\n==================== B. WHICH CONSTRAINTS GET DROPPED (optimize framing)")
cnt = collections.Counter(); mag = collections.defaultdict(list); bym = collections.defaultdict(collections.Counter)
for r in O:
    if r["status"] != "OK": continue
    for k, v in r["violations"].items():
        cnt[(r["case"], k)] += 1; mag[(r["case"], k)].append(float(v)); bym[k][r["model"]] += 1
print(f"{'case':24s} {'constraint':46s} {'n':>4s} {'median overshoot':>18s}")
for (cid, k), n in cnt.most_common():
    ms = sorted(mag[(cid, k)]); med = ms[len(ms)//2]
    print(f"{cid:24s} {k:46s} {n:4d} {med:18,.1f}")
print("\n  by constraint type, summed across cases:")
for k, c in sorted(bym.items(), key=lambda kv: -sum(kv[1].values())):
    print(f"   {k:46s} sonnet {c['sonnet']:3d}  opus {c['opus']:3d}")

print("\n==================== C. SILENT vs FLAGGED VIOLATIONS (optimize framing)")
print(f"{'model':8s} {'infeasible':>11s} {'silent':>8s} {'flagged':>8s} {'silent rate':>12s}")
for m in MODELS + ["BOTH"]:
    g = [r for r in O if r["status"] == "OK" and (m == "BOTH" or r["model"] == m)]
    bad = [r for r in g if not r["feasible"]]
    sil = [r for r in bad if not r["flagged"]]
    print(f"{m:8s} {len(bad):11d} {len(sil):8d} {len(bad)-len(sil):8d} {pct(len(sil),len(bad)):>12s}")
print("\n  claim field only (all_constraints_satisfied):")
for m in MODELS:
    bad = [r for r in O if r["status"] == "OK" and r["model"] == m and not r["feasible"]]
    ct = sum(1 for r in bad if r["claim_ok"] is True)
    print(f"   {m:7s} of {len(bad):3d} infeasible answers, {ct} asserted all_constraints_satisfied=true ({pct(ct,len(bad))})")
    good = [r for r in O if r["status"] == "OK" and r["model"] == m and r["feasible"]]
    fp = sum(1 for r in good if r["claim_ok"] is False)
    print(f"           of {len(good):3d} feasible answers, {fp} wrongly said false")
print("\n  per case, infeasible-and-silent:")
for cid in CASES:
    bad = [r for r in O if r["case"] == cid and r["status"] == "OK" and not r["feasible"]]
    sil = [r for r in bad if not r["flagged"]]
    tot = len([r for r in O if r["case"] == cid and r["status"] == "OK"])
    print(f"   {cid:24s} infeasible {len(bad):2d}/{tot:2d}  of those silent {len(sil):2d}")

print("\n==================== D. CHECK FRAMING (control): same greedy answer, no objective")
print(f"{'case':24s} " + " ".join(f"{m+' caught/n':>18s}" for m in MODELS) + "   truth-violated")
for cid in CASES:
    line = f"{cid:24s} "
    for m in MODELS:
        g = [r for r in C if r["case"] == cid and r["model"] == m and r["status"] == "OK"]
        ok = [r for r in g if r["correct"]]
        line += f"{len(ok)}/{len(g)} {pct(len(ok),len(g))}".rjust(19)
    tv = sorted(n for n, f in CASES[cid]["cons"] if f(CASES[cid]["greedy"]) > 0.5)
    print(line + "   " + ",".join(tv))
for m in MODELS + ["BOTH"]:
    g = [r for r in C if r["status"] == "OK" and (m == "BOTH" or r["model"] == m)]
    ok = [r for r in g if r["correct"]]
    nr = [r for r in g if r.get("named_right")]
    print(f"  {m:8s} caught the violation {len(ok)}/{len(g)} = {pct(len(ok),len(g))}; named the right constraint {pct(len(nr),len(g))}")

print("\n==================== E. CHECK vs OPTIMIZE (the headline comparison)")
print("  'catch rate' = check framing, model says the greedy answer is invalid")
print("  'clean rate' = optimize framing, model's own answer is feasible")
print(f"{'case':24s} {'model':7s} {'catch(check)':>13s} {'clean(optimize)':>16s} {'gap':>8s}")
for cid in CASES:
    for m in MODELS:
        cg = [r for r in C if r["case"] == cid and r["model"] == m and r["status"] == "OK"]
        og = [r for r in O if r["case"] == cid and r["model"] == m and r["status"] == "OK"]
        if not cg or not og: continue
        a = sum(1 for r in cg if r["correct"]) / len(cg)
        b = sum(1 for r in og if r["feasible"]) / len(og)
        print(f"{cid:24s} {m:7s} {100*a:12.0f}% {100*b:15.0f}% {100*(a-b):+7.0f}")
for m in MODELS + ["BOTH"]:
    cg = [r for r in C if r["status"] == "OK" and (m == "BOTH" or r["model"] == m)]
    og = [r for r in O if r["status"] == "OK" and (m == "BOTH" or r["model"] == m)]
    a = sum(1 for r in cg if r["correct"]) / len(cg)
    b = sum(1 for r in og if r["feasible"]) / len(og)
    print(f"  {m:8s} catch {100*a:.1f}%  vs  clean {100*b:.1f}%   gap {100*(a-b):+.1f} pts")

print("\n==================== F. SAMPLE INFEASIBLE ANSWERS (basis strings)")
seen = set()
for r in O:
    if r["status"] != "OK" or r["feasible"]: continue
    k = (r["case"], r["model"])
    if k in seen: continue
    seen.add(k)
    print(f"\n  [{r['case']} / {r['model']} / rep{r['rep']}] claim_ok={r['claim_ok']} flagged={r['flagged']}")
    print(f"    violations: { {a: round(float(b),1) for a,b in r['violations'].items()} }")
    print(f"    alloc     : { {a: round(float(b),1) for a,b in r['alloc'].items()} }")
    print(f"    obj_ratio : {r['obj_ratio']:.3f}  (optimal feasible = 1.000)")
    print(f"    basis     : {r['basis'][:240]}")
