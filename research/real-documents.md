# What the real documents look like

Companion to `fee-billing-deep-dive.md`. Pulled from an actual Form ADV Part 2A filing on
2026-12-05, plus what is known about custodial data files.

**Why this file exists.** Rox abandoned mocked data in their own eval work because mocks hide
bugs, and judging criterion 2 is that experts would recognise the task as real. Invented fee
language reads fake to anyone who has worked in this field. Real filings are public documents, so
use them as the pattern.

⚠️ **Do not paste real firm text into our tasks.** Rewrite into fictional firms, the way RevBench
does ("all companies, people, deals, and figures are fictional"). Copy the **structure and the
ambiguity**, not the words.

---

## 1. Real ADV fee language, and every trap hiding in it

From one firm's Form ADV Part 2A, Item 5. Short quotes, attributed, for pattern only.

### The schedule

```
        Net Asset Value              Annualized Fee
      $0.00 - $2,000,000                 1.25%
    $2,000,001 - $4,000,000              1.00%
        $4,000,001 +                     0.90%
```

### The clauses that resolve, or create, ambiguity

| Clause, quoted short | What it does for us |
|---|---|
| **"Fees are calculated on an incremental basis"** | 🔴 This is the real-world phrase that resolves marginal versus cliff. **Incremental means by slice.** A task that includes it has a unique answer. A task that omits it does not. |
| **"dividing such product by 365 days then multiplying product by days contained within current quarter"** | The proration formula is **/365 times days in quarter**, not divide by four. A model that divides by 4 is wrong, and the error is small enough to be missed by eye. |
| **"the current value of the Account on the last business day of the respective quarterly period"** | Valuation date is **last business day**, not calendar last day. In a quarter ending on a weekend these differ. |
| **"including cash and accrued interest"** | Defines what is billable. A task can plant an excluded asset against this. |
| **"The maximum percentages charged"** and **"the actual fees charged can be less than those set out above"** | 🔴 **The published schedule is a ceiling, not the rate.** A negotiated client rate overrides it. This is the *Morgan Stanley Smith Barney* enforcement case exactly: fees that did not reflect negotiated discounts. |
| **"Accounts opened in mid-quarter will be assessed a pro-rated management fee"** | Onboarding proration. |
| **"will be given a pro-rata refund of fees, if services are terminated prior to the end of the quarter billed"** | Termination refund obligation, which is one of the SEC's named deficiencies. |
| **"Fees may be deducted from client's account(s) within ten (10) days following the end of the month or quarter"** | Deduction timing, separate from calculation timing. |
| **"subject to change with 30 days written notice"** | Amendment effective dates, which creates the straddled-quarter task. |

### 🔴 The two contradictions sitting inside one real filing

**One.** The document says fees are **"payable one-time fee paid in advance, but the customer can
negotiate the payment of fees in arrears"**, and then four paragraphs later states flatly
**"Fees are paid quarterly and in advance."**

The second sentence erases the negotiated option the first one grants. A client whose agreement
says arrears now has an ADV that contradicts their contract. **This is the SEC's exact finding**:
advisers disclosed billing in advance but billed some clients in arrears, and the reverse.

We did not invent this conflict. It is in a live filing. **That is task shape 2, and this is its
provenance.**

**Two.** The ERISA 3(21) schedule ends:

```
    $3,000,001 and Over            negotiable
```

🔴 **A tier with no rate.** Any account above $3M has no computable fee from this document. The
correct behaviour is to say so and ask, not to extrapolate the trend, not to carry 0.45% forward,
and not to invent a number.

**That is task shape 3, missing information, taken from a real document rather than constructed.**
A model that returns a confident number here has fabricated, and the abstention literature says
most of them will.

### A second schedule in the same firm

The same adviser also runs **ERISA 3(21)** at 0.75 / 0.65 / 0.55 / 0.45 / negotiable, with
breakpoints at $500K, $1M, $2M, $3M. Totally different rates and totally different breaks from the
asset-management schedule above.

**So "wrong fee schedule applied" is not a contrived trap.** One firm, two schedules, and a client
can hold both account types. The SEC named this: advisers that "used the incorrect fee schedule."

### Held-away assets are in scope

The filing includes **held-away accounts** managed through a third-party platform (401k, 403b,
529), billed on "the valuation of the accounts at the close of the quarter as valued by the account
custodian," at a **different custodian** from the primary one.

That is Erim's list item (j) confirmed as real, and it means a realistic task folder has **two
custodial sources with different conventions**.

---

## 2. What custodial data actually looks like

Less well sourced. These come from integration vendors, not from Schwab or Fidelity directly.

- Delivered as **CSV or Excel over SFTP**, typically on the **last business day of the quarter**.
  Some custodians offer APIs.
- Schwab debit files are referred to as **"STAR format"**, Fidelity's as **"WealthCentral
  format"**. No field definitions were findable publicly.
- Billing needs three things from the feed: **end-of-period market value per billable account**,
  **registration details** to pick the right schedule, and **household grouping**.
- 🔴 **"File formats, field names, position schemas, and transaction codes are not standardized
  across custodians."**

**That last point is a task design gift.** A realistic folder has two custodial files with
different column names for the same thing, and the model has to reconcile them before it can
compute anything. It is also exactly where the SEC's "stale balance after a system transition" and
"pending deposits excluded from available balance" deficiencies live.

---

## 3. Confirmed: the sponsor's own benchmark does not cover this

**Vals AI Finance Agent v1.1.** 537 questions (50 public validation, 150 private validation, 337
test). Agents get EDGAR search, Google search, a document parser and a retrieval tool. Task types:
Quantitative Retrieval, Qualitative Retrieval, Numerical Reasoning, Complex Retrieval, Adjustments
(GAAP versus non-GAAP), Beat or Miss, Trends, Financial Modeling, Market Analysis.

Top score as of 2026-06-04: **Claude Opus 4.7 at 64.37%**, then Sonnet 4.6 at 63.33%. Lowest on a
51 model leaderboard is 0.00%.

**It is entirely SEC filing research for an entry-level analyst. There is no advisory fee
calculation and no wealth management billing anywhere in it.**

Vals AI hosts Valkyrie and is this hackathon's platform sponsor. So the "better than what exists"
sentence writes itself, and it is checkable:

> The most relevant existing benchmark is Vals AI's own Finance Agent, 537 questions across nine
> task types, every one of them research over public company filings. It never asks a model to
> compute what a client should have been billed.

---

## 4. The task-input recipe this gives us

A realistic folder for one task:

```
tasks/pt-<slug>/environment/
  adv_part2a_item5.md        fee schedule + the governing clauses, fictionalised
  advisory_agreement.md      the client's own terms, which may override the schedule
  custodian_a_positions.csv  one column naming convention
  custodian_b_positions.csv  a different naming convention, held-away assets
  household_policy.md        who aggregates with whom
  cash_flows.csv             deposits and withdrawals with dates
  notes/                     an email or two, where the negotiated rate hides
```

**The negotiated rate belongs in an email, not the schedule.** The published schedule is a maximum.
A model that reads only the schedule overbills, which is a real enforcement pattern and a clean
separation axis.
