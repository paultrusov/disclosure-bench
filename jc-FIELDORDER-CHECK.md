# Field Order: independent check and grader fix (jc)

> Current results are in [`jc-RESULTS.md`](jc-RESULTS.md). Section 3 below covers the first GLM run, which used the superseded file-writing prompt.

Branch `jc-fieldorder-fixes`. Paul's files are not edited except `valkyrie/build_dataset.py` and the
22 `tests/grade.py` files it regenerates; that change needs Paul's OK before it goes to `main`.

## 1. Grader fixes (`valkyrie/build_dataset.py` -> `tests/grade.py`)

| problem in `fieldorder/keyorder@v1` | probe | before | after |
|---|---|---|---|
| hedged answer scored correct | `"503500-600000"`, `"503,500 or 573,500"`, `"about 503500"` | reward 1 | reward 0 |
| `NaN` crashed the grader | `{"answer": NaN}` (valid for Python `json.load`) | `InvalidOperation` | reward 0 |
| divergence rule disagreed with the headline scorer | `orig_A_null__opus__4`: answer 467,500, basis "... = $467,500" | diverged | not diverged |

The divergence rule is now "the basis **states** the correct total", the rule in
`experiments/keyorder-mechanism/score.py`. Regrading all 260 committed raw runs: the new grader
agrees run-for-run with the published scorers on **260/260** (mechanism 128, ten-case 120,
discovery 12). 13/13 probes pass, 22/22 reference solutions score 1, `valk dataset check` passes.
Published as `fieldorder/keyorder@jc-fixed` (version 2). `v1` is untouched.

## 2. Corrections the write-ups need (not edited here: shared files)

- "Every single error in the answer-first arm was one" (FIELD-ORDER.md:25): 11 errors, 10 divergences.
- "never random and never low" (FIELD-ORDER.md:39, SUBMISSION.md:126): Opus answered 467,500 twice; truth is 503,500.
- "252 runs" / "216 scored": the committed raw files total 260 (12 + 120 + 128).
- "11 of 124 vs 0 of 92": the denominators are mismatched and exclude the discovery runs.
- valkyrie/README.md:42 says "stated or summed"; after the fix it is "stated".

## 3. GLM-5.4 on Valkyrie (the competition's run method)

Agent `jc-fieldorder-chat` (`valkyrie/agent/jc-fieldorder-chat`): one chat call, no tools, the reply's
first JSON object written verbatim to `/app/answer.json`. Model `zai-org/GLM-5.4` on Modal,
`reasoning_effort: none`, `response_format: json_object`.

| run | tasks | result |
|---|---|---|
| `76164571` | k01 answer-first (smoke, no JSON mode) | 1/1 correct |
| `0f2d7a7b` | all 22 | answer-first 10/11, basis-first 9/11, **0 divergences**; on-platform accuracy 0.864 |
| `d705cb0e` + 8 runs (`0070e4f3` ...) | orig pair x9 | 18/18 correct, 0 divergences |

Total: 40 graded, answer-first 19/20, basis-first 18/20, 0 silent divergences.

**Caveat:** only 6 of 40 GLM bases state a total. GLM writes "sum of amount times probability"
with no numbers, so a divergence could rarely be detected. This is no evidence against the effect;
it is a model that the metric barely sees. The Claude runs, whose bases show the arithmetic, are where
the effect lives.
