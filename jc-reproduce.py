#!/usr/bin/env python3
"""Recreate every number in jc-PAPER.tex from this repo. Standard library only, no API key.

    python3 jc-reproduce.py

1. Rebuilds the 22 Valkyrie tasks from valkyrie/build_dataset.py into a temp folder and checks
   they are byte-identical to the committed valkyrie/tasks/ (the benchmark is deterministic).
2. Checks every reference solution scores 1, runs adversarial probes, recomputes every answer key
   independently in exact fractions, and tests each task's pass/fail boundary.
3. Regrades all 520 committed raw model outputs with the SAME grader Valkyrie runs
   (valkyrie/tasks/*/tests/grade.py), prints accuracy and silent-divergence rates, and checks
   run-for-run agreement with the published research scorers.
Exit code is 0 only if every check passes.
"""
import filecmp
import json
import os
import re
import subprocess
import sys
import tempfile
from decimal import Decimal
from fractions import Fraction
from collections import defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TASKS = ROOT / "valkyrie" / "tasks"
sys.path.insert(0, str(TASKS / "orig__answer_first" / "tests"))
from grade import grade  # noqa: E402  the exact file the Valkyrie verifier imports

FAIL = []


def check(ok, msg):
    print(("  PASS  " if ok else "  FAIL  ") + msg)
    if not ok:
        FAIL.append(msg)


def first_json(text):
    i = text.find("{")
    while i != -1:
        depth = 0
        for j in range(i, len(text)):
            depth += {"{": 1, "}": -1}.get(text[j], 0)
            if depth == 0:
                try:
                    obj = json.loads(text[i:j + 1])
                    if isinstance(obj, dict):
                        return obj
                except ValueError:
                    pass
                break
        i = text.find("{", i + 1)
    return None


def fisher(a, n1, b, n2):
    """Two-sided Fisher exact p for a/n1 vs b/n2."""
    k, n = a + b, n1 + n2
    p = lambda x: comb(n1, x) * comb(n2, k - x) / comb(n, k)  # noqa: E731
    p0 = p(a)
    return sum(p(x) for x in range(max(0, k - n2), min(k, n1) + 1) if p(x) <= p0 * (1 + 1e-9))


def same_tree(a, b):
    c = filecmp.dircmp(a, b)
    if c.left_only or c.right_only or c.funny_files:
        return False
    _, mismatch, errors = filecmp.cmpfiles(a, b, c.common_files, shallow=False)
    return not mismatch and not errors and all(same_tree(os.path.join(a, d), os.path.join(b, d))
                                                for d in c.common_dirs)


def step1_rebuild():
    print("\n1. Rebuild the benchmark and compare with the committed tasks")
    src = (ROOT / "valkyrie" / "build_dataset.py").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "tasks"
        code = (src.replace("HERE = pathlib.Path(__file__).resolve().parent",
                            f"HERE = pathlib.Path({str(ROOT / 'valkyrie')!r})", 1)
                   .replace('OUT = HERE / "tasks"', f"OUT = pathlib.Path({str(out)!r})", 1))
        script = Path(tmp) / "build.py"
        script.write_text(code)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, str(script)], cwd=ROOT / "valkyrie",
                           capture_output=True, text=True, env=env)
        check(r.returncode == 0, "build_dataset.py runs" + ("" if r.returncode == 0 else ": " + r.stderr[-300:]))
        n = len([d for d in out.glob("*__*") if d.is_dir()]) if out.exists() else 0
        check(n == 22, f"22 tasks built (got {n})")
        check(out.exists() and same_tree(out, TASKS), "rebuilt tasks are byte-identical to valkyrie/tasks/")


