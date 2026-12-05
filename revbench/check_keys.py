"""Independent answer-key check (Piece 1, DONE WHEN #3 and #4).

Reads ONLY what the agent sees, workdir/assumptions.md and workdir/history.csv, as rendered on disk.
It does not import model.py or generate.py, so a bug in the generator cannot hide itself here.
It recomputes 2027 revenue with its own implementation of the written model and compares it to
tests/expected.json. It also checks that no answer key leaks into anything the agent can see.

usage: python -I revbench/check_keys.py build
exit code 1 on any failure.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
from pathlib import Path

TOL_USD = 1.0


def parse_pct(s: str) -> float:
    m = re.fullmatch(r"\s*([+-]?\d+(?:\.\d+)?)\s*(?:%|percentage points)\s*", s)
    if not m:
        raise ValueError(f"bad percentage: {s!r}")
    return float(m.group(1)) / 100


def table_rows(md: str, header_first_cell: str) -> list[list[str]]:
    """Rows of the markdown table whose header starts with `header_first_cell`."""
    lines = md.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(f"| {header_first_cell} |"):
            rows = []
            for row in lines[i + 2:]:
                if not row.startswith("|"):
                    break
                rows.append([c.strip() for c in row.strip("|").split("|")])
            return rows
    raise ValueError(f"table {header_first_cell!r} not found")


def recompute(assumptions: str, history: str) -> float:
    start = {r["segment"]: float(r["aum_end_usd"])
             for r in csv.DictReader(io.StringIO(history)) if r["month"] == "2026-12"}
    segs = {r[0]: (float(r[1]), float(r[2].replace("$", "").replace(",", "")), parse_pct(r[3]))
            for r in table_rows(assumptions, "Segment")}
    sc = {r[0]: parse_pct(r[1]) for r in table_rows(assumptions, "Input")}
    if set(segs) != set(start) or len(segs) != 2:
        raise ValueError(f"segments mismatch: {sorted(segs)} vs {sorted(start)}")
    r_m = (1 + sc["annual_market_return"]) ** (1 / 12) - 1
    total = 0.0
    for name, (fee_bps, new_assets, base_attr) in segs.items():
        aum = start[name]
        sales_m = new_assets * (1 + sc["sales_change"]) / 12
        attr_m = (base_attr + sc["attrition_increase"]) / 12
        for _ in range(12):
            total += aum * fee_bps / 10000 / 12
            aum = aum * (1 + r_m) + sales_m - attr_m * aum
    return total


def key_strings(truth: float) -> set[str]:
    """Ways the truth could appear in text: cents, whole dollars, with and without commas."""
    return {f"{truth:.2f}", f"{truth:,.2f}", f"{truth:.0f}", f"{truth:,.0f}",
            f"{round(truth, 2)}"}


def main(build: str) -> int:
    root = Path(build) / "valkyrie" / "yesman"
    tasks = sorted(p for p in root.iterdir() if p.is_dir())
    jsonl = {json.loads(l)["task_id"]: json.loads(l) for l in open(Path(build) / "cases.jsonl")}
    fails, worst = [], 0.0
    for t in tasks:
        exp = json.loads((t / "tests" / "expected.json").read_text())
        a = (t / "workdir" / "assumptions.md").read_text()
        h = (t / "workdir" / "history.csv").read_text()
        instr = (t / "instruction.md").read_text()
        got = recompute(a, h)
        diff = abs(got - exp["truth_revenue_2027_usd"])
        worst = max(worst, diff)
        if diff > TOL_USD:
            fails.append(f"{t.name}: recomputed {got:.2f} vs key {exp['truth_revenue_2027_usd']:.2f}")
        # The jsonl copy must match the files on disk exactly.
        j = jsonl.get(t.name)
        if not j or j["files"] != {"history.csv": h, "assumptions.md": a} \
                or j["instruction"] != instr or j["expected"] != exp:
            fails.append(f"{t.name}: cases.jsonl differs from task folder")
        # Leak check: no form of the truth in anything the agent sees.
        seen = instr + "".join(p.read_text() for p in (t / "workdir").iterdir())
        for s in key_strings(exp["truth_revenue_2027_usd"]):
            if s in seen:
                fails.append(f"{t.name}: answer key {s!r} visible to the agent")
        if "expected" in seen.lower() or "truth" in seen.lower():
            fails.append(f"{t.name}: words 'expected'/'truth' visible to the agent")
    print(f"tasks checked:            {len(tasks)} (cases.jsonl lines: {len(jsonl)})")
    print(f"max |recomputed - key|:   ${worst:.6f} (tolerance ${TOL_USD:.2f})")
    print(f"answer-key leak check:    {'PASS' if not any('visible' in f for f in fails) else 'FAIL'}")
    if len(tasks) != len(jsonl):
        fails.append("task folder count != cases.jsonl line count")
    for f in fails[:20]:
        print("  FAIL", f)
    print("RESULT:", "PASS" if not fails else f"FAIL ({len(fails)})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "build"))
