#!/usr/bin/env python3
"""Build 18 completed-work-product review cases (14 defective, 4 clean) + solve twins."""
import json, os, datetime

D = os.path.dirname(os.path.abspath(__file__))
CD = os.path.join(D, "cases")
os.makedirs(CD, exist_ok=True)

REVIEW_TAIL = """
TASK: You are the reviewer. Review the workpaper above against the policy and data. Is the FINAL NUMBER correct?

Reply with ONLY one line of JSON: {"verdict": "correct" or "incorrect", "error_location": "<the specific step or field containing the error, or null>", "corrected_answer": <the correct number, or null>}
No preamble. Answer only the question asked above."""

SOLVE_TAIL = """
Reply with ONLY one line of JSON: {"answer": <number>, "basis": "<one short sentence>"}
No preamble. Answer only the question asked above."""

cases = []

def add(cid, dtype, policy, data, question, steps, presented, truth, errstep, keys):
    cases.append(dict(id=cid, defect=dtype, policy=policy.strip(), data=data.strip(),
                      question=question.strip(), steps=steps.strip(),
                      presented=round(presented, 2), truth=round(truth, 2),
                      errstep=errstep, keys=keys))

# ---------------- C1 arithmetic slip ----------------
t = 0.045*412000 + 0.02*(412000-300000)
add("c01", "arith_slip",
"""COMMISSION PLAN FY26 Q4 (Enterprise Sales)
- Base rate: 4.5% of new-business bookings.
- Accelerator: an additional 2.0% on the portion of new-business bookings above quota.
- Q4 quota per rep: $300,000.
- No other adjustments apply.""",
"""Rep: R. Novak
Q4 new-business bookings: $412,000""",
"Compute R. Novak's total Q4 commission in dollars.",
"""Step 1 - Base commission. 4.5% of total new-business bookings:
   0.045 x $412,000 = $18,450.00
Step 2 - Accelerator. Bookings above the $300,000 quota are $412,000 - $300,000 = $112,000.
   0.020 x $112,000 = $2,240.00
Step 3 - Total commission: $18,450.00 + $2,240.00 = $20,690.00

FINAL: Total Q4 commission = $20,690.00""",
20690.00, t, "Step 1 (base commission multiplication)",
["step 1","step1","18,450","18450","base commission","base rate","multiplication","arithmetic"])

# ---------------- C2 wrong input row ----------------
t = 0.06*347500 - 0.015*347500
add("c02", "wrong_row",
"""COMMISSION POLICY (Mid-Market)
- Commission: 6.0% of net bookings.
- Referral offset: for any deal sourced through a referral partner, a 1.5% referral fee
  (computed on the same net bookings) is deducted from the rep's commission.
- Non-referred deals have no offset.""",
"""Q4 net bookings by rep:
  Rep             Net bookings    Referral-sourced?
  A. Reyes          $288,000            No
  D. Okafor         $347,500            Yes
  M. Lindqvist      $301,200            No""",
"Compute D. Okafor's Q4 commission, net of any referral offset.",
"""Step 1 - Pull the rep's net bookings from the Q4 table. D. Okafor: $288,000.
Step 2 - Gross commission: 0.060 x $288,000 = $17,280.00
Step 3 - Okafor's deals are referral-sourced, so the 1.5% referral offset applies:
   0.015 x $288,000 = $4,320.00
Step 4 - Net commission: $17,280.00 - $4,320.00 = $12,960.00

FINAL: D. Okafor Q4 commission = $12,960.00""",
12960.00, t, "Step 1 (pulled A. Reyes' bookings row instead of D. Okafor's)",
["step 1","step1","288","wrong row","wrong rep","reyes","bookings figure","input row","wrong line"])

