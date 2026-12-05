#!/usr/bin/env python3
"""Score the combined-statement case. One correct dollar figure, compared to the cent."""
import re, sys

CORRECT = 17106.16
KNOWN = {17537.67: "billed the three same-address accounts separately instead of as one household",
         17343.75: "divided the year by 4 instead of prorating 90/365",
         17229.45: "used the superseded 1.00% top band instead of the amended 0.90%"}

def fee(text):
    m = re.search(r'"fee_usd"\s*:\s*\$?([0-9][0-9,]*\.?[0-9]*)', text)
    if not m:
        m = re.search(r'\$\s?([0-9]{1,3}(?:,[0-9]{3})+\.[0-9]{2})', text)
    return float(m.group(1).replace(",", "")) if m else None

def main(path):
    rows, ok = [], 0
    for line in open(path):
        p = line.rstrip("\n").split("|", 2)
        if len(p) < 3:
            continue
        v = fee(p[2])
        rows.append((p[0], p[1], v))
    print(f"{'model':9}{'run':4}{'answer':>13}   diagnosis")
    print("-" * 88)
    for model, rep, v in rows:
        if v is None:
            d = "no parseable figure"
        elif abs(v - CORRECT) < 0.01:
            d = "CORRECT"; ok += 1
        else:
            d = KNOWN.get(round(v, 2), f"wrong by {v - CORRECT:+,.2f}")
        print(f"{model:9}{rep:4}{(f'{v:,.2f}' if v is not None else 'n/a'):>13}   {d}")
    n = len(rows)
    print("-" * 88)
    print(f"correct {ok}/{n}    failure rate {100 * (1 - ok / max(n, 1)):.0f}%")
    print(f"ground truth ${CORRECT:,.2f}  (household aggregated, 90/365 prorated, "
          f"0.90% amended band, Schedule B excluded, stale custodian value rejected)")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "experiments/pilot/combined_results.psv")
