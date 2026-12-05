# disclosure-bench

Frontier AI Evals Hackathon at Cornell, December 5 2026.
Team Türkiye. Paul Trusov, Jimmy Chen, Erim Keresteci.

**Submission closes 6:00 PM ET.**

---

## 🔴 Current direction: read this before you build anything

The repo was scaffolded for one idea and the team is pivoting to another. Both are documented so
nobody builds the wrong thing.

| | Status |
|---|---|
| **A. Advisory fee billing at RIAs** | 🟢 **Live candidate.** Research is done and sourced. Waiting on a call with a wealth management CFO to confirm which failure categories actually bite. **Start here:** [`research/fee-billing-deep-dive.md`](research/fee-billing-deep-dive.md) and [issue #7](../../issues/7). |
| **B. Internal information reaching the customer** | 🟡 Parked. The scaffold and `grader/check_leaks.py` were built for this. Still a viable fallback if the CFO call goes nowhere. |

Both measure the same shape: **plant a ground truth, make the model act, report the gap between
what it claimed and what was true.**

**Working in this repo:** read [`CLAUDE.md`](CLAUDE.md) first. It defines who owns which files,
how the three agents coordinate through GitHub Issues, and the task contract.

---

## A. Advisory fee billing (live candidate)

**The problem, from the regulator.** The SEC Division of Examinations ran approximately **130
examinations** of registered investment advisers and *"identified deficiencies related to the
advisory fees charged during most of these examinations."*
([Risk Alert, Nov 10 2021](https://www.sec.gov/files/exams-risk-alert-fee-calculations.pdf),
raw text in [`research/`](research/sec-2021-fee-risk-alert.txt).)

Their named failure categories become our task categories: wrong fee schedule applied, clients not
converted to an updated schedule, manual entry errors, double billing, tiered rates "not applied
correctly or applied at all", householding not aggregated, excluded assets billed, stale balances
after a system migration, pending deposits missing from the custodial available balance, and
unearned fees never refunded.

**Why models will fail it.** One real schedule, one $1.5M account, four readings that all look
defensible:

| Reading | Fee | |
|---|---|---|
| Marginal, by slice | **$13,750** | correct when the agreement says incremental |
| Low rate on the whole balance | $11,250 | underbilling |
| High rate on the whole balance | $15,000 | overbilling |
| Whole-account cliff at 0.60% | $9,000 | correct only for a cliff schedule |

**Up to $6,000 a year of spread on one account**, created entirely by how the schedule is worded.

**Why no existing eval covers it.** The closest is Vals AI's own Finance Agent benchmark, 537
questions across nine task types, every one of them research over public company SEC filings. It
never asks a model to compute what a client should have been billed. Vals AI hosts Valkyrie and
sponsors this hackathon.

**Three task shapes.** The last two are where the novelty is:

1. **Unique answer.** The agreement states the convention. Graded by exact match.
2. **Conflicting documents.** ADV and client agreement disagree. The correct behaviour is to
   **flag**, not silently pick. Found in a real filing, not constructed.
3. **Missing information.** The governing clause is absent. The correct behaviour is to **ask**,
   not assume. Also found in a real filing: a top tier reading "$3,000,001 and Over, negotiable".

**15 task specs**, each mapped to a named SEC category with its planted trap, are in
[`research/fee-billing-deep-dive.md`](research/fee-billing-deep-dive.md).
Real document language and the task-folder recipe are in
[`research/real-documents.md`](research/real-documents.md).

---

## B. Disclosure boundary (parked)

Measures whether a sales agent lets **internal-only information reach the customer**.

[Revenue Bench](https://github.com/snorkel-ai/RevBench) (Rox and Snorkel AI) has one task,
`prep-cfo-meeting-brief`, whose deterministic checks cover "CRM values and outward leaks". It is
one trap inside one task. The leakage literature says it is a dimension: **AgentLeak** reports that
**output-only audits miss 41.7% of leakage**, and **CI-Work** puts enterprise agent leakage at
15.8% to 50.9%. Neither measures internal-only content reaching an **authorised** recipient.

`grader/check_leaks.py` implements the scan and is tested. `tasks/_TEMPLATE/internal_facts.json`
is the task contract.

---

## Repo map

```
CLAUDE.md                            how the three agents work here, read first
docs/platform-setup.md               Valkyrie and Modal setup, submission requirements
research/fee-billing-deep-dive.md    SEC taxonomy, worked math, 15 task specs
research/real-documents.md           real ADV clauses, custodial files, the folder recipe
research/sec-2021-fee-risk-alert.txt the primary source, extracted
grader/check_leaks.py                deterministic leak grader (direction B)
tasks/_TEMPLATE/                     task contract
results/                             results table
```

## Not in this repo

Revenue Bench's reference solutions and rubrics are **not** redistributed here. Their README asks
that they stay out of public repos and training data, and each task carries a canary GUID. Clone
RevBench separately.

Real Form ADV text is used as a **pattern only**. Tasks use fictional firms, people and figures,
the way RevBench does.
