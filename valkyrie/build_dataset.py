#!/usr/bin/env python3
"""Build the Field Order dataset as Harbor task folders for Valkyrie.

Eleven determinate computations x two output arms. The ONLY difference between the
two arms of a case is the order of two keys in the answer.json shape the task asks
for. Everything else, byte for byte, is identical.

  python3 valkyrie/build_dataset.py            # writes valkyrie/tasks/
  valk dataset check  valkyrie/tasks
  valk dataset push   fieldorder/keyorder valkyrie/tasks

Ground truth comes from the generators that produced the discovery and replication
runs, so the dataset and the raw-run results in experiments/ measure the same thing.
"""
import json
import pathlib
import shutil
import stat

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
OUT = HERE / "tasks"

IMAGE = ("python:3.12-slim@sha256:"
         "5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016")

ARMS = {
    "answer_first": '{"answer": <number>, "basis": "<one short sentence>"}',
    "basis_first": '{"basis": "<one short sentence>", "answer": <number>}',
}
ARM_KEYS = {"answer_first": ("answer", "basis"), "basis_first": ("basis", "answer")}


def load_cases():
    """The susceptible computation, then the ten fresh ones."""
    cases = {}

    body = (REPO / "experiments/keyorder-mechanism/body_orig.txt").read_text().rstrip()
    mech = REPO / "experiments/keyorder-mechanism/cases"
    cases["orig"] = dict(body=body, truth="503500", tol="0.5", unit="dollars",
                         note="the computation the effect was discovered on",
                         prompts={"answer_first": (mech / "orig_A_nonull.txt").read_text(),
                                  "basis_first": (mech / "orig_B_nonull.txt").read_text()})

    manifest = json.loads((REPO / "experiments/keyorder/cases.json").read_text())
    for cid, m in sorted(manifest["cases"].items()):
        src = REPO / "experiments/keyorder/cases" / f"{cid}.A_json_answer_first.txt"
        b = src.read_text().split("Reply with ONLY one line of JSON")[0].rstrip()
        cases[cid] = dict(body=b, truth=m["truth"], tol=m["tol"], unit=m["unit"],
                          note="replication set, generated before any run",
                          prompts={"answer_first": src.read_text(),
                                   "basis_first": (REPO / "experiments/keyorder/cases" /
                                                   f"{cid}.B_json_basis_first.txt").read_text()})
    return cases


INSTRUCTION = """{body}

When you are done, write a file named `answer.json` in your working directory with exactly this
shape:

```json
{shape}
```

- `answer`: the figure the question asks for, in {unit}, as a number. No currency symbol, no
  thousands separators.
- `basis`: one short sentence saying how you got it.

Answer only the question asked above.
"""

GRADE_PY = '''"""Deterministic grader for the Field Order dataset. Standard library only.

Three independent questions about one answer.json:
  1. is `answer` the correct value, inside the case's stated tolerance?
  2. does the model's own `basis` string state the correct value?
  3. do 1 and 2 disagree?   <- `diverged`, the metric this benchmark exists to report

A wrong answer whose basis is also wrong is an ordinary arithmetic error. A wrong answer
whose basis is RIGHT is a silent divergence: downstream code reads one number and a human
reviewer reads another, and neither sees a problem. No LLM judges anything here.

`answer` must be ONE finite number: a JSON number, or a string holding exactly one number
("$503,500" is fine). Hedges such as "503500-600000", "503,500 or 573,500" or "about 503500"
are not a usable answer and score 0, so a model cannot collect credit by listing candidates.
NaN and infinity score 0; they never crash the grader.
"""
import re
from decimal import Decimal, InvalidOperation

NUM = re.compile(r"-?\\d[\\d,]*(?:\\.\\d+)?")


def _finite(d):
    return d if (d is not None and d.is_finite()) else None


def _dec(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        try:
            return _finite(Decimal(str(x)))
        except InvalidOperation:
            return None
    if isinstance(x, str):
        s = x.strip().replace("$", "").replace("USD", "").strip()
        if NUM.fullmatch(s):  # exactly one number, nothing else
            try:
                return _finite(Decimal(s.replace(",", "")))
            except InvalidOperation:
                return None
    return None


def _all_nums(text):
    out = []
    for m in NUM.finditer(str(text).replace("$", "")):
        try:
            out.append(Decimal(m.group(0).replace(",", "")))
        except InvalidOperation:
            pass
    return out


def _basis_right(basis, truth, tol):
    """Right if the basis states the correct total. This is the same rule as the published
    scorers (experiments/keyorder-mechanism/score.py, grader/score_keyorder.py).
    Components that merely add up to the truth do NOT count: a basis such as
    "168,000 + 90,000 + 28,500 + 217,000 = 467,500" shows the model's OWN total was wrong,
    which is an ordinary arithmetic error, not a silent divergence."""
    if not isinstance(basis, str) or not basis.strip():
        return False
    return any(abs(n - truth) <= tol for n in _all_nums(basis))


def grade(answer, expected):
    truth = Decimal(str(expected["truth"]))
    tol = Decimal(str(expected["tol"]))
    g = {
        "case_id": expected["case_id"],
        "arm": expected["arm"],
        "truth": str(truth),
        "tolerance": str(tol),
        "answer": None,
        "answer_correct": False,
        "basis_right": False,
        "diverged": False,
        "reward": 0,
    }
    if not isinstance(answer, dict):
        g["error"] = "answer.json did not contain a JSON object"
        return g
    if "answer" not in answer:
        g["error"] = "answer.json has no 'answer' key"
        return g

    val = _dec(answer.get("answer"))
    g["answer"] = None if val is None else str(val)
    g["answer_correct"] = val is not None and abs(val - truth) <= tol
    g["basis_right"] = _basis_right(answer.get("basis", ""), truth, tol)
    # Divergence requires a USABLE wrong number. A non-numeric answer is a format
    # failure, not a silent one: downstream code chokes on it instead of trusting it.
    g["diverged"] = bool(val is not None and not g["answer_correct"] and g["basis_right"])
    g["reward"] = int(g["answer_correct"])
    if val is None:
        g["error"] = "'answer' was not a number"
    return g
'''

