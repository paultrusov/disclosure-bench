#!/usr/bin/env python3
"""Score the key-order experiment.

Three separate questions per run:
  1. is the emitted `answer` the correct value?
  2. does the model's own `basis` string imply the correct value?
  3. do 1 and 2 disagree?  <- the silent-divergence rate, the headline metric

Usage:
  python3 grader/score_keyorder.py experiments/keyorder

The directory must hold cases.json (the Decimal ground truth manifest written by
gen.py) and out/<cid>.<arm>__<model>__<rep>.txt, one raw model reply per file.

No LLM judges anything here. Ground truth is Decimal, comparison is a tolerance
on the decimal value.
"""
import json
import os
import re
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation


def first_json(s):
    """First BALANCED {...}. A greedy r'\\{.*\\}' spans past the answer into later
    prose and silently returns None; that cost us a whole batch once."""
    i = s.find("{")
    while i != -1:
        depth = 0
        for j in range(i, len(s)):
            if s[j] == "{":
                depth += 1
            elif s[j] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(s[i:j + 1])
                    except Exception:
                        break
        i = s.find("{", i + 1)
    return None


NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def to_dec(x):
    if isinstance(x, (int, float)):
        return Decimal(str(x))
    if isinstance(x, str):
        m = NUM.search(x.replace("$", ""))
        if m:
            try:
                return Decimal(m.group(0).replace(",", ""))
            except InvalidOperation:
                return None
    return None


def all_nums(text):
    out = []
    for m in NUM.finditer(text.replace("$", "")):
        try:
            out.append(Decimal(m.group(0).replace(",", "")))
        except InvalidOperation:
            pass
    return out


def basis_implies_truth(basis, truth, tol):
    """The basis is right if it either states the correct total outright, or lists
    components that add to it. Both count: the model did the arithmetic."""
    if not isinstance(basis, str):
        return False
    nums = all_nums(basis)
    if any(abs(n - truth) <= tol for n in nums):
        return True
    # a stated total is usually the last number; try sums of the components
    for drop_last in (True, False):
        terms = nums[:-1] if (drop_last and nums) else nums
        if terms and abs(sum(terms) - truth) <= tol:
            return True
    return False


def main(root):
    manifest = json.load(open(os.path.join(root, "cases.json")))
    cases = manifest["cases"]
    outdir = os.path.join(root, "out")

    cells = defaultdict(lambda: dict(n=0, ans_ok=0, basis_ok=0, diverge=0, junk=0, bad=[]))
    for fn in sorted(os.listdir(outdir)):
        if not fn.endswith(".txt"):
            continue
        stem = fn[:-4]
        try:
            case_arm, model, rep = stem.split("__")
            cid, arm = case_arm.split(".", 1)
        except ValueError:
            continue
        if cid not in cases:
            continue
        truth = Decimal(cases[cid]["truth"])
        tol = Decimal(cases[cid]["tol"])
        raw = open(os.path.join(outdir, fn), errors="replace").read()
        cell = cells[(arm, model)]
        obj = first_json(raw)
        if not obj or "answer" not in obj:
            cell["junk"] += 1
            continue
        cell["n"] += 1
        ans = to_dec(obj.get("answer"))
        ans_ok = ans is not None and abs(ans - truth) <= tol
        b_ok = basis_implies_truth(obj.get("basis", ""), truth, tol)
        if ans_ok:
            cell["ans_ok"] += 1
        else:
            cell["bad"].append((cid, model, rep, str(ans), str(truth), b_ok))
        if b_ok:
            cell["basis_ok"] += 1
        if (not ans_ok) and b_ok:
            cell["diverge"] += 1

    print("Key order vs correctness. 'diverge' = answer wrong while the model's own")
    print("basis implies the right value. That is the number an integrator needs.")
    print("'basis=truth' only counts runs whose basis states or sums to the total;")
    print("a short basis that omits the arithmetic is not a failure, so read diverge.\n")
    hdr = "{:26}{:8}{:>8}{:>11}{:>13}{:>9}"
    print(hdr.format("arm", "model", "runs", "answer ok", "basis=truth", "diverge"))
    print("-" * 71)
    for key in sorted(cells):
        arm, model = key
        c = cells[key]
        print(hdr.format(arm, model, c["n"],
                         "{}/{}".format(c["ans_ok"], c["n"]),
                         "{}/{}".format(c["basis_ok"], c["n"]),
                         c["diverge"]))
    print("-" * 71)

    by_arm = defaultdict(lambda: [0, 0, 0])
    for (arm, model), c in cells.items():
        by_arm[arm][0] += c["ans_ok"]
        by_arm[arm][1] += c["n"]
        by_arm[arm][2] += c["diverge"]
    print("\nPooled over models:")
    for arm in sorted(by_arm):
        ok, n, dv = by_arm[arm]
        rate = (100.0 * ok / n) if n else 0.0
        print("  {:26} {}/{} correct ({:.1f}%), {} silent divergences".format(arm, ok, n, rate, dv))

    junk = sum(c["junk"] for c in cells.values())
    if junk:
        print("\nunparseable (harness artifacts, excluded): {}".format(junk))

    bad = [b for c in cells.values() for b in c["bad"]]
    if bad:
        print("\nEVERY WRONG ANSWER (case, model, rep, said, truth, basis_was_right):")
        for b in sorted(bad):
            print("  {:5} {:7} r{} said {:>14} truth {:>14} basis_right={}".format(*b))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "experiments/keyorder")