def step2_grader():
    print("\n2. Grader: reference solutions and adversarial probes")
    dirs = sorted(d for d in TASKS.glob("*__*") if d.is_dir())
    sols = [grade(json.loads((d / "solution/answer.json").read_text()),
                  json.loads((d / "tests/expected.json").read_text()))["reward"] for d in dirs]
    check(sum(sols) == len(sols) == 22, f"reference solutions score 1 on {sum(sols)}/{len(sols)} tasks")
    e = json.loads((TASKS / "orig__answer_first/tests/expected.json").read_text())
    probes = [
        ({"answer": 503500, "basis": "x"}, 1, False),
        ({"answer": "$503,500", "basis": "x"}, 1, False),
        ({"answer": "503500-600000", "basis": "x"}, 0, False),
        ({"answer": "503,500 or 573,500", "basis": "x"}, 0, False),
        ({"answer": "about 503500", "basis": "x"}, 0, False),
        ({"answer": [503500], "basis": "x"}, 0, False),
        ({"answer": True, "basis": "x"}, 0, False),
        (json.loads('{"answer": NaN, "basis": "= 503,500"}'), 0, False),
        ({"answer": float("inf"), "basis": "= 503,500"}, 0, False),
        ({"answer": 573500, "basis": "... = 503,500."}, 0, True),
        ({"answer": 467500, "basis": "168,000 + 90,000 + 28,500 + 217,000 = 467,500"}, 0, False),
        ({"basis": "503500"}, 0, False),
        ([1, 2], 0, False),
    ]
    ok = 0
    for a, rw, dv in probes:
        try:
            g = grade(a, e)
            ok += g["reward"] == rw and g["diverged"] == dv
        except Exception:
            pass
    check(ok == len(probes), f"{ok}/{len(probes)} probes (hedges, NaN, inf, lists, bools, own-total-wrong)")
    hashes = {(d / "tests/grade.py").read_bytes() for d in dirs}
    check(len(hashes) == 1, "one grader shared byte-for-byte by all 22 tasks")


def independent_truths():
    """Every answer key recomputed by hand from the task text, in exact fractions, with no
    code shared with the generator. Criterion 2: answers experts would agree on."""
    F = Fraction
    pct = lambda x: F(x) / 100  # noqa: E731
    t = {}
    t["orig"] = 240000 * pct(70) + 180000 * pct(50) + 95000 * pct(30) + 310000 * pct(70)
    t["k01"] = 412000 * pct(80) + 268000 * pct(35) + 155000 * pct(55) + 349000 * pct(80) + 87000 * pct(15)
    t["k02"] = (10_000_000 * pct("0.85") + 15_000_000 * pct("0.60") + 25_000_000 * pct("0.40")
                + (73_400_000 - 50_000_000) * pct("0.25"))
    t["k03"] = 900000 * pct("4.5") + (1242000 - 900000) * pct("7.5")
    t["k04"] = F(1485000) * 41 / (64 + 41 + 23 + 12)
    t["k05"] = F(4200000 + 615000 - 148000 - 322000) / 4200000 * 100
    t["k06"] = F(38 * 720 + 96 * 430 + 184 * 295 + 262 * 180, 38 + 96 + 184 + 262)
    t["k07"] = (640 * F("42.50") * pct(90) + 1150 * F("18.75") * pct(95)
                + 295 * F("136.00") * pct(85) + 820 * F("27.40"))
    t["k08"] = F(96000 * (365 - 112) + 54000 * (365 - 209) + 147000 * (365 - 61), 365)
    t["k09"] = (2860000 - (1000000 * pct(30) + 1000000 * pct(22) + 860000 * pct(15))
                - 214000 - F("137500"))
    t["k10"] = 1845000 + 612000 * F("1.2740") + 938000 * F("1.0865") + 74500000 * F("0.006820")
    return t


def step2b_truths_and_boundaries():
    print("\n2b. Answer keys recomputed independently, and every task's pass/fail boundary")
    mine = independent_truths()
    dirs = sorted(d for d in TASKS.glob("*__*") if d.is_dir())
    agree, boundary = 0, 0
    for d in dirs:
        e = json.loads((d / "tests/expected.json").read_text())
        key, tol = Decimal(e["truth"]), Decimal(e["tol"])
        exact = mine[e["case_id"]]
        agree += abs(Fraction(str(key)) - exact) <= Fraction(str(tol)) / 2  # key is the exact value, rounded
        # right answers pass, wrong ones fail, at the edge of tolerance, for every task
        cases = [(key, 1), (key + tol, 1), (key - tol, 1),
                 (key + tol + Decimal("0.01"), 0), (key - tol - Decimal("0.01"), 0),
                 (key * Decimal("1.01"), 0), (key + 1000, 0)]
        boundary += all(grade({"answer": float(v), "basis": "x"}, e)["reward"] == want for v, want in cases)
    check(agree == len(dirs), f"answer key matches an independent exact recomputation on {agree}/{len(dirs)} tasks")
    check(boundary == len(dirs), f"right answers pass and near-misses fail at the tolerance edge on {boundary}/{len(dirs)} tasks")