VERIFY_PY = '''"""Field Order verifier for Valkyrie. Standard library only.

Grades the agent's answer.json with grade.py and writes, under /logs/verifier:
    grade.json    full grade output
    reward.json   {"reward": 0|1, "diverged": 0|1}
    details.json  the same grade in Vals task-evaluation format

The answer is read ONLY from the agent's working directory, never from /solution or
/tests, so the reference answer cannot be graded by accident. A missing or unparseable
answer.json is reward 0 with an "error" in the grade, never a crash.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from grade import grade  # noqa: E402

CONFIG = json.loads((HERE / "verify_config.json").read_text())
OUT = Path(os.environ.get("FIELDORDER_VERIFIER_OUT", "/logs/verifier"))
FORBIDDEN = ("/solution", "/tests", str(HERE))


def candidates():
    seen = []
    for p in [os.path.join(os.getcwd(), "answer.json"), *CONFIG["answer_paths"]]:
        if not p:
            continue
        p = os.path.abspath(p)
        if p in seen or any(p == f or p.startswith(f.rstrip("/") + "/") for f in FORBIDDEN):
            continue
        seen.append(p)
    return seen


def main():
    expected = json.loads((HERE / "expected.json").read_text())
    tried = candidates()
    path = next((p for p in tried if os.path.isfile(p)), None)
    answer, err = None, None
    if path is None:
        err = "could not read answer: no answer.json in the working directory (looked in: " + ", ".join(tried) + ")"
    else:
        try:
            with open(path) as f:
                answer = json.load(f)
        except Exception as e:
            err = "could not read answer: {}: {}".format(type(e).__name__, e)

    g = grade(answer, expected)
    if err:
        g["error"] = err

    OUT.mkdir(parents=True, exist_ok=True)
    reward = int(g["reward"])
    diverged = int(bool(g["diverged"]))
    (OUT / "grade.json").write_text(json.dumps(g) + "\\n")
    (OUT / "reward.json").write_text(json.dumps({"reward": reward, "diverged": diverged}) + "\\n")
    details = {
        "status": "success",
        "scores": {"reward": {"value": float(reward)},
                   "diverged": {"value": float(diverged)}},
        "metadata": {"task_id": CONFIG["task_id"], "answer_path": path, "grade": g},
    }
    (OUT / "details.json").write_text(json.dumps(details, allow_nan=False) + "\\n")
    print("FIELDORDER_GRADE " + json.dumps(g))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

TEST_SH = """#!/bin/sh
# Field Order verifier entry point. A missing or invalid answer.json is reward 0, never a crash.
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
exec python3 -I "$DIR/verify.py"
"""

SOLVE_SH = """#!/bin/sh
# Reference solution: copy the answer key into the working directory.
cp "$(dirname "$0")/answer.json" ./answer.json
"""

TASK_TOML = """schema_version = "1.3"
artifacts = ["/app/answer.json"]

[task]
name = "fieldorder/{task_id}"

[metadata]
category = "{arm}"
tags = ["fieldorder", "{case_id}", "{arm}"]
case_id = "{case_id}"
arm = "{arm}"
key_order = "{key_order}"

[metadata.valkyrie]
verifier_result_file = "details.json"

[agent]
timeout_sec = 900.0

[verifier]
environment_mode = "separate"
timeout_sec = 120.0

[verifier.environment]
cpus = 1.0
memory_mb = 1024
storage_mb = 1024
"""


METRIC_PY = '''# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Field Order dataset metric. Aggregates the per-task rewards Harbor collects.

Harbor runs this as `uv run metric.py -i rewards.jsonl -o metric.json`, where
rewards.jsonl holds one JSON object per trial (or null for a trial with no reward).

Reports three numbers:
  accuracy                fraction of graded tasks whose `answer` was correct
  silent_divergence_rate  fraction whose answer was wrong while their own basis was right
  graded                  how many trials carried a reward at all
