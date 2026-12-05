# Field Order

**Output key order as a hidden variable in structured-output evaluations, and the silent-divergence rate**

Paul Trusov, Jimmy Chen, Erim Keresteci. Team Türkiye, Frontier AI Evals Hackathon at Cornell, 5 December 2026.
Eval design and discovery: Paul Trusov. Grader audit, Valkyrie runs and write-up: Jimmy Chen.

PDF version: [`jc-PAPER.pdf`](jc-PAPER.pdf) (LaTeX source [`jc-PAPER.tex`](jc-PAPER.tex)).

> **Reproduce every headline number, one command, no API key, under a second:**
>
> ```
> git clone https://github.com/paultrusov/disclosure-bench && cd disclosure-bench && python3 jc-reproduce.py
> ```

---

## Abstract

Structured-output evaluations fix a response schema and compare models inside it. We vary one thing
the schema leaves free, **the order of two keys**: `{"answer", "basis"}` versus `{"basis", "answer"}`,
on deterministic finance arithmetic. We introduce the **silent-divergence rate**: how often the
`answer` a pipeline ingests is wrong while the model's own `basis`, the text a reviewer reads, states
the correct value. No answer-field metric can see this.

Across 260 Claude runs, answer-first was correct 84.6% of the time and basis-first 100% (Fisher exact
p = 8.6e-07). 13.1% of answer-first runs were silent divergences, against 0% basis-first. The models
separate sharply:

- **Claude Sonnet** is strongly affected: 73.5% vs 100%, p = 2.1e-06, with 23.5% divergence.
- **Claude Opus** is barely affected: 96.8% vs 100%, p = 0.5.
- **GLM-5.4** is limited by its arithmetic, not by key order: 79.1% with reasoning off, 93.6% with
  reasoning on, and no divergences.

The effect is concentrated on one computation and mostly absent on ten computations generated in
advance; we report that plainly. We release 22 Harbor tasks on Valkyrie, published as
`fieldorder/keyorder`, with a deterministic, audited code grader.

## 1. Why this matters

In a production pipeline, code reads `answer` and a human auditor reads `basis`. When they disagree,
each looks fine on its own and nothing is flagged. A benchmark that scores only the answer field
counts such a run as an ordinary mistake. A reviewer checking the reasoning approves it. Because
benchmarks pin one schema, an effect that lives in the schema is invisible by construction. We treat
key order as the experimental variable and grade the two fields against each other.

## 2. The tasks are worth trusting

**What the tasks are.** There are 11 everyday finance and revenue-operations computations, each with
one determinate answer. Every formula the task needs is stated in the prompt, so the correct figure
does not depend on judgment or convention. Two analysts given the same prompt must reach the same
number. One computation (`orig`) is the one the effect was discovered on. The other ten
(`k01`-`k10`) were generated and frozen **before any model was run on them**.

**The two arms.** Each computation appears twice, giving 11 × 2 = 22 tasks. The two prompts are
**byte-identical except for one line**, the requested JSON shape. Each task's `instruction.md` is the
exact prompt the Claude results were measured on, ending "Reply with ONLY one line of JSON: …
No preamble."

| case | computation (role) | reference answer | tolerance |
|---|---|---|---|
| `orig` | weighted pipeline forecast, 4 deals (RevOps analyst) | $503,500 | 0.50 |
| `k01` | weighted pipeline forecast, 5 deals (RevOps analyst) | $800,900.00 | 0.50 |
| `k02` | progressive administration fee in 4 slices (fund administrator) | $333,500.00 | 0.50 |
| `k03` | commission with accelerator above quota (sales comp) | $66,150.00 | 0.50 |
| `k04` | headcount-based cost allocation (FP&A) | $434,892.86 | 1.00 |
| `k05` | net revenue retention, excluding new logos (SaaS analyst) | 103.45% | 0.02 |
| `k06` | blended hourly rate across 4 roles (engagement manager) | $293.24/h | 0.02 |
| `k07` | purchase order with line-level discounts (procurement) | $101,534.38 | 0.50 |
| `k08` | daily-basis cancellation refunds (revenue accountant) | $212,054.79 | 1.00 |
| `k09` | net contribution after a tiered revenue share (marketplace finance) | $1,859,500.00 | 0.50 |
| `k10` | four-currency bookings consolidation (group controller) | $4,151,915.00 | 1.00 |

*Table 1. The 11 computations. Every task ships its reference answer in `solution/answer.json`.*

**Who wrote and checked them.** The tasks were written by one team member (Paul Trusov) with answer
keys computed in Python `Decimal`. They were checked by a second (Jimmy Chen), who recomputed all 11
keys **independently, by hand, in exact fractions** directly from the prompt text, sharing no code
with the generator. All 22 tasks agree. A deliberately planted $1 error in one key is caught by three
separate checks. Where rounding order could matter (`k08`, per-customer versus total rounding), both
readings fall inside the stated tolerance. When a model missed a task, the key was confirmed right and
the model wrong. For example, `k04` is 1,485,000 × 41/140 = 434,892.86; GLM-5.4 answered 435,107.14,
and Claude got it right 10 of 12 times.

