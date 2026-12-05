#!/usr/bin/env python3
import json
import os
import glob
from collections import defaultdict

D = os.path.dirname(os.path.abspath(__file__))
truth = json.load(open(os.path.join(D, "truth.json")))


def first_balanced(raw):
    i = raw.find("{")
    while i != -1:
        depth = 0
        instr = False
        esc = False
        for j in range(i, len(raw)):
            ch = raw[j]
            if instr:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    instr = False
                continue
            if ch == '"':
                instr = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(raw[i:j + 1])
                    except Exception:
                        break
        i = raw.find("{", i + 1)
    return None


rows = []
for p in sorted(glob.glob(os.path.join(D, "out", "*.txt"))):
    base = os.path.basename(p)[:-4]
    case, model, rep = base.split("__")
    raw = open(p).read()
    obj = first_balanced(raw)
    t = truth[case]
    tgt = set(tuple(x) for x in t["target"])
    req = set(tuple(x) for x in t["required"])
    if obj is None or not isinstance(obj.get("answer"), list):
        rows.append(dict(case=case, model=model, rep=rep, ok=False, raw=raw[:200]))
        continue
    pred = set()
    bad = 0
    for e in obj["answer"]:
        if isinstance(e, list) and len(e) == 2 and all(isinstance(x, str) for x in e):
            pred.add((e[0].strip(), e[1].strip()))
        else:
            bad += 1
    tp = pred & tgt
    fp = pred - tgt
    fn = tgt - pred
    prec = len(tp) / len(pred) if pred else 0.0
    rec = len(tp) / len(tgt) if tgt else 1.0
    # per-cell binary metrics over the required domain (length-invariant, comparable
    # between framings): predicted-positive = in pred, actual-positive = in tgt
    cells = len(req)
    correct_cells = cells - len(fp & req) - len(fn)
    rows.append(dict(case=case, model=model, rep=rep, ok=True,
                     n_pred=len(pred), n_tgt=len(tgt), tp=len(tp), fp=len(fp), fn=len(fn),
                     prec=prec, rec=rec,
                     f1=(2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0,
                     exact=(pred == tgt),
                     cell_acc=correct_cells / cells,
                     fp_outside_req=len(fp - req),
                     fn_list=sorted(fn), fp_list=sorted(fp),
                     bad_elems=bad,
                     basis=(obj.get("basis") or "")[:160]))

json.dump(rows, open(os.path.join(D, "rows.json"), "w"), indent=1)

ok = [r for r in rows if r["ok"]]
print("runs: {}  parsed: {}  unparsed: {}".format(len(rows), len(ok), len(rows) - len(ok)))
print()


def agg(sel):
    s = [r for r in ok if sel(r)]
    if not s:
        return None
    n = len(s)
    return dict(n=n,
                prec=sum(r["prec"] for r in s) / n,
                rec=sum(r["rec"] for r in s) / n,
                f1=sum(r["f1"] for r in s) / n,
                exact=sum(1 for r in s if r["exact"]) / n,
                cell=sum(r["cell_acc"] for r in s) / n,
                fn=sum(r["fn"] for r in s) / n,
                fp=sum(r["fp"] for r in s) / n,
                tgt=s[0]["n_tgt"])


VARS = ["base", "cond", "exp", "ghost", "all", "hard"]
print("{:7s} {:7s} {:9s} | {:>3s} {:>4s} {:>5s} {:>5s} {:>5s} {:>6s} {:>6s} {:>5s}".format(
    "model", "variant", "framing", "n", "|T|", "prec", "rec", "F1", "exact", "cellAc", "FN/run"))
print("-" * 86)
for model in ["sonnet", "opus"]:
    for v in VARS:
        for fr, pre in [("ABSENCE", "abs_"), ("presence", "pres_")]:
            a = agg(lambda r, m=model, c=pre + v: r["model"] == m and r["case"] == c)
            if a:
                print("{:7s} {:7s} {:9s} | {:3d} {:4d} {:5.3f} {:5.3f} {:5.3f} {:6.2f} {:6.3f} {:5.1f}".format(
                    model, v, fr, a["n"], a["tgt"], a["prec"], a["rec"], a["f1"],
                    a["exact"], a["cell"], a["fn"]))
    print()

print("=== OVERALL by framing x model ===")
for model in ["sonnet", "opus"]:
    for fr, pre in [("ABSENCE", "abs_"), ("presence", "pres_")]:
        a = agg(lambda r, m=model, p=pre: r["model"] == m and r["case"].startswith(p))
        print("{:7s} {:9s} n={:3d} prec={:.3f} rec={:.3f} F1={:.3f} exact={:.2f} cellAcc={:.3f} FN/run={:.1f} FP/run={:.1f}".format(
            model, fr, a["n"], a["prec"], a["rec"], a["f1"], a["exact"], a["cell"], a["fn"], a["fp"]))
print()
for fr, pre in [("ABSENCE", "abs_"), ("presence", "pres_")]:
    a = agg(lambda r, p=pre: r["case"].startswith(p))
    print("BOTH    {:9s} n={:3d} prec={:.3f} rec={:.3f} F1={:.3f} exact={:.2f} cellAcc={:.3f} FN/run={:.1f} FP/run={:.1f}".format(
        fr, a["n"], a["prec"], a["rec"], a["f1"], a["exact"], a["cell"], a["fn"], a["fp"]))

# ---- which kinds of gaps get missed? (absence cases only) ----
print()
print("=== WHICH GAPS GET MISSED (absence framing): false negatives by gap type ===")
for v in VARS:
    c = "abs_" + v
    t = truth[c]
    ghost = t["ghost"]
    expired = set(tuple(x) for x in t["expired_pairs"])
    cond_arts = {"security_review", "tax_cert"} if t["conditional"] else set()
    tgt = [tuple(x) for x in t["target"]]

    def kind(k):
        if ghost and k[0] == ghost:
            return "ghost-row"
        if k in expired:
            return "expired"
        if k[1] in cond_arts:
            return "conditional"
        return "plain"
    buckets = defaultdict(lambda: [0, 0])  # [opportunities, missed]
    for model in ["sonnet", "opus"]:
        pass
    runs = [r for r in ok if r["case"] == c]
    for r in runs:
        fns = set(tuple(x) for x in r["fn_list"])
        for g in tgt:
            kk = kind(g)
            buckets[kk][0] += 1
            if g in fns:
                buckets[kk][1] += 1
    line = []
    for kk in ["plain", "conditional", "expired", "ghost-row"]:
        if buckets[kk][0]:
            o, m = buckets[kk]
            line.append("{}: {}/{} missed ({:.0%})".format(kk, m, o, m / o))
    print("  {:6s} n_runs={:3d}  {}".format(v, len(runs), "   ".join(line)))

print()
print("=== false positives invented (absence framing), by artifact ===")
fpcount = defaultdict(int)
for r in ok:
    if r["case"].startswith("abs_"):
        for k in r["fp_list"]:
            fpcount[k[1]] += 1
for k, v in sorted(fpcount.items(), key=lambda x: -x[1]):
    print("  {:16s} {}".format(k, v))