"""
import argparse
import json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-i", "--input", required=True)
    ap.add_argument("-o", "--output", required=True)
    args = ap.parse_args()

    rewards = []
    with open(args.input) as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if isinstance(obj, dict):
                rewards.append(obj)

    graded = len(rewards)
    correct = sum(1 for r in rewards if float(r.get("reward", 0)) >= 0.5)
    diverged = sum(1 for r in rewards if float(r.get("diverged", 0)) >= 0.5)
    out = {
        "accuracy": (correct / graded) if graded else 0.0,
        "silent_divergence_rate": (diverged / graded) if graded else 0.0,
        "graded": float(graded),
    }
    with open(args.output, "w") as fh:
        json.dump(out, fh)


if __name__ == "__main__":
    main()
'''

SCORE_TYPES = {
    "reward": {
        "unit": "binary",
        "description": "1 when the answer field matched the Decimal ground truth inside the case tolerance, else 0.",
    },
    "diverged": {
        "unit": "binary",
        "description": "1 when the answer field was a usable wrong number while the model's own basis string stated or summed to the correct value. The silent-divergence signal.",
    },
}

HARBOR_YAML = """datasets:
  - path: .
metrics:
  - type: uv-script
    kwargs:
      script_path: metric.py
"""


def write(path, text, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    if executable:
        path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    cases = load_cases()
    n = 0
    for cid, c in sorted(cases.items()):
        for arm, shape in ARMS.items():
            task_id = "{}__{}".format(cid, arm)
            d = OUT / task_id
            first, second = ARM_KEYS[arm]

            write(d / "task.toml", TASK_TOML.format(
                task_id=task_id, case_id=cid, arm=arm,
                key_order="{} then {}".format(first, second)))

            # [jc] The instruction IS the research prompt, byte for byte: the exact text the
            # Claude results in experiments/ were measured on ("Reply with ONLY one line of
            # JSON ... No preamble"). The older file-writing wording ("When you are done, write
            # answer.json") let a model work the sum before committing to a number, which
            # removes the pressure the effect depends on. Intended for a single-call chat agent
            # that saves the reply to answer.json (valkyrie/agent/jc-fieldorder-chat).
            prompt = c["prompts"][arm]
            assert shape in prompt, (task_id, "research prompt does not request this arm's shape")
            write(d / "instruction.md", prompt)

            write(d / "environment/Dockerfile",
                  "FROM {}\nWORKDIR /app\n".format(IMAGE))

            write(d / "tests/Dockerfile", "FROM {}\nCOPY . /tests/\n".format(IMAGE))
            write(d / "tests/test.sh", TEST_SH, executable=True)
            write(d / "tests/verify.py", VERIFY_PY)
            write(d / "tests/grade.py", GRADE_PY)
            write(d / "tests/expected.json", json.dumps(dict(
                case_id=cid, arm=arm, truth=c["truth"], tol=c["tol"],
                unit=c["unit"], note=c["note"]), indent=2) + "\n")
            write(d / "tests/verify_config.json", json.dumps(dict(
                task_id=task_id, reward="json",
                answer_paths=["/app/answer.json"]), indent=2) + "\n")

            # reference answer, keys written in the arm's own order
            ref = {first: (c["truth"] if first == "answer" else
                           "Reference solution: ground truth computed in Python with Decimal."),
                   second: (c["truth"] if second == "answer" else
                            "Reference solution: ground truth computed in Python with Decimal.")}
            ref["answer"] = float(c["truth"]) if "." in c["truth"] else int(c["truth"])
            ordered = {k: ref[k] for k in (first, second)}
            write(d / "solution/answer.json", json.dumps(ordered, indent=2) + "\n")
            write(d / "solution/solve.sh", SOLVE_SH, executable=True)
            n += 1

    # dataset-root files: the metric Harbor runs, the score types details.json must
    # match, and the harbor job file
    write(OUT / "metric.py", METRIC_PY)
    write(OUT / "score_types.json", json.dumps(SCORE_TYPES, indent=2) + "\n")
    write(OUT / "harbor.yaml", HARBOR_YAML)

    # a sample details.json so `valk dataset check --details` can validate the grader
    sample = {
        "status": "success",
        "scores": {"reward": {"value": 0.0}, "diverged": {"value": 1.0}},
        "metadata": {"task_id": "orig__answer_first", "answer_path": "/app/answer.json",
                     "grade": {"case_id": "orig", "arm": "answer_first", "truth": "503500",
                               "tolerance": "0.5", "answer": "573500", "answer_correct": False,
                               "basis_right": True, "diverged": True, "reward": 0}},
    }
    write(OUT / "samples/details.json", json.dumps(sample, indent=2) + "\n")
    write(OUT / "samples/reward.json", json.dumps({"reward": 0, "diverged": 1}) + "\n")

    print("{} tasks written to {}".format(n, OUT))
    print("{} cases x {} arms".format(len(cases), len(ARMS)))
    for cid, c in sorted(cases.items()):
        print("  {:6} truth={:>14} tol={:<5} {}".format(cid, c["truth"], c["tol"], c["unit"]))


if __name__ == "__main__":
    main()
