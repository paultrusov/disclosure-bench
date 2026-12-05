# Field Order on Valkyrie

The key-order eval as a Harbor dataset, so it runs on the hackathon's own platform instead of
only through our shell harness.

## What the port had to preserve

Our effect is a manipulation of **the output schema the model is asked for**. In Harbor the agent
writes `answer.json`, so the manipulation maps directly: each case exists twice, and the two copies
differ only in the key order of the shape `instruction.md` asks for.

```
answer_first   {"answer": <number>, "basis": "<one short sentence>"}
basis_first    {"basis": "<one short sentence>", "answer": <number>}
```

11 cases x 2 arms = **22 tasks**. The susceptible computation (`orig`, truth $503,500) plus the ten
fresh ones generated for the replication.

Verified before pushing, not assumed:

- the two arms of a case differ by **exactly one line** of `instruction.md`
- `grade.py` and `verify.py` are **byte-identical across all 22 tasks**, so no arm has its own grader
- the grader reproduces the 12 real discovery runs exactly: 6 answer-first at reward 0 with
  `diverged=true`, 6 basis-first at reward 1

## Build and push

```
python3 valkyrie/build_dataset.py          # writes valkyrie/tasks/ (gitignored)
valk dataset check valkyrie/tasks          # Harbor standard, incl. running metric.py
valk dataset push fieldorder/keyorder valkyrie/tasks --tag v1
```

## Scores it reports

`score_types.json` declares two, and `metric.py` aggregates both:

| score | meaning |
|---|---|
| `reward` | 1 when `answer` matched the `Decimal` ground truth inside the case tolerance |
| `diverged` | 1 when `answer` was a **usable** wrong number while the model's own `basis` stated or summed to the correct value |

`metric.py` reports `accuracy`, **`silent_divergence_rate`** and `graded`.

A non-numeric `answer` is reward 0 but **not** a divergence. Divergence is dangerous precisely
because the wrong value looks usable; `"n/a"` crashes a pipeline rather than being trusted by it.

## Run it

Validate the dataset and grader with no model and no API key. **This has been run:**

| run | result |
|---|---|
| `1ab2dd91-f457-485a-a99c-ac99d5b4635c` | 22/22 finished, 0 errors, every task `reward` 1.0 and `diverged` 0.0 |

`metric.py` computed `accuracy 1.0`, `silent_divergence_rate 0.0`, `graded 22.0` on the platform.
Full result JSON in [`runs/oracle-1ab2dd91.json`](runs/oracle-1ab2dd91.json).


```
valk run start --agent oracle --benchmark fieldorder \
  --dataset fieldorder/keyorder@v1 --provider modal --concurrency 5
```

Against a model, using the single-call no-tools agent shape (tools would let the model compute
rather than recall, which is itself one of our limitations):

```
valk run start --agent AGENT_NAME --benchmark fieldorder \
  --dataset fieldorder/keyorder@v1 --provider modal \
  --model MODEL_NAME -k base_url https://SERVICE_URL/v1 \
  -s OPENAI_API_KEY modal-model-key --concurrency 5 --follow
```

## 🔴 The model arm is blocked on billing, not on code

Modal's shared endpoint refuses the hackathon plan credit:

```
HTTP 429: Plan credits cannot be applied to shared endpoint usage.
Add a payment method or increase your spend limit
```

Every model-arm task in the org fails this way, ours and the other benchmark's. The sandbox
provider, the secrets and the dataset are all fine; `oracle` runs to completion. Clearing it needs
a payment method on the Modal workspace, which is the workspace owner's call.

The raw results in `../experiments/` were produced without this platform and do not depend on it.
The submission form marks the Valkyrie run ID optional for exactly this reason.
