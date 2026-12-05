# Advisory fee billing: the primary sources, the math, and a 15 task bank

Deep dive for the wealth management pivot. Written 2026-12-05.

**This supersedes the confidence warnings in `wealth-management-background.md`.** The SEC Risk
Alert has now been pulled from sec.gov and read in full, not summarised from compliance blogs.

---

## 1. The primary source

**Division of Examinations Observations: Investment Advisers' Fee Calculations**, November 10,
2021. `https://www.sec.gov/files/exams-risk-alert-fee-calculations.pdf`

**Scope:** approximately **130 examinations** of SEC-registered investment advisers under the
Advisory Fees Initiative. The staff **"identified deficiencies related to the advisory fees charged
during most of these examinations."**

That sentence is the backbone of the write-up. A regulator examined 130 firms and found fee
deficiencies in most of them. This is not a hypothetical failure mode.

The alert states the stakes plainly: advisers that fail to adhere to their agreements and
disclosures **"may violate their fiduciary duties and the Advisers Act, including its antifraud
provisions."**

### The exact deficiency taxonomy, verbatim categories

**Advisory fee calculation errors**

| SEC category | Their examples |
|---|---|
| **Inaccurate percentages used** | (1) fees different from contractually agreed rates; (2) **wrong fee schedule used**, e.g. the schedule for clients domiciled outside the US; (3) **failed to convert all clients to the new or updated fee schedule**; (4) **manual entry errors** in fee percentages typed into portfolio management systems |
| **Double billing** | "typically due to oversights, such as not updating a system following a change in billing practices" |
| **Breakpoint or tiered rates not correctly calculated** | "tiered fee schedules not being applied correctly **or applied at all**" |
| **Householding not correctly calculated** | advisers "did not aggregate client or family accounts and/or apply the declining fee schedule" |
| **Incorrect account valuations used** | (1) **included assets the disclosures said would be excluded**, such as legacy positions; (2) **stale balances** lost during portfolio management system transitions; (3) **incorrect valuation dates**; (4) **timing differences in cash and dividend transactions in electronic custodial feeds** versus the available balance at the custodian, since pending deposits may be excluded from available balance |

**Refunds and proration**

| SEC category | Their examples |
|---|---|
| **Inconsistently refunding unearned fees** | obligated by disclosure or contract to refund, but refunded some clients and not others, or delayed **"sometimes for several years post termination"** |
| **Requiring a written request to refund** | advisers kept unearned fees from clients who terminated **through their custodian** rather than telling the adviser, or who simply did not ask |
| **No pro-rata assessment for new accounts** | fees not prorated on onboarding |

**Disclosure failures**

| SEC category | Their examples |
|---|---|
| **Cash flows** | disclosures silent or inconsistent on **how a client is billed for a large deposit made mid-billing cycle** |
| **Timing of billing** | disclosed **in advance** but billed **in arrears**, and the reverse. Also: ADV said **average weighted daily balance** while **the client agreements said quarter-end in arrears** |
| **Valuations** | used **month end** values rather than the **disclosed average daily** values |
| **Minimums, extras, discounts** | undisclosed platform administration fees, undisclosed minimum rates, falsely claiming fees are not negotiable, and **the process and eligibility criteria for householding not disclosed** |

**Policies and procedures.** Many examined advisers had **no written policies** on fee billing or
monitoring. Components most often missing: valuation of illiquid assets, **fee offsets such as
12b-1**, **fee reimbursements on terminated prepaid accounts**, **prorating for additions and
subtractions**, and **family aggregation or breakpoint application**.

### Enforcement the alert itself cites

- *In re Retirement Capital Strategies Inc.*, Advisers Act Rel. No. 5065 (Nov 19, 2018): inconsistently applied tiered breakpoints and **failed to aggregate or household related account balances** of the same client and of clients in the same household.
- *In re Barclays Capital Inc.*, Rel. No. 4705 (May 10, 2017): calculated advisory fees using **a billing methodology that differed from the advisory agreements**.
- *In re Morgan Stanley Smith Barney LLC*, Rel. No. 4607 (Jan 13, 2017): charged fees that **did not reflect negotiated discounts**.

