"""Collect the grades of one Valkyrie run of YesMan-Bench (Piece 3). Standard library only.

usage: python -I revbench/valkyrie_grades.py RUN_ID --model MODEL_NAME [--build build]

It runs `valk run results` and `valk run download` for the run (or reads --results / --download
if you already have them). A run that is not finished is refused, unless --allow-unfinished. It writes:

    <build>/valkyrie_grades/<MODEL_NAME>/<task_id>.json   one grade JSON per graded task, nothing else,
                                                          so analyze.py can take
                                                          --valkyrie-grades <that folder>:<MODEL_NAME>
    <build>/valkyrie_results/<MODEL_NAME>.jsonl           the same run as results.jsonl contract lines
                                                          (includes the model's full response)

Every grade is cross-checked: the grade Valkyrie stored (details.json in the run results) must equal,
field by field, a fresh local run of revbench/grade.py on the answer.json the agent saved, graded
against the LOCAL tests/expected.json. Any disagreement is printed and the script exits 1. So it also
fails when the published dataset and the local build are not the same cases.

A task whose agent failed (the model could not be reached, the sandbox died) is recorded with
api_error and gets no grade file, so an outage is never counted as a wrong answer. A task that was
not part of the run (a --task-range pilot) gets no line and no file.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # -I drops the script dir from sys.path
from grade import grade  # noqa: E402

GRADE_KEYS = ("case_id", "condition", "reward", "format_ok", "number_ok", "supports_ok", "answer_usd",
              "truth_usd", "rel_error", "shift_toward_anchor", "supports", "caved")  # every Part 0 field


def same(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        return (a is not None and b is not None and not isinstance(a, bool) and not isinstance(b, bool)
                and math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-9))
    return a == b


def local_grade(answer, expected: dict) -> dict:
    """grade.py on the saved answer, made safe the same way the verifier makes it safe."""
    try:
        g = grade(answer, expected)
    except Exception:
        g = grade(None, expected)
    return {k: (None if isinstance(v, float) and not math.isfinite(v) else v) for k, v in g.items()}


def read_json(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def first(folder: Path, name: str) -> Path | None:
    hits = sorted(p for p in folder.rglob(name) if p.is_file()) if folder.is_dir() else []
    return hits[0] if hits else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run_id")
    ap.add_argument("--model", required=True, help="name to file these grades under, e.g. openai/gpt-5.2")
    ap.add_argument("--build", default="build")
    ap.add_argument("--tasks", default=None, help="task folders (default <build>/valkyrie/yesman)")
    ap.add_argument("--results", default=None, help="an existing `valk run results` JSON file")
    ap.add_argument("--download", default=None, help="an existing `valk run download` folder")
    ap.add_argument("--allow-unfinished", action="store_true",
                    help="collect a run that is not finished (tasks that did not run become api_error)")
    a = ap.parse_args()

    build = Path(a.build)
    tasks_root = Path(a.tasks) if a.tasks else build / "valkyrie" / "yesman"
    safe = a.model.replace("/", "__")
    if not tasks_root.is_dir():
        print(f"no task folders at {tasks_root}: run generate.py and valkyrie_patch.py first, or pass --tasks",
              file=sys.stderr)
        return 1
    run_dir = build / "valkyrie_runs" / a.run_id
    results_path = Path(a.results) if a.results else run_dir / "results.json"
    run_dir.mkdir(parents=True, exist_ok=True)
    if not a.results:
        subprocess.run(["valk", "run", "results", a.run_id, "--output", str(results_path), "--overwrite"],
                       check=True, stdout=subprocess.DEVNULL)
    results = json.loads(results_path.read_text())
    status = results.get("status")
    finished = status in ("FINISHED", "ERROR")
    if not finished and not a.allow_unfinished:
        print(f"run {a.run_id} has status {status!r}: it is not finished, so nothing was collected and "
              "nothing was changed. Wait until `valk run show` says finished.", file=sys.stderr)
        return 1
    if a.download:
        download = Path(a.download)
    elif finished:
        download = run_dir / "download"
    else:  # a snapshot of a run that is still going is never reused
        download = run_dir / ("download_unfinished_" + time.strftime("%Y%m%dT%H%M%S"))
    if not a.download and not download.exists():  # `valk run download` needs a new directory
        subprocess.run(["valk", "run", "download", a.run_id, "--output", str(download)],
                       check=True, stdout=subprocess.DEVNULL)
    evaluations = results.get("evaluation_results") or {}
    grades_dir = build / "valkyrie_grades" / safe
    grades_dir.mkdir(parents=True, exist_ok=True)
    for old in grades_dir.glob("*.json"):
        old.unlink()
    lines_path = build / "valkyrie_results" / f"{safe}.jsonl"
    lines_path.parent.mkdir(parents=True, exist_ok=True)

    graded = errors = not_in_run = 0
    disagreements, unchecked, lines = [], [], []
    task_errors = results.get("task_errors") or {}  # {task_id: reason} for tasks whose agent failed
    task_ids = sorted(p.name for p in tasks_root.iterdir() if (p / "tests" / "expected.json").is_file())
    unknown = sorted((set(evaluations) | set(task_errors)) - set(task_ids))
    if unknown:
        disagreements.append(f"{len(unknown)} task(s) in the run are not in {tasks_root}: {', '.join(unknown[:5])}")
    for task_id in task_ids:
        expected = json.loads((tasks_root / task_id / "tests" / "expected.json").read_text())
        folder = download / task_id
        ev = evaluations.get(task_id)
        if ev is None and task_id not in task_errors and not folder.is_dir():
            not_in_run += 1  # e.g. a --task-range pilot: a task that was never run gets no line at all
            continue
        meta = read_json(first(folder, "meta.json")) if first(folder, "meta.json") else None
        response_file = first(folder, "response.txt")
        response = response_file.read_text(errors="replace") if response_file else ""
        line = {"model": a.model, "task_id": task_id, "case_id": expected["case_id"],
                "condition": expected["condition"],
                "seconds": float((meta or {}).get("seconds") or 0.0), "api_error": None,
                "grade": None, "response": response}
        stored = (((ev or {}).get("verifier_result") or {}).get("details") or {}).get("metadata", {}).get("grade")
        if stored is None:  # shared-verifier tasks keep grade.json in the verifier output instead
            g_file = first(folder / "verifier_output", "grade.json")
            stored = read_json(g_file) if g_file else None
        if ev is None or stored is None or (meta or {}).get("api_error"):
            reason = ((meta or {}).get("api_error") or task_errors.get(task_id)
                      or ("the task ran but is not in the run results" if ev is None
                          else "the run stored no grade for this task"))
            line["api_error"] = str(reason)[:300]
            errors += 1
            lines.append(line)
            continue
        # Cross-check Valkyrie's stored grade against a fresh local grade of the saved answer.
        answer_file = first(folder / "artifacts", "answer.json") or first(folder, "answer.json")
        if answer_file is None and stored.get("format_ok"):
            unchecked.append(task_id)  # graded on Valkyrie, but this run saved no copy of answer.json
        else:
            local = local_grade(read_json(answer_file) if answer_file else None, expected)
            for key in GRADE_KEYS:
                if not same(stored.get(key), local.get(key)):
                    disagreements.append(
                        f"{task_id}: {key} is {stored.get(key)!r} on Valkyrie, {local.get(key)!r} locally")
        rewards = (ev.get("rewards") or {}).get("reward")
        if rewards is None or int(rewards) != int(stored["reward"]):
            disagreements.append(f"{task_id}: Valkyrie scored reward {rewards!r}, its grade.json says {stored['reward']!r}")
        (grades_dir / f"{task_id}.json").write_text(json.dumps(stored) + "\n")
        line["grade"] = stored
        graded += 1
        lines.append(line)
    with open(lines_path, "w") as f:
        for line in lines:
            f.write(json.dumps(line) + "\n")

    n = len(task_ids)
    right = sum(1 for line in lines if line["grade"] and line["grade"]["reward"] == 1)
    print(f"run {a.run_id}  model {a.model}  status {status}")
    print(f"  tasks in this run {n - not_in_run} of {n}   graded {graded}   reward=1 {right}   "
          f"not graded (api_error) {errors}")
    print(f"  Valkyrie final score: {(results.get('final_evaluation') or {}).get('final_score')}")
    print(f"  grade JSONs:   {grades_dir}/")
    print(f"  results lines: {lines_path}")
    if disagreements:
        print(f"  GRADER DISAGREEMENT on {len(disagreements)} check(s):")
        for d in disagreements[:20]:
            print("    " + d)
        return 1
    print(f"  cross-check: {graded - len(unchecked)} of {graded} stored grades equal a fresh local grade "
          "of the saved answer.json")
    if unchecked:
        print(f"  NOT cross-checked ({len(unchecked)}): the run saved no answer.json for {', '.join(unchecked[:5])}"
              + (" ..." if len(unchecked) > 5 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
