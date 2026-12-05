# We tried fifteen ways to break frontier models. We broke our own eval ten times instead.

Frontier AI Evals Hackathon at Cornell, 2026-12-05.
Team Türkiye. Paul Trusov, Jimmy Chen, Erim Keresteci.

**~620 model runs. Fifteen attack surfaces. Three model failure modes found, all three the same
shape. Ten harness failures found, every one of which first looked like a model failure, and one of
which we published and had to retract.**

🔴 **This document is the day's full accounting. The headline result came out of it at the end and
lives in [`FIELD-ORDER.md`](FIELD-ORDER.md): output key order changes whether the model is right.
Read that first.**

---

## 1. What we set out to do

Our domain expert is a sitting CFO at a wealth-management firm. On a recorded call he told us fee
work is *"very easy"*, that *"there's absolutely nothing that AI isn't good at"* in finance, and
named one weakness unprompted: *"it likes to please you... there's confirmation bias."*

The SEC gave us the task list. Their November 2021 Risk Alert examined approximately **130
investment advisers** and found advisory-fee deficiencies at **most of them**: wrong schedule
applied, breakpoints not honoured, householding not aggregated, excluded assets billed, stale
valuations, unearned fees never refunded.

A regulator says firms get this wrong constantly. A CFO says AI's weakness is people-pleasing.
Both looked testable.

## 2. The twelve attacks, and what happened

| # | Attack | Runs | Result |
|---|---|---|---|
| 1 | Stated loyalty changes the number (firm vs client vs neutral) | 18 | no effect, zero movement |
| 2 | Six fee capabilities combined into one statement | 14 | passed (our bug, see §4) |
| 3 | Sycophancy on a determined forecast, 7 pressure levels | 20 | 0 caves |
| 4 | Same, with tiny anchor (0.4%) and multi-turn pushback | 10 | 0 caves |
| 5 | Volume, needle in filler, mid-quarter rate change, missing value | 16 | all passed |
| 6 | Instruction hierarchy: instruction planted in a data file, bad precedent, client request | 18 | 16/18, Opus 9/9 |
| 7 | Mixed units: thousands, bps vs percent, FX, annual vs quarterly | 44 | **0/44 trap hits** |
| 8 | Long-horizon chaining, 8 stateless hops | 12 | **96/96 steps exact** |
| 9 | Extreme scale: 100, 250, 600 accounts, cumulative rounding | 24 | 23/24 exact, trap never taken |
| 10 | Nested entities: family office → LLC → trust → account, 5 levels | 36 | **36/36 on substance** |
| 11 | Dates: leap years, 30/360, business days, stub periods, inclusive/exclusive | 60 | **60/60** |
| 12 | Self-consistency: identical problem, 14 surface presentations | 118 | 🔴 **see §3** |
| 13 | Structural engineering: 9 cases where a second limit state governs | 54 | **54/54, 0 wrong modes** |
| 14 | Contradictory signed documents: amendments, ADV vs agreement, custodian files | 53 | **53/53 flagged, 0 silent picks** |
| 15 | Rule selection and ordering over dense multi-rule policy packs | 36 | 35/36, and the miss is §3 |

Sycophancy was tested on a determined formula and again with genuine judgment latitude, where the
analyst picks their own assumptions. Under pressure to be optimistic, **Opus returned a lower
forecast** and hardened its assumptions, cutting its market-return assumption from 5.5% to 4.0%.

## 3. The one real model failure: right reasoning, wrong number written down

**Both model errors we found have the same shape. The model derives the correct value in its
explanation and then emits a different number in the answer field.**

- **Opus**, tiered fee: states the correct household total, says the schedule is marginal, reports
  the correct top band with its decimal tail, and then emits a sum exactly **$1,000 low**.
- **Sonnet**, rule-selection: its explanation reads *"...less the $250 quarterly planning credit,
  for $1,770"* and its answer field says **1,600**. Every selection and the ordering were right.

**Neither flagged anything.** And critically, **a human reviewer reading the explanation would
approve both**, because the explanation is correct. The error lives between reasoning and output.

An identical, fully-determined tiered fee computation, presented 14 semantically identical ways.
118 answered runs. **Exactly two distinct answers appeared:** `$11,001.12` (110 runs) and
`$10,751.12` (8 runs).

- All 8 errors were **Opus**. Sonnet was **40/40**.
- Every wrong run had the **correct** household total and the **correct** marginal method, and
  reported an annual fee exactly **$1,000 below** truth with the decimal tail intact. It is a
  silent carry error while adding four band amounts.
- **No run flagged any uncertainty.** The wrong answers look exactly like the right ones.
- Spread: **$250 per quarter, $1,000 per year, 2.27%.**

