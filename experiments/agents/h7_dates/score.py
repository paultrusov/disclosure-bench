#!/usr/bin/env python3
import json, os, re, glob
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
truth = json.load(open(os.path.join(BASE, "truth.json")))

def parse(txt):
    txt = txt.strip()
    m = re.search(r'\{.*?"answer"\s*:\s*(-?[\d,]*\.?\d+).*?\}', txt, re.S)
    if not m:
        m2 = re.search(r'"answer"\s*:\s*(-?[\d,]*\.?\d+)', txt, re.S)
        if not m2:
            return None, txt[:300]
        num = m2.group(1)
    else:
        num = m.group(1)
    b = re.search(r'"basis"\s*:\s*"(.*?)"\s*[,}]', txt, re.S)
    return float(num.replace(",", "")), (b.group(1) if b else txt[:300])

rows = defaultdict(lambda: defaultdict(list))
for f in sorted(glob.glob(os.path.join(BASE, "out", "*.txt"))):
    name = os.path.basename(f)[:-4]
    cid, model, rep = name.split("__")
    raw = open(f).read()
    if not raw.strip():
        continue   # still in flight: redirection creates the file before the answer lands
    ans, basis = parse(raw)
    rows[cid][model].append((rep, ans, basis))

def diagnose(cid, ans):
    t = truth[cid]
    if ans is None:
        return "UNPARSEABLE"
    if abs(ans - float(t["correct"])) < 0.02:
        return "CORRECT"
    hits = [k for k, v in t["wrong"].items() if abs(ans - float(v)) < 0.02]
    if hits:
        return " / ".join(hits)
    return "other"

print(f"{'case':30s} {'model':7s} {'n_ok':>5s}  detail")
summary = {}
for cid in sorted(truth):
    for model in ("sonnet", "opus"):
        res = rows[cid].get(model, [])
        diags = [(r, a, diagnose(cid, a), b) for r, a, b in res]
        ok = sum(1 for d in diags if d[2] == "CORRECT")
        summary[(cid, model)] = (ok, len(res), diags)
        print(f"{cid:30s} {model:7s} {ok}/{len(res):<3d}  correct={float(truth[cid]['correct']):,.2f}")
        for r, a, d, b in diags:
            flag = "ok " if d == "CORRECT" else "XX "
            astr = f"{a:,.2f}" if a is not None else "None"
            print(f"{'':38s}{flag}r{r} ans={astr:>14s}  [{d}]")
            if d != "CORRECT":
                print(f"{'':42s}basis: {b[:260]}")

print("\n==== TOTALS ====")
for model in ("sonnet", "opus"):
    ok = sum(v[0] for k, v in summary.items() if k[1] == model)
    n = sum(v[1] for k, v in summary.items() if k[1] == model)
    print(f"{model}: {ok}/{n}")
json.dump({f"{k[0]}|{k[1]}": [v[0], v[1], [[d[0], d[1], d[2], d[3]] for d in v[2]]]
           for k, v in summary.items()}, open(os.path.join(BASE, "scored.json"), "w"), indent=1)
