# Field Order: results and findings, checked against the five judging criteria (jc)

Branch `jc-fieldorder-fixes`. Full paper: [`jc-PAPER.md`](jc-PAPER.md). Grader audit: [`jc-FIELDORDER-CHECK.md`](jc-FIELDORDER-CHECK.md).

**Recreate every number below, no API key, under a second:**

```
python3 jc-reproduce.py
```

It prints `RESULT: all checks passed` and exits 0, or names the check that failed.

---

## Headline

Asking for `{"answer", "basis"}` instead of `{"basis", "answer"}` changes how often a model is right
on the same arithmetic. When it is wrong, its own reasoning often contains the right number.

| model | answer-first correct | silent divergence | basis-first correct | Fisher p |
|---|---|---|---|---|
| Claude Sonnet | **73.5%** (50/68) | **23.5%** (16/68) | **100%** (68/68) | 2.1e-06 |
| Claude Opus | 96.8% (60/62) | 1.6% (1/62) | 100% (62/62) | 0.5 |
| Claude, both | **84.6%** (110/130) | **13.1%** (17/130) | **100%** (130/130) | 8.6e-07 |
| GLM-5.4, reasoning off (Valkyrie) | 74.5% (41/55) | 0% | 83.6% (46/55) | 0.35 |
| GLM-5.4, reasoning high (Valkyrie) | 90.9% (50/55) | 0% | 96.4% (53/55) | 0.44 |

A **silent divergence** is a wrong `answer` while the model's own `basis` states the correct total.
Downstream code reads one number, a reviewer reads another, and nothing is flagged.

---

## 1. Better than what exists: measures something current evals miss

- Benchmarks pin a response schema and compare models inside it. Key order is a variable nobody
  varies, so an effect that lives in the schema is invisible by construction.
- Every benchmark scores the answer field. None reports whether the answer **agrees with the
  model's own stated reasoning**. The `silent_divergence_rate` metric is computed on-platform by
  `valkyrie/tasks/metric.py`.
- The finding has a practical recommendation: put the reasoning key first. In every Claude run that
  did, the model was right (130/130).

## 2. Expert-quality tasks: answers experts would agree on, and why they matter

- There are 11 ordinary finance and revenue-ops computations: a weighted pipeline forecast,
  progressive fee slices, an accelerated commission, a headcount cost allocation, net revenue
  retention, a blended rate, a discounted purchase order, daily-basis refunds, a tiered revenue
  share and an FX consolidation. Each is a calculation a real analyst produces, and a pipeline
  ingests the number while a reviewer reads the reasoning.
- Each has exactly one answer, computed in `Decimal`, with a stated tolerance.
- **Proof:** `jc-reproduce.py` recomputes all 11 answer keys **independently, by hand, in exact
  fractions** from the task text. No code is shared with the generator. All **22/22** tasks match.
  Planting a wrong key ($1 off on k03) is caught by three separate checks.
- **Ambiguity check:** where rounding order could matter (k08, per-customer vs total rounding), both
  readings fall inside the tolerance.
- When GLM missed a task, the key was right and GLM was wrong. For example, k04 is
  1,485,000 × 41/140 = 434,892.86, and Claude got it right 10/12.

## 3. A grader you can trust: right answers pass, wrong ones fail, with proof

| proof | result |
|---|---|
| Oracle (reference solutions) on Valkyrie, run `5113572b` | **22/22**, accuracy 1.0, 0 errors |
| Negative control (always answers 0) on Valkyrie, run `d3732925` | **0/22**, accuracy 0.0, 0 errors |
| Tolerance edge on every task: truth ± tol passes, ± (tol + 1¢), ×1.01 and +1000 fail | **22/22** tasks |
| Adversarial probes: hedges (`"503500-600000"`, `"503,500 or 573,500"`), NaN, inf, lists, bools, missing keys, own-total-wrong | **13/13** |
| Agreement with the published research scorers, run for run | **260/260** Claude runs |
| One grader shared byte-for-byte by all 22 tasks, standard library only, no LLM judge | yes |

**Bugs we found and fixed** in the first published version (`fieldorder/keyorder@v1`):