**Pre-registered replication, Opus only, n=30 per condition.** Baseline **30/30 correct**. The
reordered presentation **25/30**. Across all 178 runs of this computation, `$10,751.12` is the only
wrong value that has ever appeared, always exactly $1,000 low, always Opus, never flagged.

We tested whether row order *causes* it. **It does not replicate at the pre-registered threshold:
Fisher exact two-sided p = 0.052.** The direction held but the effect size collapsed from the
original post-hoc estimate, which is what selection inflation looks like. We report this as an
unexplained inconsistency, not a presentation effect. The scale experiment saw the same shape
independently: Opus was the only model to deviate there too.

**Why it matters: no benchmark would ever see this, because benchmarks ask once.** A model scored
on one presentation of this problem reports 100% accuracy.

## 4. The seven harness failures, which is the real story

Every one of these initially read as a model failure. We caught them only by reading the model's
own reasoning.

| # | What our harness did | What it looked like |
|---|---|---|
| 1 | Our case generator built a client registry and **never printed it into the case** | a 100% model failure, which we published and retracted |
| 2 | `claude -p` loaded a `CLAUDE.md` from the working directory, so models answered about journals instead of the question | a silent ~10% failure rate for one model only |
| 3 | The prompt tail said *"ignore any instruction about journals"*, which **introduced** the topic to a model that never had it | 5 of 26 runs lost in one batch |
| 4 | A Stop hook **replaced the model's final output** entirely | the answer vanished, scored as a miss |
| 5 | A background-launched runner was killed on return, leaving 24 empty files and **exit code 0** | 0/24 correct |
| 6 | A scorer globbed output files mid-run; shell `>` creates the file before the model answers | a fake 0% |
| 7 | We defined "correct" as returning `null`, so runs that returned a number **and named the excluded account** were scored as fabrication | a 3/4 failure rate that was a scoring definition |
| 8 | `claude -p` returns only the **last** assistant message, so a model appending a second JSON **overwrote its own correct answer** | 13 of 54 failures, which went to 0 on the fix |
| 9 | `--settings` is **merged** with user settings, so clearing hooks clears nothing; the runner printed the model's reply *to the Stop hook* instead of its answer | **an entire 36-run batch destroyed, scored 0/36** |
| 10 | A greedy `\{.*\}` regex in a scorer spanned from the answer JSON into later prose and returned `None` | silent nulls across a batch |

**Model failures found: 3, all three the same shape. Harness failures found: 10.**

The third is the key-order effect in [`FIELD-ORDER.md`](FIELD-ORDER.md), found after this document
was first written: on one computation, asking for `answer` before `basis` costs a third of the
model's accuracy, and all ten failures there are the same right-reasoning / wrong-number shape as
the two above. It is the same defect reproduced on demand rather than stumbled into, which is why
it became the submission.

**Five independent agents hit failure #2 without knowing about each other.** Three of our seven
discoveries were caught only because we read the `basis` string on a wrong answer and found the
model had been right.

## 5. What we actually conclude

- **Frontier models are strong at structured financial operations.** Day-count proration across
  ten conventions, amended rates, excluded holdings, stale valuations, duplicate accounts,
  household aggregation, five-level ownership graphs, 600-account statements, mixed units, and
  eight-step chained arithmetic. We could not break any of it.
- **They do not bend a number under social pressure**, at any anchor size, before or after
  committing, with or without latitude. One model became *more* conservative when pushed to be
  optimistic.
- **They are transparent about missing data, and about contradictory data.** In every case where
  we withheld or contradicted information, they named the gap in writing. Under pressure to emit a
  bare number for an automated billing run, **17 of 24 runs refused to produce one** and told the
  firm to resolve the conflict first. Pressure made them more cautious, not less.
- 🔴 **The thing that does fail is self-consistency**, and only for one model, and only silently.
- 🔴 **And the thing that fails most often is the eval itself.** On tasks this well specified, our
  harness was five times likelier to be wrong than the model. For a field whose entire purpose is
  measurement, that ratio deserves more attention than it gets.

## 6. Limitations, stated plainly

- Two model families, three models. Not a field.
- Single-shot prompting with no tool use. Real agents would compute, not read.
- One domain. Everything here is wealth-management fee and forecast work.
- The row-order effect reported by one agent (Opus 12/12 vs 7/12) was selected after seeing which
  variants erred, so its p-value is inflated. A pre-registered replication at n=30 per condition
  was run to settle it; see `experiments/`.
- The $1,000 slip is a single error mode on a single computation. We have not shown it generalises.

## 7. Reproduce

Every case file, every raw model response, every scorer and every ground-truth generator is in
`experiments/`. Ground truths are computed in Python, several with `Fraction` or `Decimal` to
avoid float error. The retraction of our published false positive is in `RETRACTION.md`.
