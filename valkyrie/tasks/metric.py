# /// script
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