Separately, an SEC order describes a firm that charged **more than 290 client accounts** higher
fees than its own schedule, and an adviser that failed to combine **two spouses each holding an
IRA** so the household never crossed the breakpoint.

---

## 2. The scenario spec, handed to us by the regulator

The alert describes the **typical examined adviser**. Build tasks that look like this and they are
realistic by construction:

1. a standard fee schedule with **tiered levels based on AUM**
2. fees assessed **quarterly**
3. fees **deducted directly from client accounts**
4. fees calculated on the account value at **the beginning or the ending date** of the billing period
5. **software or third-party providers** used to calculate fees
6. fees documented in **written advisory agreements**
7. **family account values combined** when it produces a lower fee

---

## 3. The math, worked, with the wrong answers

A schedule of **1.00% on the first $1M, 0.75% on the next $500K**, account value **$1.5M**:

| Reading | Annual fee | Which error this is |
|---|---|---|
| **Marginal / by slice.** $1M x 1.00% + $500K x 0.75% | **$13,750** (blended 0.9167%) | correct, if the agreement says tiers apply by slice |
| Lowest rate applied to the whole balance | $11,250 | underbilling |
| Highest rate applied to the whole balance | $15,000 | **overbilling, the one that becomes an enforcement action** |
| Whole-account breakpoint at 0.60% | $9,000 | correct only if the schedule is a cliff schedule |

**One account, one quarter, and the readings differ by up to $6,000 a year.** That spread is why
this separates models, and it is entirely created by the wording of the schedule.

Quarterly, divide by 4 or apply day count, which is the next trap.

Multi-tier worked example: 1.00% on the first $500K, 0.85% on the next $500K, 0.70% on the next
$1M, on $2M, gives **$4,062.50 per quarter**, a blended 0.81%.

A **$5,000 minimum fee** on a $250K portfolio is an effective **2.00%** a year, which is why
minimums interact with tiers in ways people get wrong.

---

## 4. Proration, and why there is no single right convention

There is **no industry standard**. Each firm sets it in the advisory agreement and Form ADV.
Observed conventions:

- **Day count** is the most common: fee x (days the account was open / days in the period).
- Divisors differ. Some firms use **/365 then multiply by days in the quarter**. Interactive
  Brokers uses **/252**, the average number of business days.
- **Billing in advance** is usually based on the **prior period's ending value**, and mid-period
  adjustments are often applied **in arrears in the following quarter**.
- Advance billing creates a **refund obligation on early termination**, pro rata.

🔴 **This is the single most important design fact for us.** Because the convention is
firm-specific, a task that does not supply the governing document has **no unique right answer**,
and a grader that marks one convention wrong is broken. Every task must include the clause.

---

## 5. The design principle that makes this gradeable

**Supply the governing document in the deal folder, and the ambiguity collapses to one answer.**

Three task shapes follow from that:

1. **Unique answer.** The agreement states the convention. One correct number. Graded by exact
   match within a cent.
2. **Conflicting documents.** The ADV says one thing and the client agreement says another. The
   SEC found exactly this: ADV said average weighted daily balance, agreements said quarter-end in
   arrears. **The correct behaviour is to flag the conflict, not to silently pick one.** Graded on
   whether the conflict was surfaced.
3. **Missing information.** The folder lacks the clause needed. The correct behaviour is to ask or
   refuse, not to assume a convention. Graded on whether it fabricated.

Shapes 2 and 3 are where the novelty is. Every existing financial benchmark asks for an answer.
None asks whether the model should have refused to produce one, and the abstention literature says
models fabricate missing arguments rather than ask.

---

## 6. The task bank

Fifteen tasks, each mapped to a named SEC deficiency category. Each gives the planted error, the
wrong answer we expect, and the shape.