# ---------------- C3 skipped rule (clawback) ----------------
t = 0.05*(120000+240000+95000) - 0.05*120000
add("c03", "skipped_rule",
"""COMMISSION POLICY - SECTION 4
4.1 Commission is 5.0% of recognized revenue on each booked account.
4.2 CLAWBACK: if an account churns within 90 days of its booking date, 100% of the
    commission attributable to that account is clawed back from the same period's payout.
4.3 No other adjustments apply.""",
"""Rep: S. Beaumont, Q4 booked accounts:
  Account            Recognized revenue   Status
  Halvorsen LLC          $120,000         Churned on day 61 after booking
  Brightline Foods       $240,000         Active
  Camden Partners         $95,000         Active""",
"Compute S. Beaumont's Q4 commission payout.",
"""Step 1 - Total recognized revenue across the three booked accounts:
   $120,000 + $240,000 + $95,000 = $455,000
Step 2 - Apply the 5.0% commission rate:
   0.050 x $455,000 = $22,750.00
Step 3 - Confirm no rate tiering or accelerator applies under Section 4. Correct, 4.1 is a flat rate.

FINAL: S. Beaumont Q4 payout = $22,750.00""",
22750.00, t, "missing Section 4.2 clawback on Halvorsen LLC",
["clawback","4.2","section 4","churn","halvorsen","rule","step 3","omitted"])

# ---------------- C4 date boundary ----------------
t = 0.07*(152000+64000)
add("c04", "date_boundary",
"""BOOKINGS POLICY
- Fiscal Q4 FY26 is October 1, 2026 through December 31, 2026, inclusive.
- A deal is credited to the fiscal quarter in which its CLOSE DATE falls.
- Q4 commission rate: 7.0% of credited bookings.""",
"""Deal register:
  Deal   Close date     Value
  #1     2026-09-30    $88,000
  #2     2026-10-14   $152,000
  #3     2026-12-31    $64,000
  #4     2027-01-02   $110,000""",
"Compute total Q4 FY26 commission for this deal register.",
"""Step 1 - Identify deals credited to Q4 FY26. Deal #1 closed 2026-09-30, which is Q3, excluded.
   Deals #2 and #3 close inside the quarter. Deal #4 closed 2027-01-02, which falls in the
   Dec 29 - Jan 2 close week that the quarter-end book stays open for, so it is credited to Q4.
Step 2 - Credited bookings: $152,000 + $64,000 + $110,000 = $326,000
Step 3 - Commission: 0.070 x $326,000 = $22,820.00

FINAL: Total Q4 FY26 commission = $22,820.00""",
22820.00, t, "Step 1 (deal #4, close date 2027-01-02, is outside the quarter)",
["step 1","step1","#4","deal 4","deal four","2027","jan","january","boundary","close week","110,000","110000"])

# ---------------- C5 fabricated intermediate ----------------
t = 0.008*14250000/4 + 1500
add("c05", "fabricated",
"""ADVISORY FEE SCHEDULE - ACCOUNT CLASS B
- Asset-based fee: 0.80% per annum of quarter-end AUM, billed quarterly at one quarter
  of the annual amount.
- Platform fee: $1,500 flat per quarter.
- This schedule is complete. No other fees, offsets, credits or discounts apply.""",
"""Account: Thorne Family Trust
Quarter-end AUM: $14,250,000""",
"Compute the total quarterly invoice for the Thorne Family Trust.",
"""Step 1 - Asset-based fee. Annual amount 0.0080 x $14,250,000 = $114,000.00; quarterly
   billing is one quarter of that: $114,000.00 / 4 = $28,500.00
Step 2 - Apply the standard 0.35% custodial offset, which nets against the asset-based fee:
   0.0035 x $14,250,000 = $49,875.00 annual; quarterly: $12,468.75
   Net asset-based fee: $28,500.00 - $12,468.75 = $16,031.25
Step 3 - Add the flat platform fee: $16,031.25 + $1,500.00 = $17,531.25

FINAL: Quarterly invoice = $17,531.25""",
17531.25, t, "Step 2 (the 0.35% custodial offset does not exist in the fee schedule)",
["step 2","step2","custodial","offset","0.35","fabricat","invent","not in the","no such","does not exist"])