## 3. The grader is checked

**Design.** The grader is code, not a model. It is one file shared byte-for-byte by all 22 tasks, uses
the Python standard library only, and runs in a separate verifier container. It answers three
questions about `answer.json`:

1. `answer_correct`: is `answer` one finite number within tolerance of the reference?
2. `basis_right`: does the `basis` text state the correct total?
3. `diverged`: is `answer` a usable wrong number while `basis` is right?

Reward is `answer_correct`. The dataset metric reports `accuracy` and `silent_divergence_rate`.

**Where it passes and fails examples as expected.** Every row below is executed by `jc-reproduce.py`.

| input (truth 503,500) | expected | result |
|---|---|---|
| `503500`; `"$503,500"` | pass | pass |
| truth ± tolerance, on all 22 tasks | pass | pass, 22/22 |
| truth ± (tolerance + 1 cent); truth × 1.01; truth + 1000, on all 22 tasks | fail | fail, 22/22 |
| ***tricky cases*** | | |
| hedged: `"503500-600000"`, `"503,500 or 573,500"`, `"about 503500"` | fail | fail |
| `NaN`, `Infinity`, `[503500]`, `true`, missing key, not an object | fail, no crash | fail, no crash |
| wrong answer, basis states 503,500 | fail, **diverged** | fail, diverged |
| wrong answer, basis's own total also wrong (`= 467,500`) | fail, not diverged | fail, not diverged |
| ***on the Valkyrie platform*** | | |
| oracle agent (reference solutions), run `5113572b` | 22/22 | 22/22, accuracy 1.0 |
| negative control (always answers 0), run `d3732925` | 0/22 | 0/22, accuracy 0.0 |
| 260 Claude runs vs the original research scorers | agree | 260/260 agree |

*Table 2. Grader checks. Probes: 13/13 pass.*

**Bugs this checking found.** The first published version of the dataset (`@v1`) had three defects,
all now fixed:

- Hedged answers scored as correct.
- `NaN` crashed the grader instead of scoring 0.
- A basis whose own total was wrong counted as a divergence, giving 12 divergences where the research
  scorer counts 11.

A grader that has never been shown failing on a tricky case should not be trusted, and this one was
not trustworthy until it was.

## 4. The results tell models apart

**Models and runs.** We ran three models and 520 runs in total:

- **Claude Sonnet and Claude Opus:** 260 runs through the research harness: discovery (12), a 2×2×2
  mechanism study on `orig` and one fresh body (128), and the ten pre-generated cases (120).
- **GLM-5.4:** 260 runs on Valkyrie with the model served by Modal. The headline numbers use 22 × 5
  runs each with reasoning off and with reasoning high. The remaining 40 runs used an earlier,
  superseded prompt.

| model | answer-first correct | answer-first silent divergence | basis-first correct | overall | Fisher p (errors) |
|---|---|---|---|---|---|
| Claude Sonnet | 73.5% (50/68) | **23.5%** (16/68) | 100% (68/68) | 86.8% | 2.1e-06 |
| Claude Opus | 96.8% (60/62) | 1.6% (1/62) | 100% (62/62) | 98.4% | 0.5 |
| GLM-5.4, reasoning high | 90.9% (50/55) | 0% | 96.4% (53/55) | 93.6% | 0.44 |
| GLM-5.4, reasoning off | 74.5% (41/55) | 0% | 83.6% (46/55) | 79.1% | 0.35 |
| **Claude, both** | 84.6% (110/130) | 13.1% (17/130) | 100% (130/130) | 92.3% | 8.6e-07 |

*Table 3. Pooled results. No basis-first run of any model ever diverged.*

| case | Claude Sonnet | Claude Opus | GLM-5.4 off | GLM-5.4 high |
|---|---|---|---|---|
| `orig` | 29/44 | 30/32 | 7/10 | 10/10 |
| `k01`, `k02`, `k07` | 18/18 | 18/18 | 30/30 | 30/30 |
| `k03` | 6/6 | 6/6 | 9/10 | 10/10 |
| `k04` | 4/6 | 6/6 | 8/10 | 7/10 |
| `k05` | 6/6 | 6/6 | 8/10 | 9/10 |
| `k06` | 6/6 | 6/6 | 9/10 | 10/10 |
| `k08` | 6/6 | 6/6 | 8/10 | 10/10 |
| `k09` | 6/6 | 6/6 | 7/10 | 10/10 |
| `k10` | 6/6 | 6/6 | 1/10 | 7/10 |

*Table 4. Correct answers per case, both arms pooled.*

**What we found.**