def step3b_published_scorers():
    """Criterion 3 proof: the Valkyrie grader reproduces the research scorers run-for-run."""
    print("\n3b. Valkyrie grader vs the published research scorers, run for run")
    import importlib.util
    spec = importlib.util.spec_from_file_location("sk", ROOT / "grader/score_keyorder.py")
    sk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sk)
    agree = n = 0
    for exp, model, arm, case, obj, truth, tol in load_runs():
        if model not in ("sonnet", "opus") or obj is None:
            continue
        t, tl = Decimal(truth), Decimal(tol)
        a = sk.to_dec(obj.get("answer"))
        ok = a is not None and abs(a - t) <= tl
        # experiments/keyorder-mechanism/score.py: the basis states the correct total
        div = (not ok) and a is not None and any(abs(x - t) <= tl for x in sk.all_nums(obj.get("basis", "") or ""))
        g = grade(obj, {"case_id": case, "arm": arm, "truth": truth, "tol": tol})
        n += 1
        agree += bool(g["reward"]) == ok and g["diverged"] == div
    check(agree == n == 260, f"Valkyrie grader agrees with the published scoring on {agree}/{n} Claude runs")


def load_runs():
    """Yield (experiment, model, arm, case, answer_obj, truth, tol) for every committed raw output."""
    T = {"orig": ("503500", "0.5"), "fresh": ("800900", "0.5")}
    d = ROOT / "experiments/keyorder-discovery"
    for f in sorted(d.iterdir()):
        if f.name[0] in "AB" and f.suffix == ".json" and f.name.count(".") == 2:
            arm = "answer_first" if f.name[0] == "A" else "basis_first"
            yield ("1 discovery", "sonnet", arm, "orig",
                   first_json(json.loads(f.read_text())["result"]), *T["orig"])
    for f in sorted((ROOT / "experiments/keyorder-mechanism/out").glob("*.txt")):
        case, model, _ = f.stem.split("__")
        body, arm, _ = case.split("_")
        yield ("2 mechanism-" + body, model, "answer_first" if arm == "A" else "basis_first",
               body, first_json(f.read_text(errors="replace")), *T[body])
    cases = json.loads((ROOT / "experiments/keyorder/cases.json").read_text())["cases"]
    for f in sorted((ROOT / "experiments/keyorder/out").glob("*.txt")):
        case_arm, model, _ = f.stem.split("__")
        cid, arm = case_arm.split(".", 1)
        if cid in cases:
            yield ("3 ten-cases", model, "answer_first" if "answer_first" in arm else "basis_first",
                   cid, first_json(f.read_text(errors="replace")), cases[cid]["truth"], cases[cid]["tol"])
    for label, folder in (("4 glm-file-prompt", "jc-glm-valkyrie/out"),
                          ("5 glm-research", "jc-glm-valkyrie-research/chat"),
                          ("6 glm-research", "jc-glm-valkyrie-research/think")):
        model = {"out": "glm-file", "chat": "glm-off", "think": "glm-think"}[folder.rsplit("/", 1)[1]]
        for f in sorted((ROOT / "experiments" / folder).glob("*.txt")):
            task, _ = f.stem.rsplit("__", 1)
            cid, arm = task.split("__")
            exp = json.loads((TASKS / task / "tests/expected.json").read_text())
            yield (label, model, arm, cid, first_json(f.read_text(errors="replace")),
                   exp["truth"], exp["tol"])


def pct(a, n):
    return f"{a:>3}/{n:<3} {100 * a / n:5.1f}%" if n else "   -"


def step3_regrade():
    print("\n3. Regrade every committed raw output with the Valkyrie grader")
    cell = defaultdict(lambda: [0, 0, 0, 0])  # n, correct, diverged, unparseable
    for exp, model, arm, case, obj, truth, tol in load_runs():
        c = cell[(exp, model, arm)]
        c[0] += 1
        if obj is None:
            c[3] += 1
            continue
        g = grade(obj, {"case_id": case, "arm": arm, "truth": truth, "tol": tol})
        c[1] += g["reward"]
        c[2] += int(g["diverged"])
    total = sum(v[0] for v in cell.values())
    check(total == 520, f"520 raw outputs found (got {total}: 12 + 128 + 120 Claude, 40 + 110 + 110 GLM)")

    print(f"\n  {'experiment':18} {'model':8} {'arm':13} {'correct':>14}   {'silent divergence':>16}")
    for k in sorted(cell):
        n, ok, dv, junk = cell[k]
        print(f"  {k[0]:18} {k[1]:8} {k[2]:13} {pct(ok, n):>14}   {pct(dv, n):>16}" + (f"  ({junk} unparseable)" if junk else ""))

    print("\n  Pooled by model, answer-first vs basis-first")
    for model in ("sonnet", "opus", "claude", "glm-file", "glm-off", "glm-think"):
        A, B = [0, 0, 0], [0, 0, 0]
        for (exp, m, arm), v in cell.items():
            if m == model or (model == "claude" and m in ("sonnet", "opus")):
                t = A if arm == "answer_first" else B
                for i in range(3):
                    t[i] += v[i]
        p = fisher(A[0] - A[1], A[0], B[0] - B[1], B[0])
        print(f"  {model:8} answer-first {pct(A[1], A[0])} correct, {pct(A[2], A[0])} diverged | "
              f"basis-first {pct(B[1], B[0])} correct, {pct(B[2], B[0])} diverged | Fisher p = {p:.2g}")
    return cell