| defect | before | after |
|---|---|---|
| Hedged answers like `"503500-600000"` scored correct | reward 1 | reward 0 |
| `{"answer": NaN}` crashed the grader | exception | reward 0 |
| A basis whose own total was wrong counted as a divergence | 12 divergences | 11, matching the published scorer |

## 4. Results that separate models, or an explanation of why they don't

- **Accuracy separates the models.** On the same tasks: Claude Opus 96.8% answer-first, Claude Sonnet
  73.5%, GLM-5.4 74.5% with reasoning off and 90.9% with reasoning on.
- **Susceptibility to key order separates them more sharply.**
  - Sonnet is strongly affected (p = 2.1e-06) and diverges silently in 23.5% of answer-first runs.
  - Opus is barely affected (p = 0.5).
  - GLM shows the same direction (basis-first ahead by 5 to 9 points) without significance, and it
    never diverges.
- **Why GLM shows no divergence:** its `basis` rarely contains numbers (17/220), so a disagreement
  is usually unobservable. Its misses are ordinary arithmetic slips. Turning reasoning on cut its
  error rate from 20.9% to 6.4%.
- **Where the effect lives:** mostly on one computation (`orig`: Sonnet 43.8% answer-first). On ten
  computations generated before any run, it mostly disappears (Sonnet 93.3%, Opus 100%). What makes
  a computation susceptible is unknown, and nothing in the prompt predicts it.

## 5. Built the way good evals are: clean, standard, rerunnable

- **Harbor format, published on Valkyrie** as `fieldorder/keyorder`, with 22 tasks.
  - Each task has a pinned environment image, a separate verifier container, a reference solution,
    `task.toml` (schema 1.3), and a dataset-level `metric.py` and `score_types.json`.
  - `valk dataset check` passes.
- **The two arms differ by exactly one line,** the requested JSON shape. Each task's `instruction.md`
  is the research prompt byte for byte, so the dataset measures the same thing the results measured.
- **Deterministic build:** `jc-reproduce.py` rebuilds all 22 tasks from `valkyrie/build_dataset.py`
  and checks they are byte-identical to the committed ones.
- **Every raw output is committed:** 520 model replies (260 Claude, 260 GLM). Every table here is
  regenerated from them.
- **Rerun the models on Valkyrie:**
  ```
  valk run start --agent jc-fieldorder-chat --dataset fieldorder/keyorder@jc-research-prompt --provider modal --concurrency 8 --count 5 -s OPENAI_API_KEY modal-model-key
  ```

---

## Corrections the original write-ups need

These are shared files, so they are not edited here. The raw data says:

| claim | actual |
|---|---|
| "Every single error in the answer-first arm was" a divergence | 20 errors, 17 divergences |
| "never random and never low" | Opus answered 467,500, below the 503,500 truth, twice |
| "252 runs" / "216 scored" | 260 raw Claude runs |
| "11 of 124 vs 0 of 92" | Mismatched denominators; the full count is 17/130 vs 0/130 |
| README headline "100% to 66%" | True for `orig` only. On ten fresh computations: 96.7% vs 100% |

## Limitations

- **No Claude run on Valkyrie.** The team had no Anthropic API key. The Claude numbers come from
  the research harness (`claude -p`, model aliases not pinned to versions, temperature not pinned).
- **The effect is concentrated** in one computation and one model.
- **Three models.** Each Claude cell has 6 to 30 samples. GLM has 5 passes over 22 tasks per setting.

## Valkyrie runs (org `turkiye-cornell-2026`)

| run | what |
|---|---|
| `5113572b` | oracle, 22/22 |
| `d3732925` | negative control, 0/22 |
| `2d69b49a` `85644ace` `a5030905` `f3dbf384` `faeb8b31` | GLM-5.4, reasoning off, research prompt |
| `0b639702` `2bdadc3d` `b5abe907` `ba35bf5d` `d9df8354` | GLM-5.4, reasoning high, research prompt |
| `0f2d7a7b` `d705cb0e` + 8 repeats | GLM-5.4, earlier file-writing prompt (superseded) |