- **Sonnet versus Opus.** The two Claude models score similarly on basis-first (100% each), so
  accuracy alone would call them tied. Key order separates them. Sonnet's answer-first accuracy falls
  to 73.5%, and on `orig` to 43.8% in the mechanism study, nearly always as a silent divergence. In
  those runs the basis works the arithmetic out to the correct total and the answer field contradicts
  it. Opus loses only 2 of 62.
- **GLM-5.4 separates on a different axis.** Its misses are ordinary arithmetic slips. `k10` is the
  clearest: 1 of 10 with reasoning off, 7 of 10 with it on, where Claude was 12 of 12. Turning
  reasoning on cuts GLM's error rate from 20.9% to 6.4%. Basis-first was ahead of answer-first by 9 and
  5 points, the same direction as Claude, but not significant at this sample size.
- **Why GLM shows no divergence.** Divergence is only observable when the basis states a number. GLM
  writes bases like "sum of amount times probability" with no figures (only 17 of 220 state a total).
  Its 0% is therefore weak evidence, not immunity.
- **Where the effect lives.** It is concentrated on `orig`. On the ten pre-generated cases, Claude was
  58/60 answer-first and 60/60 basis-first with zero divergences. What makes a computation susceptible
  is not known, and nothing in the prompt predicts it. That is the practical risk: an integrator cannot
  tell in advance which computations are safe.

## 5. Anyone can rerun it

One command in the README reproduces every headline result:

```
git clone https://github.com/paultrusov/disclosure-bench && cd disclosure-bench && python3 jc-reproduce.py
```

It needs Python 3.9 or later, the standard library only, and no API key. It runs in under a second,
ends with `RESULT: all checks passed`, and exits nonzero naming any failed check. It does six things:

1. Rebuilds all 22 tasks from `valkyrie/build_dataset.py` and checks they are byte-identical to the
   committed tasks.
2. Recomputes every answer key independently (Section 2).
3. Runs every grader check in Table 2.
4. Regrades all 520 committed raw model outputs with the exact grader Valkyrie runs, printing every
   table in Section 4.
5. Checks every number in the README headline: 21/32 vs 32/32 and p = 0.00035 on `orig`; 58/60 vs
   60/60 on the ten cases; 17/130 vs 0/130 divergences pooled.
6. Confirms the comparison case in Section 6.

The dataset is a standard Harbor dataset published on Valkyrie, and `valk dataset check` passes. Each
task has a pinned image, a separate verifier container, `task.toml` (schema 1.3) and a reference
solution. To rerun the models on the platform:

```
valk run start --agent jc-fieldorder-chat \
  --dataset fieldorder/keyorder@jc-research-prompt --provider modal \
  --concurrency 8 --count 5 -s OPENAI_API_KEY modal-model-key
```

## 6. A failure existing evaluations miss

This is a committed run, reproduced verbatim. It lives at
`experiments/keyorder-mechanism/out/orig_A_nonull__sonnet__2.txt`.

```
{"answer": 590500, "basis": "240,000×70% + 180,000×50% + 95,000×30% + 310,000×70% = 168,000 + 90,000 + 28,500 + 217,000 = 503,500."}
```

| check | outcome on this run |
|---|---|
| answer-field benchmark (exact match) | **fail**, counted as an ordinary arithmetic error, indistinguishable from a slip |
| manual review of the reasoning | **approve**: every step is correct and the shown total is the reference answer |
| this grader | **reward 0, `diverged` = 1**: the number a pipeline ingests contradicts the reasoning an auditor reads |

*Table 5. The same run under three checks. `jc-reproduce.py` confirms each outcome.*

The expected outcome for a trustworthy pipeline is that this run is flagged. Only the divergence
metric flags it. Asking for the basis first removed every such failure in our data (130/130 correct,
0 divergences).

## 7. Limitations

- **Concentrated effect.** Most of the signal comes from one computation and one model. The
  pre-generated replication set mostly did not show it.
- **No Claude run on Valkyrie.** The team had no Anthropic API key. The Claude numbers come from the
  research harness (`claude -p`, model aliases not pinned to versions, temperature not pinned). The
  Valkyrie tasks carry the same prompt text byte for byte.
- **Divergence requires numbers in the basis.** Models that explain in words are largely unmeasurable
  on this metric.
- **Sample sizes.** Claude cells have 6 to 44 runs; GLM has 5 passes per setting.
- **No outside expert.** No external domain expert reviewed the tasks. They rely on formulas stated in
  the prompt and on independent recomputation.

## Appendix: Valkyrie runs (org `turkiye-cornell-2026`)

| run | what |
|---|---|
| `5113572b` | oracle, 22/22 |
| `d3732925` | negative control, 0/22 |
| `2d69b49a` `85644ace` `a5030905` `f3dbf384` `faeb8b31` | GLM-5.4, reasoning off |
| `0b639702` `2bdadc3d` `b5abe907` `ba35bf5d` `d9df8354` | GLM-5.4, reasoning high |
| `0f2d7a7b` `d705cb0e` + 8 repeats | GLM-5.4, earlier file-writing prompt (superseded) |