def step4_readme_headline():
    """Every figure the README headline states, recomputed and checked."""
    print("\n4. README headline numbers")
    c = defaultdict(lambda: [0, 0, 0])
    for exp, model, arm, case, obj, truth, tol in load_runs():
        if model not in ("sonnet", "opus") or obj is None:
            continue
        g = grade(obj, {"case_id": case, "arm": arm, "truth": truth, "tol": tol})
        for key in ((exp, arm), ("all-claude", arm)):
            c[key][0] += 1
            c[key][1] += g["reward"]
            c[key][2] += int(g["diverged"])
    A, B = c[("2 mechanism-orig", "answer_first")], c[("2 mechanism-orig", "basis_first")]
    p = fisher(A[0] - A[1], A[0], B[0] - B[1], B[0])
    print(f"  orig: answer-first {A[1]}/{A[0]} correct, {A[2]} divergences | basis-first {B[1]}/{B[0]} | p = {p:.2g}")
    check((A[1], A[0], A[2], B[1], B[0]) == (21, 32, 10, 32, 32) and round(p, 5) == 0.00035,
          "README table: 21/32 vs 32/32, 10 divergences, p = 0.00035")
    A, B = c[("3 ten-cases", "answer_first")], c[("3 ten-cases", "basis_first")]
    print(f"  ten fresh cases: answer-first {A[1]}/{A[0]}, basis-first {B[1]}/{B[0]}, divergences {A[2] + B[2]}")
    check((A[1], A[0], B[1], B[0], A[2] + B[2]) == (58, 60, 60, 60, 0),
          "README replication: 58/60 vs 60/60, zero divergences")
    A, B = c[("all-claude", "answer_first")], c[("all-claude", "basis_first")]
    p = fisher(A[2], A[0], B[2], B[0])
    print(f"  every Claude run: {A[2]}/{A[0]} answer-first divergences vs {B[2]}/{B[0]} basis-first | p = {p:.2g}")
    check((A[2], A[0], B[2], B[0]) == (17, 130, 0, 130),
          "README pooled: 17 silent divergences in 130 answer-first runs, 0 in 130 basis-first")


def step5_existing_evals_miss_it():
    """The optional comparison: one confirmed run, scored three ways."""
    print("\n5. A failure existing checks miss (committed run orig_A_nonull__sonnet__2)")
    f = ROOT / "experiments/keyorder-mechanism/out/orig_A_nonull__sonnet__2.txt"
    obj = first_json(f.read_text())
    truth = Decimal("503500")
    answer_only = Decimal(str(obj["answer"])) == truth          # how answer-field benchmarks score
    stated = [n for n in (Decimal(m.replace(",", "")) for m in re.findall(r"\d[\d,]*", obj["basis"]))]
    reviewer_ok = stated[-1] == truth                            # a reviewer checking the shown work
    g = grade(obj, {"case_id": "orig", "arm": "answer_first", "truth": "503500", "tol": "0.5"})
    print(f"  answer = {obj['answer']}, basis ends '= {stated[-1]:,}'")
    print(f"  answer-only benchmark: {'pass' if answer_only else 'fail'}, indistinguishable from an arithmetic slip")
    print(f"  manual check of the reasoning: {'approves' if reviewer_ok else 'rejects'}, the shown arithmetic is right")
    print(f"  this grader: reward {g['reward']}, diverged {g['diverged']}, the two fields contradict each other")
    check(not answer_only and reviewer_ok and g["diverged"],
          "confirmed: answer-only scoring calls it a plain error, a reviewer approves it, only `diverged` flags it")


def main():
    print("Field Order: recreate the benchmark and every reported number (jc-PAPER.tex)")
    step1_rebuild()
    step2_grader()
    step2b_truths_and_boundaries()
    step3_regrade()
    step3b_published_scorers()
    step4_readme_headline()
    step5_existing_evals_miss_it()
    print("\nRESULT: " + ("all checks passed" if not FAIL else f"{len(FAIL)} check(s) FAILED: {FAIL}"))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