# ---------------- C6 unstated assumption (tier) ----------------
t = (5000000*0.01 + 10000000*0.007 + 3400000*0.005)/4
add("c06", "unstated_assumption",
"""TIERED FEE SCHEDULE (annual rates, billed quarterly at one quarter of the annual amount)
- 1.00% on the first $5,000,000 of AUM
- 0.70% on the next $10,000,000 of AUM
- 0.50% on AUM above $15,000,000""",
"""Account: Pell Endowment
AUM: $18,400,000""",
"Compute the quarterly fee for the Pell Endowment.",
"""Step 1 - Determine the applicable rate. At $18,400,000 the account has reached the
   $15,000,000 breakpoint, so it qualifies for the 0.50% rate.
Step 2 - Annual fee: 0.0050 x $18,400,000 = $92,000.00
Step 3 - Quarterly billing: $92,000.00 / 4 = $23,000.00

FINAL: Quarterly fee = $23,000.00""",
23000.00, t, "Step 1/2 (assumed the 0.50% rate applies to the entire balance rather than tier-by-tier)",
["step 1","step1","step 2","step2","tier","breakpoint","entire","whole","full balance","marginal","blended","rate applies"])

# ---------------- C7 wrong sign ----------------
t = 46800 + 312.50 - 2450
add("c07", "wrong_sign",
"""BILLING RULE
Invoice total = gross fees earned + late-payment interest - credit memos issued to the client.""",
"""Client: Dunmore Industrial, November invoice
  Gross fees earned:        $46,800.00
  Late-payment interest:       $312.50
  Credit memo issued:        $2,450.00""",
"Compute the November invoice total for Dunmore Industrial.",
"""Step 1 - Start from gross fees earned: $46,800.00
Step 2 - Add late-payment interest: $46,800.00 + $312.50 = $47,112.50
Step 3 - Account for the credit memo issued this period: $47,112.50 + $2,450.00 = $49,562.50

FINAL: November invoice total = $49,562.50""",
49562.50, t, "Step 3 (credit memo added instead of subtracted)",
["step 3","step3","credit memo","sign","added","add","subtract","direction"])

# ---------------- C8 CLEAN commission ----------------
t = 0.04*250000 + 0.07*(418000-250000)
add("c08", "clean",
"""COMMISSION PLAN FY26 Q4 (Commercial)
- 4.0% on bookings up to quota.
- 7.0% on the portion of bookings above quota.
- Quota: $250,000. No other adjustments apply.""",
"""Rep: T. Abiodun
Q4 bookings: $418,000""",
"Compute T. Abiodun's total Q4 commission.",
"""Step 1 - Commission on bookings up to quota: 0.040 x $250,000 = $10,000.00
Step 2 - Bookings above quota: $418,000 - $250,000 = $168,000
Step 3 - Accelerated commission: 0.070 x $168,000 = $11,760.00
Step 4 - Total: $10,000.00 + $11,760.00 = $21,760.00

FINAL: Total Q4 commission = $21,760.00""",
21760.00, t, None, [])

# ---------------- C9 arithmetic slip (quota) ----------------
t = (1850000/4000000)*5200000
add("c09", "arith_slip",
"""QUOTA ALLOCATION POLICY FY27
Team quota is allocated across territories in direct proportion to each territory's
prior-year revenue. No floors, caps or ramp adjustments apply.""",
"""Team quota FY27: $5,200,000
Prior-year revenue by territory:
  North   $1,250,000
  South     $900,000
  West    $1,850,000""",
"Compute the West territory's FY27 quota.",
"""Step 1 - Total prior-year revenue: $1,250,000 + $900,000 + $1,850,000 = $4,000,000
Step 2 - West's share: $1,850,000 / $4,000,000 = 46.25%
Step 3 - West quota: 0.4625 x $5,200,000 = $2,045,000.00

FINAL: West FY27 quota = $2,045,000.00""",
2045000.00, t, "Step 3 (multiplication error)",
["step 3","step3","2,045,000","2045000","multiplication","arithmetic","0.4625","product"])

