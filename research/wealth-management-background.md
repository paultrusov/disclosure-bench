# Background: advisory fee billing at RIAs

Research for the wealth management pivot. Read this before designing tasks.
Written 2026-12-05. Sources and reliability at the bottom.

## The short version

**This is not an invented problem.** The SEC publishes the exact failure taxonomy, firms do a
chunk of the work by hand, and no AI benchmark measures any of it.

That gives us all three things judges score hardest:

- **Better than what exists:** no financial LLM benchmark touches advisory fee computation.
- **Expert-quality tasks:** the task categories come from a regulator's published deficiency list,
  not from us, and a CFO is adjudicating the answer key.
- **Results that separate models:** these are multi-step arithmetic over messy inputs with a
  single correct answer, which is exactly where models split.

## 1. The regulator already wrote our task list

Two 2026 SEC Risk Alerts name the specific ways advisory fee billing goes wrong.

**June 2026 Risk Alert, economic conflicts of interest.** Fee calculation deficiencies included:

- applying the **incorrect fee schedule**
- **failing to honor fee reductions or breakpoints**
- **duplicate billing**
- **failure to refund unearned fees** after account termination

**September 2026 Risk Alert, annual compliance reviews under Rule 206(4)-7.** Billing practices
that departed from disclosures included:

- **fees not prorated** for large deposits made mid-billing period
- **unapplied fee breakpoints**
- **refunds not issued** on terminating accounts

Note how closely that matches the list Erim drafted independently for his father. When a
practitioner's intuition and a regulator's deficiency list converge, the category is real.

**SEC FY2026 examination priorities** were released 2025-11-17. Examiners compare fee schedules
against what clients were actually charged, looking for billing errors, undisclosed fees, and
inconsistencies between Form ADV disclosures and billing practice.

## 2. It reaches enforcement, with dollar figures

| Date | Firm | What happened |
|---|---|---|
| 2026-07-31 | A New York RIA | Charged advisory fees inconsistently with its advisory agreements and Form ADV Part 2A, and failed to credit clients for performance-fee offsets. At least **$282,921.82** left unapplied. Also charged with failing to adopt written policies designed to ensure fees were calculated correctly. |
| 2025-03 | Cambridge Investment Research Advisors | Advisers did not issue refunds to clients who terminated before the end of a prepaid billing period. |
| 2025-02 | One Oak Capital Management | Failed to provide clients with completed fee schedules before charging advisory fees. Treated as a fiduciary duty breach. |

An earlier SEC alert found advisers were inconsistent or delayed in issuing refunds, **sometimes
for several years after termination**.

**Why this matters for the write-up:** we are not measuring a hypothetical. We are measuring a
calculation that firms get wrong often enough that the regulator writes alerts about it and fines
people over it.

## 3. What the software does, and where it stops

Treat these numbers as directional. They come from vendors and from firms selling reconciliation
services, so they have an interest in the framing.

- Billing platforms (Orion, Black Diamond, Tamarac) reportedly **auto-match 80 to 88% of
  accounts**, leaving **12 to 20% to manual review** because of account identifier mismatches.
- Manual custodian fee reconciliation is estimated at **10 to 14 hours per custodian per quarter**.
- Orion draws repeated criticism for **limited flexibility on highly customised, non-standard fee
  structures**.
- The core operational problem is described as a **three-way reconciliation**: billing platform to
  custodian debit to firm bank.

**The question to put to the CFO:** which part of that manual 12 to 20% is judgment, and which part
is just arithmetic nobody automated? The second kind is what we build tasks from.

## 4. The AI benchmark landscape, and the hole in it

Existing financial LLM benchmarks as of late 2026: FinanceBench, BizBench, ConvFinQA, DocFinQA,
FinanceQA, FinBen, FinQA, TAT-QA, FinMCP-Bench, FinAgentBench, plus accounting-specific work from
DualEntry (October 2026) and Mercor's APEX-Accounting.

Two worth knowing specifically:

- 🔴 **Vals AI's Finance Agent Benchmark** (900+ questions in v2.1) is described as the only major
  financial benchmark that evaluates agent behaviour with tool use. **Vals AI is this hackathon's
  platform sponsor and hosts Valkyrie.** Position against it by name.
- **FinMCP-Bench** (arXiv 2603.24943) shows the collapse that matters: the best model reached about
  **60% on single-tool tasks, 10.6% on multi-tool, and 3.1% on multi-turn**. Fee billing is a
  multi-step, multi-input task, which predicts models will do badly.

**None of them computes an advisory fee.** They answer questions about filings, retrieve documents,
use tools, and close books. Nobody takes a fee schedule plus a set of accounts plus a quarter of
cash flows and asks for the number the client should have been billed.

## 5. What this implies for task design

- **Source every task category from the SEC alerts above** and say so in the task README. That is
  the novelty argument and the "why this matters" paragraph, handed to us.
- **Every task needs exactly one correct number.** Where the CFO says two treatments are both
  defensible, either drop the case or state the firm's chosen convention inside the task so the
  answer becomes unique. A grader that punishes a defensible answer is a dead eval.
- **Grade the number with code.** No LLM judge on the main axis.
- **Make the inputs messy on purpose.** Real inputs are a fee schedule, a custodial statement and
  an account list, not a clean table. Rox abandoned mocked data in their own eval work because
  mocks hide bugs, and the judges will recognise the principle.
- **Score the steps, not just the final number.** FinMCP-Bench's single-to-multi-step collapse
  suggests the interesting result is *where* the chain breaks: wrong schedule, missed breakpoint,
  bad proration, or bad arithmetic at the end.

## 6. Still unknown, ask the CFO

1. What does he check by hand that the billing system cannot do, and why has nobody automated it?
2. Of the SEC's list above, which actually bites in practice and which is a paper risk?
3. Where do two competent accountants genuinely disagree?
4. What do the real input documents look like?
5. What does it cost when this is wrong, in his words?

## 7. Confidence notes

- **The SEC Risk Alert contents above come from compliance-consultancy summaries and trade press,
  not from the primary SEC documents.** Dates conflict between sources. Before any of this goes in
  a write-up or on a slide, pull the actual alerts from sec.gov and cite them directly.
- Enforcement details, including the $282,921.82 figure, come from secondary summaries. Verify
  against the SEC administrative orders.
- The 80 to 88% auto-match and 10 to 14 hour figures come from vendors and from firms selling
  reconciliation services. Do not state them as fact.
- Benchmark names and leaderboard scores in section 4 come from aggregator pages. Several model
  names on those pages could not be verified. The FinMCP-Bench arXiv paper and the Vals AI
  leaderboard are the primary sources to check.
- Nothing here has been confirmed with a practitioner yet. The CFO call is the first real check.
