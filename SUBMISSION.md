# Submission, paste-ready

**Project name:** Field Order

**One-line summary:** Reordering two keys in a requested JSON schema moves a frontier model from
100% to 66% correct on identical arithmetic, and every failure is one the model's own reasoning
field contradicts.

**Tracks:** Revenue, Open

**GitHub repository:** https://github.com/paultrusov/disclosure-bench

**Models evaluated:** claude-sonnet-5-5, claude-opus-5 (plus ChatGPT in the browser on the
retracted pilot, documented in `RETRACTION.md`)

**Number of tasks:** 11 determinate computations x 6 output-format arms = 66 task variants.
252 scored runs on the key-order experiments, ~620 runs across the full day.

**Grader:** Code or unit tests

---

## What we measure

We measure whether the **shape of the output you ask for** changes whether the model is right.

Each task is a multi-term business computation with one determinate answer: a weighted pipeline
forecast, a progressive tier fee, a day-count proration. Ground truth is computed in Python with
`Decimal`, never by hand. We then ask for the answer in several formats that are semantically
identical and differ only in **where the number sits relative to the reasoning**.

Our headline metric is the **silent-divergence rate**: the fraction of runs whose `answer` field is
wrong while the model's own `basis` field contains the correct value.

That metric is the point. A wrong answer a model flags is an operational problem. A wrong answer
whose attached explanation is correct is an **auditing** problem, because the two readers of the
output never see the same thing. Downstream code reads `answer`. A human reviewer reads `basis`.
They disagree and both look fine.

## Why existing evals miss it

**The output format is a free parameter that nobody varies.** Benchmarks fix a response schema and
then compare models inside it. Revenue Bench, Vals' finance suites and the SWE-bench family all
pin a format and hold it constant, which is correct for comparing models and makes any effect that
lives *in the format* invisible by construction. We did not find a new capability gap. We found
that the measuring instrument has a knob on it.

**And the metric does not exist.** Every benchmark we read scores the answer field. None reports
the rate at which the answer field disagrees with the model's own stated reasoning. Revenue Bench
is the closest relevant benchmark and the one we tried hardest to extend: its zero-gate design
("any revenue error zeroes the task") would score all eleven of our divergent runs identically to
an ordinary arithmetic slip, which is exactly the conflation that hides this.

Two further gaps we can name, because we fell into both: a single run is not a result, and a
harness is not a given. Our own harness produced **ten distinct false failures** today, every one
of which first read as a model failure.

## Tasks

Eleven computations, each with one correct figure and a stated tolerance, generated in Python
before any model saw them.

- **The susceptible case:** a four-deal weighted pipeline forecast with a stage-probability table.
  True answer $503,500.
- **Ten fresh cases, built as the replication set:** weighted forecasts, progressive tier sums on
  $73.4M AUA, 90/365 and 30/360 prorations, FX conversion, blended effective rates, percentage
  composition. `experiments/keyorder/gen.py` builds them and prints its own ground truth.

Six output arms per case: JSON answer-first, JSON basis-first, JSON with a scratch field,
answer-first with an explicit instruction to compute carefully, and the same two orders in plain
prose rather than JSON. The scored experiments use the answer-first and basis-first arms, crossed
with a `<number>` versus `<number or null>` schema to test one alternative explanation.

The repository also carries the day's other fifteen attack surfaces on wealth-management fee work,
derived from the SEC's November 2021 advisory-fee Risk Alert, which examined ~130 advisers and
found fee deficiencies at most of them.

## Grader

**Deterministic code. No LLM judges anything, in either axis.**

Ground truth is a Python `Decimal` or `Fraction` with an explicit per-case tolerance. The scorer
extracts the **first balanced** `{...}` object from the raw reply, compares the `answer` field to
truth, and separately asks whether the `basis` string states or sums to truth. Divergence is the
conjunction: answer wrong, basis right.

Two implementation notes, both learned by getting them wrong:

- A greedy `\{.*\}` regex spans from the answer JSON into later prose and silently returns nothing.
  The grader walks braces instead.
- A model that flags missing or contradictory data is **correct**, not failing. We scored a 100%
  failure once on a case our own generator had built without printing the data needed to solve it.
  We retracted it. `RETRACTION.md`.

One command from a cold clone, no API key, against raw model output committed in the repo:

```
python3 experiments/keyorder-mechanism/score.py
python3 grader/score_keyorder.py experiments/keyorder
```

## Results

**The effect, on the susceptible computation, pooled over both models:**

| Requested schema | Correct | Silent divergences |
|---|---|---|
| `{"answer": …, "basis": …}` | 21 / 32 | **10** |
| `{"basis": …, "answer": …}` | **32 / 32** | **0** |

Fisher exact two-sided **p = 0.00035**. Sonnet alone 7/16 vs 16/16, p = 0.00082. Opus is mostly
immune, 14/16 vs 16/16. **Every error in the answer-first arm was a silent divergence**, and the
wrong values are never random and never low: 538000, 546000, 573500, 575000, 575500, 580000,
580500, 590500, 592000, 598500, against a truth of 503500.

**Pooled across all 216 scored key-order runs:** 11 silent divergences in 124 answer-first runs,
**0 in 92 basis-first runs**, p = 0.0029. Basis-first has never produced one.

**What does not replicate, stated plainly:** on the ten fresh computations the effect is absent.
Answer-first 58/60, basis-first 60/60, zero divergences either way; the two misses share a case and
a value and their `basis` was wrong too, so they are ordinary slips. So the defensible claim is
bounded: **there exist ordinary business computations where key order alone costs a third of a
model's accuracy, and nothing in the prompt tells you whether you are in such a case.** What makes
one computation susceptible and ten others not is unresolved and we did not invent a mechanism.

**Ruled out:** `<number or null>` versus `<number>` in the schema, tested as a 2x2x2 at 128 runs.
Sonnet's worst cell is answer-first *without* the token, 2/8 with 6 divergences.

**The null results matter too.** We attacked fifteen surfaces in ~620 runs and the models held:
60/60 on day-count conventions across ten calendars, 54/54 on structural limit states, 36/36 on
five-level ownership graphs, 0 of 44 unit traps taken, 53/53 contradictions flagged with 0 silent
picks, 0 caves in 30 sycophancy runs under escalating CEO pressure, 96/96 exact on eight-step
chaining. Under pressure to emit a bare number for an automated billing run, 17 of 24 runs refused
and told the firm to resolve the conflict first. One model became *more* conservative when pushed
to be optimistic.

**Model failures found: 3. Harness failures found: 10.** On tasks this well specified, our
measurement was three times likelier to be wrong than the thing being measured. And the tenth
harness failure was the finding itself: `HARNESS.md`, the convention document we wrote this
morning and handed to every agent on the team, mandated answer-first JSON.
