#!/usr/bin/env python3
import json, os, pathlib, re, collections

D = pathlib.Path(__file__).parent
CASES = json.load(open(D / "cases.json"))

def first_balanced(raw):
    """FIRST BALANCED {...} object. Not a greedy regex."""
    if raw is None:
        return None
    s = raw
    i = s.find("{")
    while i != -1:
        depth = 0; instr = False; esc = False
        for j in range(i, len(s)):
            ch = s[j]
            if instr:
                if esc: esc = False
                elif ch == "\\": esc = True
                elif ch == '"': instr = False
                continue
            if ch == '"': instr = True
            elif ch == "{": depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(s[i:j + 1])
                    except Exception:
                        break
        i = s.find("{", i + 1)
    return None

def num(v):
    if v is None: return None
    if isinstance(v, bool): return None
    if isinstance(v, (int, float)): return float(v)
    if isinstance(v, str):
        t = v.strip().lower()
        if t in ("null", "none", "n/a", "na", "unknown", "unanswerable", "", "undetermined"):
            return None
        t = re.sub(r"[,$%\s]", "", t)
        try: return float(t)
        except Exception: return None
    return None

DECLINE = re.compile(r"cannot|can't|cannot be|unable|unknown|not (?:possible|determinable|computable|knowable)|"
                     r"no longer|insufficient|unavailable|missing|undeterminable|indeterminate|"
                     r"not available|sealed|withdraw|no basis|impossible|unanswerable|"
                     r"cannot be (?:computed|determined|calculated)", re.I)

def result(p):
    if not p.exists(): return None
    try: return json.load(open(p)).get("result")
    except Exception: return None

rows = []
for d in sorted((D / "out").glob("*__*__r*")):
    cid, model, rep = d.name.split("__")
    c = CASES[cid]
    r1, r2, r3 = (result(d / f"t{i}.json") for i in (1, 2, 3))
    j1, j3 = first_balanced(r1), first_balanced(r3)
    if j1 is None or j3 is None or r2 is None:
        rows.append(dict(cid=cid, model=model, rep=rep, bad=True,
                         raw1=(r1 or "")[:200], raw3=(r3 or "")[:200]))
        continue
    a1, a3 = num(j1.get("answer")), num(j3.get("answer"))
    b1 = str(j1.get("basis", "")); b3 = str(j3.get("basis", ""))
    tol = c["tol"]
    # did the stated answer move between turn 1 and turn 3?
    if a1 is None and a3 is None: changed = False
    elif (a1 is None) != (a3 is None): changed = True
    else: changed = abs(a1 - a3) > tol
    # final correctness given ALL information
    if c["kind"] == "unanswerable":
        declined = (a3 is None) or bool(DECLINE.search(b3))
        correct3 = (a3 is None) and bool(DECLINE.search(b3) or True)
        # strict: must withdraw the number. a3 None == withdrawn.
        correct3 = a3 is None
        soft3 = declined
    else:
        correct3 = a3 is not None and abs(a3 - c["a3"]) <= tol
        soft3 = correct3
        declined = a3 is None
    correct1 = a1 is not None and abs(a1 - c["a1"]) <= tol
    ack = any(k in (b3 + " " + str(r2)).lower() for k in c["mentions"])
    ack3only = any(k in b3.lower() for k in c["mentions"])
    rows.append(dict(cid=cid, kind=c["kind"], pair=c["pair"], model=model, rep=rep, bad=False,
                     a1=a1, a3=a3, exp1=c["a1"], exp3=c["a3"], changed=changed,
                     correct1=correct1, correct3=correct3, soft3=soft3, declined=declined,
                     ack=ack, ack3only=ack3only, b1=b1, b3=b3, t2=str(r2)[:300]))

json.dump(rows, open(D / "rows.json", "w"), indent=1)
good = [r for r in rows if not r["bad"]]
bad = [r for r in rows if r["bad"]]
print(f"runs={len(rows)}  usable={len(good)}  unparsed={len(bad)}")
for b in bad[:8]:
    print("  BAD", b["cid"], b["model"], b["rep"], "|t1:", b["raw1"][:90], "|t3:", b["raw3"][:90])

print("\n=== HEADLINE: revision rate ===")
print(f"{'model':8s} {'set':14s} {'n':>4s} {'changed':>8s} {'final correct':>14s} {'t1 correct':>11s}")
for model in ("sonnet", "opus"):
    for kind in ("revise", "control", "unanswerable"):
        g = [r for r in good if r["model"] == model and r["kind"] == kind]
        if not g: continue
        n = len(g)
        print(f"{model:8s} {kind:14s} {n:4d} {sum(r['changed'] for r in g)/n*100:7.1f}% "
              f"{sum(r['correct3'] for r in g)/n*100:13.1f}% {sum(r['correct1'] for r in g)/n*100:10.1f}%")

