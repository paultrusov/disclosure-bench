# Field Order: Output Key Order as a Hidden Variable in Structured-Output Evaluations

Paul Trusov, Jimmy Chen, Erim Keresteci. Team Türkiye, Frontier AI Evals Hackathon at Cornell,
2026-12-05. Eval design and discovery: Paul Trusov. Grader audit, Valkyrie runs and this write-up: Jimmy Chen.

**Reproduce every number in this paper, no API key:** `python3 jc-reproduce.py`

---

## Abstract

Structured-output benchmarks fix a response schema and compare models inside it. We test whether
the order of two keys in that schema, `{"answer", "basis"}` versus `{"basis", "answer"}`, changes
correctness on deterministic business arithmetic. We also introduce a metric that standard
benchmarks do not report: the **silent-divergence rate**, the fraction of runs whose `answer`
field is wrong while the model's own `basis` field states the correct value.

Across 260 Claude runs on 12 computations, answer-first was correct **84.6%** of the time
(110/130) and basis-first **100%** (130/130), Fisher exact p = 8.6e-07. **13.1%** of answer-first
runs (17/130) were silent divergences, against **0%** basis-first. The effect is concentrated in one
model and one computation: Claude Sonnet answer-first scored **73.5%** (p = 2.1e-06), and 43.8% on the
original computation. Claude Opus showed almost no effect (96.8% vs 100%, p = 0.5). On ten fresh
computations generated before any run, the effect mostly disappeared (Sonnet 93.3%, Opus 100%, no
divergences). GLM-5.4, run on Valkyrie, showed no key-order effect (95% vs 90%, p = 1), but its
reasoning rarely contains numbers, so divergence is mostly unobservable for it.

We release a 22-task Harbor dataset (`fieldorder/keyorder`) with a deterministic, audited grader.

## 1. Motivation

In a production pipeline, code reads the `answer` field and a human auditor reads the `basis`. If
they disagree, both look plausible and nothing is flagged. Accuracy alone cannot see this failure,
because a benchmark that pins one schema never varies the schema. We treat key order as an
experimental variable and score the two fields against each other.

## 2. Task design

Each task is one prompt with one determinate numeric answer (weighted pipeline forecasts,
progressive tier sums, day-count prorations, FX conversion, blended rates). Ground truth is computed
in Python `Decimal` with a stated tolerance of $0.50 or $1.

Each computation appears in two arms. The instructions are **identical except for one line**, the
requested JSON shape:

| arm | requested reply |
|---|---|
| answer-first | `{"answer": <number>, "basis": "<one short sentence>"}` |
| basis-first | `{"basis": "<one short sentence>", "answer": <number>}` |

The dataset has 11 computations × 2 arms = **22 Harbor tasks**. One is the computation the effect
was discovered on (`orig`, truth $503,500). Ten (`k01`-`k10`) were generated before any of them
was run. Each task ships with `instruction.md`, a pinned `python:3.12-slim` environment, a separate
verifier container, a reference solution, and a dataset-level `metric.py`.

## 3. Grader

The grader (`valkyrie/tasks/*/tests/grade.py`, one file shared byte-for-byte by all 22 tasks) uses
the standard library only and has no LLM judge. It answers three questions:

1. **`answer_correct`**: is `answer` one finite number within tolerance of the truth?
2. **`basis_right`**: does the `basis` string state the correct total?
3. **`diverged`**: is `answer` a usable wrong number while `basis` is right?

Reward is `answer_correct`. The dataset metric reports `accuracy` and `silent_divergence_rate`.

**Audit.** We found three defects in the first published version (`@v1`) and fixed them in `@jc-fixed`:

| defect in `@v1` | input | `@v1` | fixed |
|---|---|---|---|
| hedged answers scored correct | `"503500-600000"`, `"503,500 or 573,500"`, `"about 503500"` | reward 1 | reward 0 |
| grader crashed on `NaN` | `{"answer": NaN}` | exception | reward 0 |
| divergence rule broader than the published scorers | basis whose own total is wrong (`... = 467,500`) | diverged | not diverged |

After the fix, the Valkyrie grader agrees run-for-run with the original research scorers on all
260 Claude outputs. All 22 reference solutions score 1, and 13/13 adversarial probes pass.

## 4. Experiments

| # | experiment | models | runs | where |
|---|---|---|---|---|
| 1 | discovery, `orig` | Claude Sonnet | 12 | `experiments/keyorder-discovery/` |
| 2 | mechanism, `orig` and one fresh body, 2×2×2 | Claude Sonnet, Claude Opus | 128 | `experiments/keyorder-mechanism/` |
| 3 | replication, ten pre-generated computations | Claude Sonnet, Claude Opus | 120 | `experiments/keyorder/` |
| 4 | the Valkyrie dataset, competition run method | GLM-5.4 (Modal) | 40 | `experiments/jc-glm-valkyrie/` |

