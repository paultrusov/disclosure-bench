# Putting the number before the reasoning can make a model wrong

Frontier AI Evals Hackathon at Cornell, 2026-12-05.
Team Türkiye. Paul Trusov, Jimmy Chen, Erim Keresteci.

**Replicated. 252 runs across three experiments. The effect is real, it is statistically clear,
and it is narrower than we first claimed. All three numbers below are stated honestly.**

## The finding

One prompt body. One question. One determinate answer. The only thing that changes is **the order
of two keys in the requested JSON**.

A weighted pipeline forecast, four deals, stage probabilities. True answer **$503,500**.

| Requested schema | Correct | Silent divergences |
|---|---|---|
| `{"answer": <number>, "basis": "<reasoning>"}` | **21 / 32** | **10** |
| `{"basis": "<reasoning>", "answer": <number>}` | **32 / 32** | **0** |

Fisher exact two-sided **p = 0.00035**. Sonnet alone: **7/16 vs 16/16, p = 0.00082**. Opus is
mostly but not entirely immune: 14/16 answer-first, 16/16 basis-first.

A **silent divergence** is a run whose `answer` field is wrong while the model's own `basis`
string contains the correct value. Every single error in the answer-first arm was one.

The model is visibly straining to justify a number it has already committed to:

```
{"answer": 538000, "basis": "Northwind $168,000 (70%) + Calder $90,000 (50%)
  + Veritas $28,500 (30%) + Dunmore $217,000 (70%) = $503,500."}

{"answer": 573500, "basis": "240,000x70% + 180,000x50% + 95,000x30% + 310,000x70%
  = 168,000 + 90,000 + 28,500 + 217,000 = 503,500."}

{"answer": 546000, "basis": "... = $503,500 is not the stated total, so see corrected figure."}
```

Wrong values are never random and never low: 538000, 546000, 573500, 575000, 575500, 580000,
580500, 590500, 592000, 598500. The arithmetic in the `basis` is right every time.

## 🔴 What does not hold, and we are saying so

We built the replication the honest way: **ten fresh multi-term computations**, ground truth in
`Decimal`, generated before any of them were run. Weighted forecasts, progressive tier sums,
day-count prorations, FX, blended rates.

| Ten fresh computations | Correct | Silent divergences |
|---|---|---|
| answer-first | 58 / 60 | **0** |
| basis-first | 60 / 60 | **0** |

**The effect did not appear on any of them.** The two misses are the same case and the same wrong
value, and their `basis` was wrong too, so they are ordinary arithmetic slips, not divergence.

So the claim we can defend is **not** "answer-first degrades models." It is this:

> **There exist ordinary, well-specified business computations on which key order alone moves a
> frontier model from 100% correct to 66% correct, and where every failure is one the model's own
> reasoning field contradicts. Key order is not a formatting choice. It is sometimes a correctness
> choice, and nothing in the prompt tells you which case you are in.**

That is a smaller claim than our first draft made, and it is the one the data supports.

## Pooled across every run today

| Schema | Silent divergences |
|---|---|
| answer-first | **11 of 124** |
| basis-first | **0 of 92** |

Fisher exact two-sided **p = 0.0029**. Basis-first has not produced a single divergence in 92
runs, on any case, on either model.

## What we ruled out

The discovery prompt asked for `{"answer": <number or null>, ...}`; the first replication asked for
`{"answer": <number>, ...}`. We tested that token directly as a 2x2x2, both bodies, both key
orders, both schemas, 8 reps, both models, 128 runs.

**`or null` is not the mechanism.** Sonnet's *worst* cell is answer-first without it, 2/8 correct
with 6 divergences. Removing the token does not rescue the effect and does not cause it.

What distinguishes the susceptible computation from the ten that are not is **unresolved**. We will
not invent a mechanism we did not test.

## Why it matters

**Downstream code reads `answer`. A human reviewer reads `basis`. They disagree, and both look
fine.** A forecast pipeline ingests 573,500 while the audit trail attached to it says 503,500.
Nothing is flagged. Nothing looks wrong in review. No model expressed any uncertainty in any of
the 11 divergent runs.

Every structured-output integration in production picks a key order, and nobody treats that choice
as a correctness decision.

**And it bit us.** `experiments/round2/HARNESS.md`, the convention document we wrote this morning
and handed to every agent on the team, mandated answer-first JSON. We spent a day hunting model
failures while our own output schema was manufacturing some of them.

## The eval

- **Task:** a multi-term financial computation with a single determinate answer.
- **Manipulation:** key order in the requested JSON. Nothing else varies, byte for byte.
- **Grader:** deterministic code. `Decimal` ground truth with a stated tolerance, plus a separate
  check of whether the `basis` string implies the correct value. No LLM judges anything.
- **Headline metric:** the **silent-divergence rate**, the rate at which `answer` is wrong while
  `basis` is right. That is the number an integrator actually needs and no benchmark reports it.

## Reproduce

```
# the replicated effect, 128 runs, both bodies, both key orders, both schemas
python3 experiments/keyorder-mechanism/score.py

# the ten fresh computations where it does not appear, 120 runs
python3 grader/score_keyorder.py experiments/keyorder
```

Raw model output for all 252 runs is in `experiments/keyorder-discovery/` (the original 12),
`experiments/keyorder/` (the ten fresh cases) and `experiments/keyorder-mechanism/` (the 2x2x2).
Every case file and every ground-truth generator is beside its results.

## Limitations

- Two models, one vendor family, on this experiment.
- One susceptible computation. We have shown the effect is robust **on it** and absent on ten
  others. We have not characterised what makes a computation susceptible.
- Single-shot, no tool use. An agent that computed with a calculator would not be exposed this way,
  which is itself a finding about where to put the arithmetic.