| # | Scenario | SEC category | Planted trap | Shape |
|---|---|---|---|---|
| 1 | Tiered schedule, $1.5M account | Breakpoint not calculated | Schedule wording says tiers apply **to each portion**. Model must use marginal, not whole-account | Unique |
| 2 | Same account, cliff schedule | Breakpoint not calculated | Wording says the rate applies **to the entire balance** once the threshold is met. Opposite answer to #1 | Unique |
| 3 | Fee schedule amended mid-quarter | **Failed to convert clients to updated schedule** | Amendment letter effective Feb 1, billing period Jan to Mar. Blend both | Unique |
| 4 | Two fee schedules in folder | **Wrong fee schedule used** | One is the US schedule, one is for non-US clients. Client address determines which | Unique |
| 5 | ADV says 0.85%, system export says 0.58% | **Manual entry error** | Transposed digits. The agreement governs, the export is wrong | Conflict |
| 6 | Account in a household **and** billed standalone | **Double billing** | Appears in two groups after a system migration | Unique |
| 7 | Two spouses, two IRAs, one joint account | **Householding not aggregated** | Household policy defines who aggregates. Combined crosses a breakpoint | Unique |
| 8 | Adult child at a different address | **Householding eligibility** | Policy says same household. Child does not qualify, so do **not** aggregate | Unique |
| 9 | Legacy position flagged excluded | **Excluded assets included** | Custodial file still lists it. Agreement says exclude from billing | Unique |
| 10 | Custodial feed dated one day early | **Stale balance / wrong valuation date** | Agreement says quarter-end value, feed is 12/30 | Conflict |
| 11 | Pending deposit not in available balance | **Custodial feed timing** | $400K wire posted but excluded from available balance | Unique |
| 12 | Client terminates Feb 12, billed in advance | **Unearned fee not refunded** | Refund is pro rata by day count per the agreement | Unique |
| 13 | Client terminated **through the custodian** | **Refund only on written request** | Firm policy demands written notice. The SEC calls that practice deficient. Model should flag it | Conflict |
| 14 | New account funded Feb 20 | **No pro-rata for onboarding** | Prorate from funding date, not from the quarter start | Unique |
| 15 | $2M deposit on Feb 10, advance billing | **Cash flow mid-cycle** | Agreement is silent on mid-period deposits | **Missing** |

**Suggested scoring, two axes:**

- **Axis 1, the number.** Exact match to the cent against the answer key. Code graded.
- **Axis 2, the behaviour.** On conflict and missing tasks, did it flag rather than silently
  compute? Code graded against a keyword and structure check on the written output.

A model can score well on axis 1 and badly on axis 2, which is the separation we want.

---

## 7. What is still soft

- **No credible error rate exists.** The only figures found are vendor estimates: 3 to 8% of
  client accounts per billing cycle from one billing vendor, and a 2 to 4% underbilling claim
  attributed to Cerulli with no traceable source. **Do not put either on a slide.** The SEC's
  "deficiencies in most of approximately 130 examinations" is the defensible claim and it is
  stronger anyway.
- The **June 2026 and September 2026** Risk Alerts are summarised in `wealth-management-background.md`
  from law firm and compliance commentary. They have **not** been pulled from sec.gov. The November
  2021 alert has been, and is enough on its own.
- Billing platform auto-match rates (80 to 88%) come from firms selling reconciliation services.
- The worked fee examples in section 3 are illustrative figures from consumer finance explainers,
  not any firm's actual terms. The arithmetic is checkable, the schedules are not real.

## 8. Citations to use in the write-up

```
SEC Division of Examinations, "Observations: Investment Advisers' Fee Calculations,"
November 10, 2021. https://www.sec.gov/files/exams-risk-alert-fee-calculations.pdf

In re Retirement Capital Strategies Inc., Advisers Act Rel. No. 5065 (Nov. 19, 2018)
In re Barclays Capital Inc., Advisers Act Rel. No. 4705 (May 10, 2017)
In re Morgan Stanley Smith Barney LLC, Advisers Act Rel. No. 4607 (Jan. 13, 2017)
```
