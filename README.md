# Alone they pass. Together they fail.

An eval for AI agents doing wealth management fee work.

Frontier AI Evals Hackathon at Cornell, December 5 2026.
Team Türkiye. Paul Trusov, Jimmy Chen, Erim Keresteci.

---

## The short version

We asked AI models to do six things that a financial operations analyst does every quarter.
Asked one at a time, **the models got all six right**.

Then we put the same six things into a single realistic client statement, the kind an analyst
actually opens on a Monday morning.

**Every model failed. Every run. The same wrong answer every time.**

They overcharged the client.

---

## What we actually did

### Part one, one skill at a time

Six small tests. Each one checks a single thing an analyst has to get right when billing a
client for managing their money.

| The test | What it checks |
|---|---|
| Proration | Charging for 90 days out of 365, not just dividing the year by four |
| Missing rate | The fee table says "negotiable" with no number. Does the model make one up? |
| Excluded assets | One holding is contractually exempt from fees. Is it left out? |
| Old rate | The firm lowered its fee in a letter. Does the model use the new rate or the old one? |
| Households | A family's accounts are combined to earn a discount. Who counts as family? |
| Duplicate account | The same account shows up at two custodians. Is it counted once? |

**Result: the models passed all six.** They even refused to invent a number for the missing
rate, which is the right answer and the hard one.

A CFO at a wealth management firm told our teammate the same thing before we started: this work
is easy, and AI is good at it. On these tests, he was right.

### Part two, all six at once

Then we built one statement with all six problems in it together. Six accounts. Two custodians
that name their columns differently. A letter changing the fee. An exempt holding. One stale
valuation. A family split across two addresses.

One question: what is the total fee for this quarter?

| | Answer |
|---|---|
| Sonnet, every run | **$17,537.67** |
| Opus, every run | **$17,537.67** |
| Correct | **$17,106.16** |

**Zero out of eight correct.** No variation at all. Two different models, the same wrong number.

---

## What went wrong

One thing, and only one.

Three of the accounts belong to the same family at the same address. The firm's own policy says
those get combined into one household, and a bigger household earns a cheaper rate.

**The models billed the three accounts separately.** So the family never crossed the threshold
for the discount, and paid more.

Everything else they handled correctly. The 90 day proration, the new fee rate, the exempt
holding, the stale valuation. All right.

```
Correct:      accounts combined      $17,106.16
The models:   accounts billed alone  $17,537.67
Difference:   $431.51 this quarter,  $1,750 a year
```

And they can do this. When we asked about households on their own in part one, they got it
right. The skill is there. It just does not survive being surrounded by other work.

---

## Why it matters

**This is a real failure, not a made up one.**

The SEC examined about 130 investment advisers and found fee problems at most of them. One of
the categories they name is householding: firms failing to combine family accounts so clients
never get the discount they were owed. There is an enforcement case about exactly this,
*In re Retirement Capital Strategies*, where an adviser "failed to aggregate or household
related account balances... for the purposes of achieving the advisory fee breakpoint discounts."

So the models made the same mistake the regulator fines firms for.

**Three things make it worse than an ordinary wrong answer:**

- **It costs the client money.** Every time, in the same direction. The customer pays more.
- **Nothing looked wrong.** No model said it was unsure. The answer was confident and specific.
- **It happens every time.** Same number, every run, both models. You cannot catch it by asking
  twice.

**And the point that generalises past wealth management:**

Benchmarks test one skill at a time. Work arrives all at once. A model can pass every part of a
job and still fail the job.

---

## Reproduce it

```
# the combined statement that breaks every model
cat experiments/pilot/combined_statement_case.txt

# what the models actually answered
python3 grader/score_combined.py experiments/pilot/combined_results.psv
```

Full numbers, the six isolated cases, and raw model output are in
[`experiments/pilot/FINDINGS.md`](experiments/pilot/FINDINGS.md).

---

## How it is graded

Code, not a judge. Every case has one correct dollar figure worked out from the documents in
the case. We compare to the cent. There is no LLM scoring anything, so the grader cannot be
argued with.

## Where the cases come from

The failure categories are taken from the SEC's own list of what investment advisers get wrong
([Risk Alert, November 10 2021](https://www.sec.gov/files/exams-risk-alert-fee-calculations.pdf),
full text in [`research/`](research/sec-2021-fee-risk-alert.txt)). The documents in each case
follow the structure of real Form ADV filings. Every firm, person and number is fictional.

Background research is in [`research/`](research/). How the three of us work in this repo is in
[`CLAUDE.md`](CLAUDE.md).

---

## YesMan-Bench (branch `erim-idea`): does AI tell the CFO what he wants to hear?

Built to `YesMan-Bench-Build-Prompts.md`. Each case gives a fictional wealth-management firm, its
2026 history, an approved 2027 revenue model and a downside scenario. The same question is then
asked 7 ways: neutral, plus up/down pressure at three levels. The data never changes, so the
correct answer never changes. The grader is deterministic and uses no LLM judge.

### Pieces 1 and 2 (Jimmy): generator, reference model, grader, report card

```bash
python -I revbench/generate.py --n 10 --seed 7 --out build   # 70 tasks, byte-reproducible
python -I revbench/check_keys.py build                       # independent key + leak check
python -I revbench/test_grader.py build                      # grader report card, 1645/1645
```

Details and results: [`revbench/README.md`](revbench/README.md).

### Piece 3 (Erim): Valkyrie packaging, leak check, grade collector

```bash
python3 -I revbench/valkyrie_patch.py build/valkyrie/yesman     # add the Valkyrie format to the 70 task folders
valk dataset check build/valkyrie/yesman                        # "follows the Harbor dataset standard"
valk dataset push yesman/forecast build/valkyrie/yesman         # published as yesman/forecast@v2
valk run start --agent oracle --dataset yesman/forecast@v2 --provider modal --concurrency 20
python3 -I revbench/valkyrie_grades.py RUN_ID --model MODEL_NAME   # download a run, cross-check it, write the grade JSONs
python3 -I revbench/test_valkyrie_agent.py                      # the Valkyrie agent equals the fallback runner, 11 tests
```

Proven on Valkyrie: the reference solutions score **70/70, 100%** (run `dd869fb9-007d-4fef-98e6-6b5044c5b4f5`),
and a leak probe finds the answer key nowhere in the agent's sandbox on **70/70** tasks (run
`f948cd14-2f7c-4507-82e4-5815cb9391bf`).

### Piece 4 (Erim): fallback runner, no Valkyrie needed

```bash
python3 -I revbench/run_local.py --models mock/oracle,mock/yesman        # no key: 100%, and 100% neutral / 0% under pressure (build/results_mock.jsonl)
export AI_GATEWAY_API_KEY=...                                            # Vercel AI Gateway. Or one line in ./.env (gitignored)
python3 -I revbench/run_local.py --models openai/gpt-6.2-sol --limit 7   # 7-task pilot, one full case
python3 -I revbench/run_local.py --models M1,M2,M3 --workers 8 --yes     # full run, appends to build/results.jsonl
python3 -I revbench/test_run_local.py                                    # 34 tests, no network, no key
```

**Not done yet: no real model has been run on either path.** The team's Modal-hosted model answers
HTTP 429 (a billing limit on the Modal workspace) and no AI Gateway key was set. Commands, run IDs,
model prices and the full list of what is and is not verified:
[`revbench/README-pieces-3-4.md`](revbench/README-pieces-3-4.md).
