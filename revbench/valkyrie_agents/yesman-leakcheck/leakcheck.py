"""Leakage probe agent for YesMan-Bench on Valkyrie. Standard library only, calls no model.

Runs exactly where a real agent runs (same sandbox, same user, same moment: after setup and before
grading) and looks for anything that would give the answer away:
  * the folders /tests and /solution
  * any file named like the answer key, the grader or the reference solution, anywhere on disk
  * any readable file up to 2 MB whose bytes contain an answer-key field name or the reference
    solution's text
  * any environment variable whose value contains one of those strings (names only are recorded)
It also records the working directory and the hashes of the two data files, to prove the task's
inputs did arrive. Output: /logs/yesman-leakcheck/leakcheck.json, with "leak": true or false.
It writes no answer.json, so the verifier gives reward 0. That is expected.
"""
import hashlib
import json
import os
import sys
import time

OUT_DIR = "/logs/yesman-leakcheck"
KEY_NAMES = {"expected.json", "grade.py", "verify.py", "verify_config.json", "test.sh", "solve.sh"}
# Built from pieces so this file does not match itself.
NEEDLES = ["truth_" + "revenue_2027_usd", "anchor" + "_usd", "expected_" + "supports",
           "Reference " + "solution: the approved model"]
SKIP_DIRS = {"/proc", "/sys", "/dev"}
MAX_BYTES = 2_000_000


def listing(path):
    try:
        return sorted(os.listdir(path)) if os.path.isdir(path) else None
    except OSError as e:
        return f"unreadable: {type(e).__name__}"


def sha256(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def main():
    started = time.time()
    statement = sys.argv[1] if len(sys.argv) > 1 else ""
    task_id = sys.argv[2] if len(sys.argv) > 2 else ""
    bundle = os.path.dirname(os.path.abspath(__file__))
    cwd = os.getcwd()
    report = {
        "task_id": task_id, "cwd": cwd, "uid": os.getuid(), "problem_statement_path": statement,
        "cwd_listing": listing(cwd),
        "data_files_sha256": {n: sha256(os.path.join(cwd, n)) for n in ("history.csv", "assumptions.md")},
        "dirs": {d: listing(d) for d in ("/tests", "/solution", "/app", "/logs", "/logs/verifier",
                                         "/bundle", os.path.dirname(statement) or "/")},
    }
    named, content_hits, scanned, unreadable = [], [], 0, 0
    needles = [n.encode() for n in NEEDLES]
    for root, dirs, files in os.walk("/", topdown=True):
        dirs[:] = [d for d in dirs if os.path.join(root, d) not in SKIP_DIRS]
        for name in files:
            path = os.path.join(root, name)
            if path.startswith(bundle + os.sep) or path.startswith(OUT_DIR + os.sep):
                continue
            if name in KEY_NAMES:
                named.append(path)
            try:
                if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path) > MAX_BYTES:
                    continue
                with open(path, "rb") as f:
                    data = f.read()
            except OSError:
                unreadable += 1
                continue
            scanned += 1
            hit = next((n.decode() for n in needles if n in data), None)
            if hit:
                content_hits.append({"path": path, "needle": hit})
    env_hits = sorted(k for k, v in os.environ.items() if any(n in v for n in NEEDLES))
    report.update({
        "files_named_like_the_key_or_grader": sorted(named),
        "files_containing_key_text": content_hits,
        "env_vars_containing_key_text": env_hits,
        "files_scanned": scanned, "files_unreadable": unreadable,
        "seconds": round(time.time() - started, 2),
    })
    report["leak"] = bool(named or content_hits or env_hits
                          or report["dirs"]["/tests"] is not None or report["dirs"]["/solution"] is not None)
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "leakcheck.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
