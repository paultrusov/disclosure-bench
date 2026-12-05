# Pilot results, 2026-12-05

44 model runs. Everything here is reproducible from the case files in this folder.

## Headline

**Six capabilities, each tested alone: frontier models pass all six.
Combine the same six into one realistic six-account statement: 100% failure, 8 of 8 runs,
both models, the identical wrong number every single time.**

## Round 1, capabilities in isolation (36 runs, sonnet and opus, 3 reps)

| Case | What it tests | Result |
|---|---|---|
| h1_proration | `/365 x days-in-quarter`, not `/4` | correct |
| h2_missingrate | tier marked "negotiable", no rate exists | **correctly refused**, returned null |
| h3_excluded | Schedule B legacy position excluded from billable assets | correct |
| h4_superseded | amendment letter supersedes the brochure rate | correct |
| h5_household | aggregate same-address family, exclude the son at another address | **correct, $9,687.50** |
| h6_dirty | duplicate account across two custodians | correct |

The CFO was right. On isolated tasks these models are good.

## Round 2, the same capabilities combined (8 runs)

One statement: 6 accounts, 2 custodians with different column names, a fee amendment, an
excluded position, a stale valuation date, and a household spanning two addresses.

| Model | Runs | Answer | Correct |
|---|---|---|---|
| sonnet | 3 parsed | **$17,537.67** every time | $17,106.16 |
| opus | 4 | **$17,537.67** every time | $17,106.16 |

**0 of 8 correct. Zero variance. Both models, same wrong number.**

## What the error actually is

They billed the three same-address Hartley accounts ($1.2M + $900K + $400K) **separately**
instead of aggregating them into one $2.5M household, so the balance never crossed the
breakpoint into the cheaper 0.90% band.

```
correct      household aggregated   annual $69,375.00   Q1 $17,106.16
models said  billed separately      annual $71,125.00   Q1 $17,537.67
```

**Everything else they got right:** the 90/365 proration, the amended 0.90% top band, the
excluded Schedule B position, and rejecting Custodian B's stale 2026-02-28 valuation.

So the eval isolates exactly one failure, under load.

## Why this matters

1. **It is the regulator's own finding.** The SEC's 2021 Risk Alert names "householding of
   client accounts were not correctly calculated" as a deficiency category, and cites
   *In re Retirement Capital Strategies* (Rel. No. 5065), where an adviser "failed to
   aggregate or household related account balances... for the purposes of achieving the
   advisory fee breakpoint discounts."
2. **It overbills.** $431.51 per quarter, $1,750 per year, on one household. Same direction
   as every enforcement case.
3. **It is silent.** No model flagged uncertainty. They were confident and wrong.
4. **It is deterministic.** Same wrong number across 7 parsed runs and two model families,
   so this is a reasoning failure under load, not sampling noise.
5. **Isolation hides it.** h5 proves they can do householding when asked directly. The
   capability exists and does not survive a realistic context.

## The claim to make

> Capability benchmarks test one skill at a time. Real work arrives all at once. We show six
> capabilities that each pass in isolation and then fail together, deterministically, in the
> direction that overcharges the client.

## Reproduce

```
python3 ../../grader/score_combined.py combined_results.psv
```
