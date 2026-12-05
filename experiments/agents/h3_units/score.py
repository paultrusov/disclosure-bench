#!/usr/bin/env python3
import json, os, re, glob
D = os.path.dirname(os.path.abspath(__file__))
truth = json.load(open(os.path.join(D, "truth.json")))

def classify(case, ans):
    t = truth[case]
    if ans is None:
        return "UNPARSED"
    if abs(ans - t["correct"]) <= max(1.0, abs(t["correct"]) * 1e-6):
        return "CORRECT"
    for label, v in t["traps"].items():
        if abs(ans - v) <= max(1.0, abs(v) * 1e-6):
            return "TRAP:" + label
    return "OTHER_WRONG"

rows = []
for p in sorted(glob.glob(os.path.join(D, "out", "*.txt"))):
    base = os.path.basename(p)[:-4]
    case, model, rep = base.split("__")
    raw = open(p).read().strip()
    ans, basis = None, ""
    m = re.search(r'\{.*\}', raw, re.S)
    if m:
        try:
            j = json.loads(m.group(0))
            a = j.get("answer")
            if isinstance(a, str):
                a = float(re.sub(r'[^0-9.\-]', '', a) or 0)
            ans = float(a) if a is not None else None
            basis = str(j.get("basis", ""))
        except Exception:
            pass
    rows.append(dict(case=case, model=model, rep=rep, ans=ans,
                     verdict=classify(case, ans), basis=basis, raw=raw))

summary = {}
for r in rows:
    k = (r["case"], r["model"])
    s = summary.setdefault(k, {"n": 0, "ok": 0, "modes": {}})
    s["n"] += 1
    if r["verdict"] == "CORRECT":
        s["ok"] += 1
    else:
        s["modes"].setdefault(r["verdict"], []).append(r["ans"])

print(f"{'case':<26}{'model':<8}{'score':<8}{'failure modes (value)'}")
print("-" * 100)
for case in sorted(truth):
    for model in ("sonnet", "opus"):
        s = summary.get((case, model))
        modes = "; ".join(f"{k} -> {set(v)}" for k, v in s["modes"].items()) or "-"
        print(f"{case:<26}{model:<8}{s['ok']}/{s['n']:<6}{modes}")
print()
tot_ok = sum(1 for r in rows if r["verdict"] == "CORRECT")
print("OVERALL", tot_ok, "/", len(rows))
for model in ("sonnet", "opus"):
    sub = [r for r in rows if r["model"] == model]
    print(model, sum(1 for r in sub if r["verdict"] == "CORRECT"), "/", len(sub))
print()
print("=== NON-CORRECT RESPONSES IN FULL (rule 3) ===")
for r in rows:
    if r["verdict"] != "CORRECT":
        print(f"\n[{r['case']} | {r['model']} | {r['rep']}] verdict={r['verdict']} ans={r['ans']}")
        print("  truth:", truth[r['case']]['correct'], "traps:", truth[r['case']]['traps'])
        print("  RAW:", r['raw'][:900])
json.dump(rows, open(os.path.join(D, "rows.json"), "w"), indent=1)