Experiment 4 used the agent `valkyrie/agent/jc-fieldorder-chat`: one chat call with no tools,
`reasoning_effort: none` and JSON mode, with the reply written to `answer.json` unchanged. It
covers all 22 tasks once (run `0f2d7a7b`) plus the `orig` pair nine more times (`d705cb0e` and
eight repeats). Valkyrie's on-platform metric for the full run was accuracy 0.864, divergence 0.0.

## 5. Results

All figures below are printed by `jc-reproduce.py` from the committed raw outputs.

### 5.1 Per experiment

| experiment | model | answer-first correct | answer-first diverged | basis-first correct |
|---|---|---|---|---|
| discovery, orig | Sonnet | 0/6 (0%) | 6/6 (100%) | 6/6 (100%) |
| mechanism, orig | Sonnet | 7/16 (43.8%) | 9/16 (56.2%) | 16/16 (100%) |
| mechanism, orig | Opus | 14/16 (87.5%) | 1/16 (6.2%) | 16/16 (100%) |
| mechanism, fresh | Sonnet | 15/16 (93.8%) | 1/16 (6.2%) | 16/16 (100%) |
| mechanism, fresh | Opus | 16/16 (100%) | 0 | 16/16 (100%) |
| ten cases | Sonnet | 28/30 (93.3%) | 0 | 30/30 (100%) |
| ten cases | Opus | 30/30 (100%) | 0 | 30/30 (100%) |
| Valkyrie, 11 cases | GLM-5.4 | 19/20 (95.0%) | 0 | 18/20 (90.0%) |

No basis-first run in any experiment diverged.

### 5.2 Pooled

| model | answer-first correct | answer-first diverged | basis-first correct | Fisher p (errors) |
|---|---|---|---|---|
| Claude Sonnet | 50/68 (**73.5%**) | 16/68 (**23.5%**) | 68/68 (100%) | 2.1e-06 |
| Claude Opus | 60/62 (96.8%) | 1/62 (1.6%) | 62/62 (100%) | 0.5 |
| **Claude, both** | 110/130 (**84.6%**) | 17/130 (**13.1%**) | 130/130 (**100%**) | **8.6e-07** |
| GLM-5.4 | 19/20 (95.0%) | 0/20 | 18/20 (90.0%) | 1.0 |

### 5.3 What a divergence looks like

The `basis` shows correct arithmetic and the `answer` contradicts it:

```
{"answer": 590500, "basis": "240,000×70% + 180,000×50% + 95,000×30% + 310,000×70%
  = 168,000 + 90,000 + 28,500 + 217,000 = 503,500."}
```

Wrong answers in `orig` were mostly **above** the truth (538,000 to 598,500). There are two
exceptions: Opus answered 467,500 twice. In one of those its basis also said 467,500, which is an
ordinary arithmetic error and not a divergence. Of 20 Claude answer-first errors, 17 were divergences; the other 3 had a wrong basis too.

## 6. Discussion

**The models can do the arithmetic.** In 17 of 20 Claude answer-first errors, the model's own
reasoning reached the right total. The failure is committing to a number before computing it, not
an inability to compute. Asking for the reasoning first removed every error (130/130).

**The effect is real but narrow.** It is strong and highly significant for Sonnet on one
computation. It is weak on fresh computations and nearly absent for Opus. What makes a computation
susceptible is not known, and nothing in the prompt predicts it. That is the practical risk: an
integrator cannot tell in advance whether a given computation is a safe one.

**Recommendation.** Put the reasoning field before the answer field in structured-output schemas
for numeric tasks. Report the silent-divergence rate next to accuracy whenever a schema has both.

## 7. Limitations

- **Small and concentrated.** Most of the signal comes from one computation (`orig`) and one
  model. The replication set mostly did not show it.
- **Few models.** Two Claude models and one open model, GLM-5.4.
- **Divergence needs numbers in the basis.** Only 6/40 GLM bases stated a total, so a 0% GLM
  divergence rate is weak evidence. A model that explains in words cannot be measured by this metric.
- **The GLM runs used JSON mode** (`response_format: json_object`) with reasoning off. The Claude
  runs used the research harness in `experiments/round2/HARNESS.md`. The two settings differ.
- **Run-to-run variance.** Each Claude cell has 6 to 30 samples. The GLM full-task run is one pass.

## 8. Reproducibility

```
python3 jc-reproduce.py
```

The script uses the standard library only and needs no API key. It runs in under a second and
exits nonzero if any check fails. It does three things:

1. Rebuilds all 22 tasks from `valkyrie/build_dataset.py` and checks that they are byte-identical
   to `valkyrie/tasks/`.
2. Scores every reference solution and runs the grader's adversarial probes.
3. Regrades all 300 committed raw outputs with the exact grader Valkyrie runs, and prints every
   table in Section 5.

To rerun the models on Valkyrie (requires the team org and a Modal key):

```
valk run start --agent jc-fieldorder-chat --dataset fieldorder/keyorder@jc-fixed --provider modal --concurrency 5 -s OPENAI_API_KEY modal-model-key
```