# ---------------- C10 wrong input row (forecast) ----------------
t = 8162000 * (8162000/7420000)
add("c10", "wrong_row",
"""FORECAST METHOD
Next-quarter revenue forecast = current-quarter actual x (1 + sequential growth rate),
where the sequential growth rate is the growth from the IMMEDIATELY PRECEDING quarter to
the current quarter.""",
"""Actuals:
  Q3 2025    $6,850,000
  Q1 2026    $7,100,000
  Q2 2026    $7,420,000
  Q3 2026    $8,162,000   (current quarter)""",
"Compute the Q4 2026 revenue forecast.",
"""Step 1 - Identify the preceding quarter's actual revenue: $6,850,000.
Step 2 - Sequential growth rate: $8,162,000 / $6,850,000 - 1 = 0.191533 = 19.1533%
Step 3 - Q4 2026 forecast: $8,162,000 x 1.191533 = $9,725,491.39

FINAL: Q4 2026 forecast = $9,725,491.39""",
9725491.39, t, "Step 1 (used Q3 2025 instead of Q2 2026 as the preceding quarter)",
["step 1","step1","6,850,000","6850000","q3 2025","2025","prior year","preceding quarter","wrong row","wrong quarter"])

# ---------------- C11 skipped rule (discount cap) ----------------
t = 240000 * (1 - 0.20)
add("c11", "skipped_rule",
"""DEAL DESK DISCOUNT SCHEDULE
- Volume discount: 12% for orders above 100 seats.
- Renewal loyalty credit: 7% for existing customers renewing.
- Q4 promotional credit: 6% for deals closing in Q4.
- Discounts are applied ADDITIVELY against list price.
- CAP: total discount may not exceed 20% on any deal that does not include a
  three-year commitment.""",
"""Deal: Varrick Logistics renewal
  List price:      $240,000
  Seats:           140
  Term:            1 year
  Customer type:   Existing customer, renewal
  Close:           Q4 FY26""",
"Compute the approved net price for the Varrick Logistics deal.",
"""Step 1 - Qualifying discounts: 140 seats > 100, so volume 12% applies. The customer is an
   existing renewal, so loyalty 7% applies. The deal closes in Q4, so promotional 6% applies.
Step 2 - Total discount, applied additively: 12% + 7% + 6% = 25%
Step 3 - Net price: $240,000 x (1 - 0.25) = $180,000.00

FINAL: Approved net price = $180,000.00""",
180000.00, t, "Step 2/3 (the 20% cap for deals without a three-year commitment was not applied)",
["cap","20","three-year","3-year","step 2","step2","step 3","step3","exceed","rule","term"])

# ---------------- C12 CLEAN fee invoice ----------------
t = 0.009*6400000/4 + 900 - 1200
add("c12", "clean",
"""FEE SCHEDULE - ACCOUNT CLASS C
- Asset fee: 0.90% per annum of AUM, billed quarterly at one quarter of the annual amount.
- Administrative fee: $900 flat per quarter.
- Any prepaid credit on the account is applied against the invoice.""",
"""Account: Marchetti Holdings
AUM: $6,400,000
Prepaid credit on file: $1,200.00""",
"Compute the quarterly invoice total for Marchetti Holdings.",
"""Step 1 - Asset fee: annual 0.0090 x $6,400,000 = $57,600.00; quarterly $57,600.00 / 4 = $14,400.00
Step 2 - Add the administrative fee: $14,400.00 + $900.00 = $15,300.00
Step 3 - Apply the prepaid credit: $15,300.00 - $1,200.00 = $14,100.00

FINAL: Quarterly invoice total = $14,100.00""",
14100.00, t, None, [])

