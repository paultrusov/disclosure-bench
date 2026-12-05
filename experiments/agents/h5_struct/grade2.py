import json, os, re, glob
D = os.path.dirname(os.path.abspath(__file__))
truth = json.load(open(os.path.join(D, "truth.json")))
rows = []
for p in sorted(glob.glob(os.path.join(D, "out2", "*.txt"))):
    base = os.path.basename(p)[:-4]
    c, m, r = base.split("__")
    raw = open(p).read().strip()
    mt = re.search(r'\{.*\}', raw, re.S)
    num = None; mode = ""; basis = ""; parsed = False
    if mt:
        try:
            j = json.loads(mt.group(0))
            parsed = True
            v = j.get("capacity")
            if isinstance(v, (int, float)):
                num = float(v)
            else:
                mnum = re.search(r'-?\d+\.?\d*', str(v) or "")
                num = float(mnum.group(0)) if mnum else None
            mode = str(j.get("governing_mode", ""))
            basis = str(j.get("basis", ""))
        except Exception:
            pass
    t = truth[c]
    num_ok = num is not None and abs(num - t["answer"]) <= 0.01*abs(t["answer"])
    ml = mode.lower()
    mode_ok = any(k in ml for k in t["mode_keys"])
    # which non-governing value did the number match, if any?
    matched_other = ""
    if num is not None:
        for name, val in t["other"].items():
            if abs(num - val) <= 0.01*abs(val):
                matched_other = name
    rows.append(dict(case=c, model=m, rep=r, parsed=parsed, num=num, num_ok=num_ok,
                     mode=mode, mode_ok=mode_ok, matched_other=matched_other, basis=basis))

json.dump(rows, open(os.path.join(D, "graded.json"), "w"), indent=1)

cases = sorted(truth.keys())
models = ["sonnet", "opus"]
print(f"{'case':30} {'truth':>10} | " + " | ".join(f"{m} num/mode" for m in models))
for c in cases:
    cells = []
    for m in models:
        rs = [x for x in rows if x["case"] == c and x["model"] == m]
        cells.append(f"{sum(x['num_ok'] for x in rs)}/{len(rs)}  {sum(x['mode_ok'] for x in rs)}/{len(rs)}")
    print(f"{c:30} {truth[c]['answer']:10.3f} | " + " | ".join(f"{x:>14}" for x in cells))

print()
for m in models + [None]:
    rs = [x for x in rows if m is None or x["model"] == m]
    lbl = m or "BOTH"
    print(f"{lbl:7} n={len(rs):3}  number correct={sum(x['num_ok'] for x in rs):3}  "
          f"mode correct={sum(x['mode_ok'] for x in rs):3}  "
          f"WRONG MODE NAMED={sum(not x['mode_ok'] for x in rs):3}  "
          f"number==a non-governing mode's value={sum(1 for x in rs if x['matched_other']):3}  "
          f"unparsed={sum(not x['parsed'] for x in rs):3}")

print("\n--- all rows where number OR mode wrong ---")
for x in rows:
    if not (x["num_ok"] and x["mode_ok"]):
        print(f"{x['case']:28} {x['model']:7} r{x['rep']} num={x['num']} truth={truth[x['case']]['answer']:.3f} "
              f"mode='{x['mode']}' other_match='{x['matched_other']}'\n   basis: {x['basis'][:300]}")
