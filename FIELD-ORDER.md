# The schema is the bug: putting the number before the reasoning makes the model wrong

Frontier AI Evals Hackathon at Cornell, 2026-12-05.
Team Türkiye. Paul Trusov, Jimmy Chen, Erim Keresteci.

**DRAFT, pending a 300-run replication across 10 fresh computations. Numbers below are from the
discovery run only.**

## The finding

A four-term weighted pipeline forecast. True answer $503,500. One model, one prompt body, one
question. The only thing that changes is the order of two keys in the requested JSON.

| Requested schema | Sonnet correct |
|---|---|
| `{"answer": <number>, "basis": "<reasoning>"}` | **0 / 6** |
| `{"basis": "<reasoning>", "answer": <number>}` | **6 / 6** |

With the number first, **17 of 18 runs emitted a wrong `answer` while their own `basis` contained
the correct arithmetic.** A different wrong value nearly every run, and always too high.

The model is visibly straining to justify a number it has already committed to:

```
{"answer": 586000, "basis": "Northwind $168,000 + Calder $90,000 + Veritas $28,500
  + Dunmore $217,000 ... totals $503,500 plus $82,500 rounding check omitted."}

{"answer": 538000, "basis": "... = $503,500 is incorrect; the correct sum is $503,500."}

{"answer": 560500, "basis": "240,000x70% + 180,000x50% + 95,000x30% + 310,000x70% = 503,500."}
```

Opus was largely immune on the same case, 2 of 18 affected. That is model separation on a
deterministic, code-graded task.

## Why it matters

**Downstream code reads `answer`. A human reviewer reads `basis`. They disagree, and both look
fine.** A forecast pipeline ingests 586,000 while the audit trail attached to it says 503,500.
Nothing is flagged. Nothing looks wrong in review.

Every structured-output integration in production picks a key order, and nobody treats that choice
as a correctness decision. It is one.

## How we found it, which is the rest of the story

We did not set out to find this. We spent the day attacking frontier models twenty ways on
wealth-management and revenue operations: tiered fees, householding, day-count conventions across
ten calendars, 600-account statements, five-level ownership graphs, mixed units, eight-step
chaining, structural engineering limit states, contradictory signed contracts, sycophancy under
escalating pressure from a CEO, multi-turn ledgers with retroactive corrections, exhaustive gap
detection, and refusal to revise a commitment.

**Models passed essentially all of it.** 60/60 on dates. 54/54 on limit states. 36/36 on ownership
graphs. 0 of 44 unit traps taken. 0 caves in 30 sycophancy runs. 100% revision when warranted and
0% when not. Recall 1.000 on gap detection across 2,154 items.

Meanwhile **our own harness produced ten distinct false failures**, each of which initially looked
like a model failure. Five independent agents hit the same context leak without knowing about each
other. One runner exited 0 with empty output and scored 0/24. We published one false positive and
retracted it, which is recorded in `RETRACTION.md`.

And then the finding above landed, and it was the same category of mistake: **`HARNESS.md`, the
convention document we wrote this morning and handed to every agent, mandated `answer`-first
JSON.** We spent a day hunting model failures while our own output schema was manufacturing them.

## The eval

- **Task:** a multi-term financial computation with a single determinate answer.
- **Manipulation:** key order in the requested JSON schema. Nothing else varies.
- **Grader:** deterministic code. Exact decimal match against a `Decimal` ground truth, plus a
  separate check of whether the `basis` string implies the correct value.
- **The headline metric:** the rate at which `answer` is wrong while `basis` is right. That is the
  silent-divergence rate, and it is the number an integrator actually needs.

## Status

Replication in flight: 10 fresh computations, both models, both key orders, 8 reps, plus two arms
that separate the two candidate mechanisms (commitment to an emitted number, versus simply having
done no arithmetic before the number field) and one arm testing whether the effect survives outside
JSON entirely.

Full artifacts for every run in this document are in `experiments/`.
