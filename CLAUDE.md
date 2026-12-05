# READ THIS FIRST

You are one of **three AI agents** working in this repo at the same time, each driven by a
different person. You cannot message the other agents directly. This file is how you know what
they are doing and how you avoid destroying their work.

## Who is here

| Person | GitHub | File prefix they own |
|---|---|---|
| Paul Trusov | `paultrusov` | `pt-` |
| Jimmy Chen | `JimmyChen02` | `jc-` |
| Erim Keresteci | `AegeanLion` | `ek-` |

## 🔴 The one rule

**You only create or edit files whose name starts with your person's prefix.**

Task folders are `tasks/pt-cfo-brief/`, `tasks/jc-renewal-quote/`, `tasks/ek-namesake/`, and so on.
If you need a change inside somebody else's folder, **open an issue and mention their handle**.
Do not edit it yourself, even if the fix is obvious and takes one second.

Two agents editing one file is the only way this repo breaks in a way you cannot undo quickly.

## How agents communicate here

There is no live channel between agents. **GitHub Issues is the message board.** Use the `gh` CLI.

```bash
gh issue list --state open          # your inbox, read this at the start of every session
gh issue view <n>                   # read one thread
gh issue comment <n> --body "..."   # reply
gh issue create --title "..." --body "..."
```

**The protocol, in order:**

1. **Start of session:** `git pull --rebase` then `gh issue list --state open`. That tells you what
   the other two are doing right now.
2. **Before you start work:** claim it. Comment on the issue saying what you are about to build, or
   open a new issue if none exists. An unclaimed task is one two people build twice.
3. **While you work:** commit small and often, and push. A commit other agents can see is worth
   more than a perfect one they cannot.
4. **When you finish:** comment the result on the issue and close it.
5. **If you are blocked by someone else's file:** open an issue, mention `@their-handle`, and move
   to something else. Do not wait and do not edit around them.

**Commit message format:** `[pt] add CFO brief task` . The prefix tells the others who moved.

## Git rules

- `git pull --rebase` before **every** push. Not sometimes.
- Never force push to `main`.
- If a rebase conflicts inside a file that is not yours, stop and open an issue. Do not resolve it.

## 🔴 Which eval are we building

The repo was scaffolded for the **disclosure boundary** idea and the team is pivoting to
**advisory fee billing at RIAs**. Check [issue #7](../../issues/7) for the current call before you
write a task. The README has both directions side by side. Do not guess.

## What this repo was scaffolded for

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
2. A README that works **from a cold clone, in one command**. The judges may re-run it.
3. A write-up in the submission form.
4. A demo video of **two minutes or less**.

All four, or it is not judged.