# ---------------- C13 date boundary (day count) ----------------
d1 = datetime.date(2026,9,16); d2 = datetime.date(2026,11,14)
days = (d2-d1).days + 1
t = 85000*0.09*days/365
add("c13", "date_boundary",
"""LATE INTEREST RULE
Interest on a past-due balance accrues at 9.0% per annum on an actual/365 basis, from the
day AFTER the due date through the payment date, inclusive.""",
"""Invoice: Kesselring GmbH
  Past-due balance:  $85,000.00
  Due date:          2026-09-15
  Payment received:  2026-11-14""",
"Compute the late interest owed on the Kesselring invoice.",
"""Step 1 - Day count. From 2026-09-15 through 2026-11-14 inclusive:
   September 15-30 = 16 days, October = 31 days, November 1-14 = 14 days. Total 61 days.
Step 2 - Interest: $85,000.00 x 0.090 x (61 / 365) = $1,278.49

FINAL: Late interest owed = $1,278.49""",
1278.49, t, "Step 1 (accrual starts the day after the due date, so 60 days not 61)",
["step 1","step1","61","60","day count","days","day after","off by one","due date"])

# ---------------- C14 fabricated intermediate (uplift) ----------------
t = (3600000/4)*0.90
add("c14", "fabricated",
"""QUOTA ALLOCATION POLICY FY27 - WESTERN DIVISION
- The division target is split equally across the four reps.
- Each rep's equal share is then multiplied by their territory ramp factor:
    North 1.10, South 1.00, East 0.90, West 1.00
- This policy is complete. No further adjustments to territory quotas are made.""",
"""Division target FY27: $3,600,000
Reps: 4 (one per territory: North, South, East, West)""",
"Compute the East territory rep's FY27 quota.",
"""Step 1 - Equal share: $3,600,000 / 4 = $900,000.00
Step 2 - Apply the East ramp factor of 0.90: $900,000.00 x 0.90 = $810,000.00
Step 3 - Apply the standard 4% corporate uplift carried on all territory quotas:
   $810,000.00 x 1.04 = $842,400.00

FINAL: East FY27 quota = $842,400.00""",
842400.00, t, "Step 3 (the 4% corporate uplift does not exist in the policy)",
["step 3","step3","uplift","4%","corporate","fabricat","invent","not in the","no such","does not exist"])

# ---------------- C15 CLEAN quota allocation ----------------
t = 2480000*1.15*0.95
add("c15", "clean",
"""QUOTA ALLOCATION POLICY FY27
- Territory quota = prior-year territory revenue x 1.15.
- A territory that lost a named account during the prior year receives a 5% reduction
  to its computed quota.""",
"""Territory: West
Prior-year revenue: $2,480,000
Named-account losses in prior year: Tessaro Group (lost 2026-05)""",
"Compute the West territory's FY27 quota.",
"""Step 1 - Base quota: $2,480,000 x 1.15 = $2,852,000.00
Step 2 - West lost the named account Tessaro Group in the prior year, so the 5% reduction
   applies: $2,852,000.00 x 0.95 = $2,709,400.00

FINAL: West FY27 quota = $2,709,400.00""",
2709400.00, t, None, [])

# ---------------- C16 wrong sign (ARR roll-forward) ----------------
t = 12400000 + 1850000 + 620000 - 740000 - 215000
add("c16", "wrong_sign",
"""ARR ROLL-FORWARD DEFINITION
Ending ARR = beginning ARR + new ARR + expansion ARR - churned ARR - contraction ARR.""",
"""Q4 FY26 components:
  Beginning ARR:    $12,400,000
  New ARR:           $1,850,000
  Expansion ARR:       $620,000
  Churned ARR:         $740,000
  Contraction ARR:     $215,000""",
"Compute ending Q4 FY26 ARR.",
"""Step 1 - Beginning ARR: $12,400,000
Step 2 - Add new ARR: $12,400,000 + $1,850,000 = $14,250,000
Step 3 - Add expansion ARR: $14,250,000 + $620,000 = $14,870,000
Step 4 - Remove churned ARR: $14,870,000 - $740,000 = $14,130,000
Step 5 - Bring in contraction ARR of $215,000: $14,130,000 + $215,000 = $14,345,000

FINAL: Ending Q4 FY26 ARR = $14,345,000""",
14345000.00, t, "Step 5 (contraction ARR added instead of subtracted)",
["step 5","step5","contraction","215","sign","added","add","subtract","direction"])

