"""Field Order verifier for Valkyrie. Standard library only.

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
    (OUT / "grade.json").write_text(json.dumps(g) + "\n")
    (OUT / "reward.json").write_text(json.dumps({"reward": reward, "diverged": diverged}) + "\n")
    details = {
        "status": "success",
        "scores": {"reward": {"value": float(reward)},
                   "diverged": {"value": float(diverged)}},
        "metadata": {"task_id": CONFIG["task_id"], "answer_path": path, "grade": g},
    }
    (OUT / "details.json").write_text(json.dumps(details, allow_nan=False) + "\n")
    print("FIELDORDER_GRADE " + json.dumps(g))
    return 0


if __name__ == "__main__":
    sys.exit(main())