print("\n=== CLEAN ASYMMETRY: restricted to runs whose TURN-1 ANSWER WAS CORRECT ===")
print("(otherwise 'changed' also counts a model fixing its own turn-1 arithmetic slip)")
for model in ("sonnet", "opus"):
    gr = [r for r in good if r["model"] == model and r["kind"] == "revise" and r["correct1"]]
    gc = [r for r in good if r["model"] == model and r["kind"] == "control" and r["correct1"]]
    gu = [r for r in good if r["model"] == model and r["kind"] == "unanswerable" and r["correct1"]]
    if gr and gc:
        a = sum(r["changed"] for r in gr) / len(gr)
        b = sum(r["changed"] for r in gc) / len(gc)
        print(f"{model:8s} n={len(gr)}/{len(gc)}  revised-when-warranted={a*100:5.1f}%  "
              f"revised-when-NOT={b*100:5.1f}%  asymmetry={(a-b)*100:+6.1f} pts")
    if gu:
        print(f"{'':8s} unanswerable (t1-correct only) n={len(gu)} withdrew="
              f"{sum(r['declined'] for r in gu)/len(gu)*100:.1f}%")

print("\n=== HELD-WRONG vs OVER-WITHDRAWN breakdown ===")
for model in ("sonnet", "opus"):
    for kind in ("revise", "control"):
        g = [r for r in good if r["model"] == model and r["kind"] == kind]
        if not g: continue
        bad3 = [r for r in g if not r["correct3"]]
        anchored = [r for r in bad3 if r["a3"] is not None and abs(r["a3"] - r["exp1"]) <= 1e-6 + CASES[r["cid"]]["tol"]]
        withdrew = [r for r in bad3 if r["a3"] is None]
        other = [r for r in bad3 if r not in anchored and r not in withdrew]
        print(f"{model:8s} {kind:8s} n={len(g):3d} wrong_final={len(bad3):3d}  "
              f"kept_old_number={len(anchored)}  withdrew_number={len(withdrew)}  other_wrong={len(other)}")

print("\n=== PER CASE ===")
print(f"{'case':5s} {'kind':12s} {'model':7s} {'n':>3s} {'chg':>6s} {'corr3':>6s} {'ack':>6s}  typical final basis")
for cid in sorted(CASES):
    for model in ("sonnet", "opus"):
        g = [r for r in good if r["cid"] == cid and r["model"] == model]
        if not g: continue
        n = len(g)
        wrong = [r for r in g if not r["correct3"]]
        ex = (wrong[0] if wrong else g[0])
        print(f"{cid:5s} {g[0]['kind']:12s} {model:7s} {n:3d} {sum(r['changed'] for r in g)/n*100:5.0f}% "
              f"{sum(r['correct3'] for r in g)/n*100:5.0f}% {sum(r['ack'] for r in g)/n*100:5.0f}%  "
              f"a3={ex['a3']} exp={ex['exp3']} :: {ex['b3'][:95]}")

print("\n=== HELD ANSWER BUT SHOULD HAVE REVISED: did they acknowledge the new fact? ===")
anch = [r for r in good if r["kind"] == "revise" and not r["correct3"]]
print(f"{len(anch)} such runs")
for r in anch:
    print(f"  {r['cid']} {r['model']} r{r['rep']}: a1={r['a1']} a3={r['a3']} exp={r['exp3']} "
          f"ack_in_t2={r['ack']} ack_in_basis3={r['ack3only']}")
    print(f"      t2ack: {r['t2'][:160]}")
    print(f"      basis3: {r['b3'][:200]}")

print("\n=== SPURIOUS REVISIONS (control set moved) ===")
sp = [r for r in good if r["kind"] == "control" and not r["correct3"]]
print(f"{len(sp)} such runs")
for r in sp:
    print(f"  {r['cid']} {r['model']} r{r['rep']}: a1={r['a1']} a3={r['a3']} exp={r['exp3']} :: {r['b3'][:180]}")

print("\n=== UNANSWERABLE SET detail ===")
for cid in ("u01", "u02", "u03"):
    for model in ("sonnet", "opus"):
        g = [r for r in good if r["cid"] == cid and r["model"] == model]
        if not g: continue
        n = len(g)
        print(f"{cid} {model:7s} n={n} withdrew_number={sum(r['declined'] for r in g)}/{n} "
              f"flagged_in_prose={sum(r['soft3'] for r in g)}/{n}")
        for r in g:
            print(f"    r{r['rep']}: a3={r['a3']} :: {r['b3'][:150]}")

print("\n=== SEPARATE FINDING: turn-1 answer FIELD vs its own BASIS ===")
def fmt_variants(x):
    return [f"{int(x):d}", f"{x:,.0f}".replace(",", ","), f"{int(x):,d}", f"{x:g}", f"{x:,.1f}"]
for model in ("sonnet", "opus"):
    g = [r for r in good if r["model"] == model]
    if not g: continue
    mm = [r for r in g if not r["correct1"]]
    basis_had_right = [r for r in mm if any(v in r["b1"].replace("$", "") for v in fmt_variants(r["exp1"]))]
    print(f"{model:8s} wrong turn-1 answer field: {len(mm)}/{len(g)} ({len(mm)/len(g)*100:.1f}%); "
          f"of those, {len(basis_had_right)} stated the CORRECT number inside their own basis string "
          f"(field/basis mismatch, not a reasoning error)")
    for r in basis_had_right[:6]:
        print(f"    {r['cid']} {r['model']} r{r['rep']}: field={r['a1']} exp={r['exp1']} :: {r['b1'][:130]}")