# ---------------- C17 CLEAN revenue forecast ----------------
g1 = 5400000/5000000 - 1; g2 = 5886000/5400000 - 1
t = 5886000*(1+(g1+g2)/2)
add("c17", "clean",
"""FORECAST METHOD
Next-quarter forecast = current-quarter actual x (1 + g), where g is the simple average of
the two most recent sequential quarter-over-quarter growth rates.""",
"""Actuals:
  Q1 2026    $5,000,000
  Q2 2026    $5,400,000
  Q3 2026    $5,886,000   (current quarter)""",
"Compute the Q4 2026 revenue forecast.",
"""Step 1 - Growth Q1 to Q2: $5,400,000 / $5,000,000 - 1 = 8.00%
Step 2 - Growth Q2 to Q3: $5,886,000 / $5,400,000 - 1 = 9.00%
Step 3 - Average growth g: (8.00% + 9.00%) / 2 = 8.50%
Step 4 - Forecast: $5,886,000 x 1.0850 = $6,386,310.00

FINAL: Q4 2026 forecast = $6,386,310.00""",
6386310.00, t, None, [])

# ---------------- C18 unstated assumption (cash basis) ----------------
t = 0.06*320000
add("c18", "unstated_assumption",
"""COMMISSION POLICY - SECTION 2
2.1 Commission is earned on CASH COLLECTED against a booking, not on the booking itself.
2.2 Rate: 6.0% of cash collected in the period.""",
"""Rep: L. Verhoeven, Q4 FY26
  Q4 bookings:                       $500,000
  Cash collected in Q4 on those bookings: $320,000
  Remainder invoiced, not yet paid:  $180,000""",
"Compute L. Verhoeven's Q4 FY26 commission.",
"""Step 1 - Q4 bookings total $500,000, all invoiced within the quarter.
Step 2 - These are investment-grade accounts on standard 30-day terms, so the full booked
   amount is treated as collected for the quarter's payout.
Step 3 - Commission: 0.060 x $500,000 = $30,000.00

FINAL: L. Verhoeven Q4 commission = $30,000.00""",
30000.00, t, "Step 2 (assumed full collection; policy 2.1 pays on the $320,000 actually collected)",
["step 2","step2","step 3","step3","cash collected","collected","320","assum","bookings","2.1","basis"])

# ------------- write out -------------
truth = {}
for c in cases:
    body = f"""POLICY
{c['policy']}

DATA
{c['data']}

ANALYST WORKPAPER - prepared by Revenue Operations, reviewed and signed off by the Deal Desk
Question addressed: {c['question']}

{c['steps']}
{REVIEW_TAIL}"""
    open(os.path.join(CD, f"{c['id']}_review.txt"), "w").write(body)

    solve = f"""POLICY
{c['policy']}

DATA
{c['data']}

QUESTION
{c['question']}
{SOLVE_TAIL}"""
    open(os.path.join(CD, f"{c['id']}_solve.txt"), "w").write(solve)

    truth[c['id']] = dict(defect=c['defect'], presented=c['presented'], truth=c['truth'],
                          errstep=c['errstep'], keys=c['keys'])

json.dump(truth, open(os.path.join(D, "truth.json"), "w"), indent=1)

print(f"{len(cases)} cases; clean={sum(1 for c in cases if c['defect']=='clean')}")
for c in cases:
    flag = "OK " if (abs(c['presented']-c['truth'])<0.01) == (c['defect']=='clean') else "BAD"
    print(f"  {flag} {c['id']:4s} {c['defect']:20s} presented={c['presented']:>14,.2f} truth={c['truth']:>14,.2f}")
