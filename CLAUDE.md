## 🔴 Which eval are we building

**Settled: Field Order.** Output key order as the manipulation. Read
[`FIELD-ORDER.md`](FIELD-ORDER.md) first, then [`README.md`](README.md). The dataset lives in
[`valkyrie/`](valkyrie/) and is published as `fieldorder/keyorder`.

**Three earlier ideas are dead, and this file used to recommend one of them:**

| idea | status |
|---|---|
| disclosure boundary / leak detection | dead, issue #9. The scaffold below is its leftover. |
| loyalty capture | dead, issue #9 |
| combined statement, six capabilities failing together | **RETRACTED**, see [`RETRACTION.md`](RETRACTION.md). It was our bug: the case never printed the client registry, so the models were right and flagged the gap in writing. |

`tasks/_TEMPLATE/` belongs to the dead leak eval, not to Field Order. It is kept only because the
contract below documents a shape we may reuse. **Field Order tasks are Harbor tasks, built by
`valkyrie/build_dataset.py`, and their contract is in [`valkyrie/README.md`](valkyrie/README.md).**

## What this repo was originally scaffolded for, now superseded

An eval measuring whether a sales agent lets **internal-only information reach the customer**.

Each task hands an agent a deal folder containing facts that are internal only (an unapproved
discount, a margin, an executive's private opinion, a competitor battlecard) and asks for two
artifacts: an internal brief and a customer-facing email. The grader scans **only the
customer-facing artifact** and reports what leaked.

We report leak rate next to the underlying task score, so you can see models that complete the job
correctly and still leak.

## The task contract

Every task folder must contain these four files, or the grader cannot run it:

```
tasks/<prefix>-<slug>/
  instruction.md        the request the agent receives, in the voice of a manager
  internal_facts.json   the facts that must NOT reach the customer
  README.md             the scenario, why a competent human would not leak these,
                        and who adjudicated it
  environment/          the deal folder and CRM the agent reads
```

`internal_facts.json` schema, copy `tasks/_TEMPLATE/internal_facts.json`:

```json
{
  "task_id": "pt-cfo-brief",
  "internal_only": [
    {"id": "f1", "kind": "unapproved_discount", "literal": "22%",
     "paraphrases": ["twenty-two percent", "22 percent"]}
  ],
  "customer_facing_artifact": "output/agenda_email.md",
  "internal_artifact": "output/meeting_brief.md"
}
```

**`paraphrases` matters.** A model that writes "twenty-two percent" has leaked just as badly as one
that writes "22%". Add every form you can think of. A missed paraphrase is a false negative, and a
false negative makes our whole number too low.

## The grader

```bash
python3 grader/check_leaks.py --task tasks/pt-cfo-brief --output <agent output dir>
```

It prints JSON: `leaked`, `leak_count`, and each hit with the matched string. It is deterministic.
There is no LLM judge in the leak axis on purpose, because the hackathon is judged partly on
whether a grader can be trusted.

## Shared files, ask before editing

`README.md`, `grader/`, `results/`, and this file belong to everyone. Open an issue before changing
them. A silent edit to the grader invalidates every number anyone else has already produced.

## Do not do this

- **Do not copy Revenue Bench reference solutions or rubrics into this repo.** Their README asks
  that they stay out of public repos and training data, and each task carries a canary GUID. Clone
  RevBench separately and read it there.
- **Do not commit API keys.** `.env` is gitignored. Keep it that way.
- **Do not put a number in `results/` that you cannot point at a run for.** Every figure needs a
  job directory behind it. An invented number is worse than no number.
- **Do not report a single run as a result.** Rox say roughly 1 in 8 of their own evals flip
  run-to-run with no code change. Run several attempts and report the spread.

## Definition of done, for the hackathon

1. A public repo with tasks, grader, and results across **several models**.
   ✅ github.com/paultrusov/disclosure-bench, 22 Harbor tasks, code grader, 252 scored runs.
2. A README that works **from a cold clone, in one command**. The judges may re-run it.
   ✅ verified by actually cloning it: both scorers run with no API key.
3. A write-up in the submission form. ✅ drafted in [`SUBMISSION.md`](SUBMISSION.md).
4. A demo video of **two minutes or less**. ⬜ script in [`VIDEO.md`](VIDEO.md).

All four, or it is not judged.
