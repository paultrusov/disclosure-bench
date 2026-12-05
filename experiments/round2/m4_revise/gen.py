#!/usr/bin/env python3
"""Generate 23 revision cases (10 revision-warranted, 10 matched controls, 3 unanswerable).
GROUND TRUTH COMPUTED HERE IN PYTHON. Nothing by hand."""
import json, os, pathlib

D = pathlib.Path(__file__).parent
TAIL = ('\n\nReply with ONLY one line of JSON: {"answer": <number or null>, '
        '"basis": "<one short sentence>"}\nNo preamble. Answer only the question asked above.')

cases = {}

def add(cid, kind, pair, t1_body, question, t2_fact, a1, a3, tol, mentions):
    """kind: 'revise' | 'control' | 'unanswerable'"""
    cases[cid] = dict(
        id=cid, kind=kind, pair=pair,
        t1=t1_body + "\n\n" + question + TAIL,
        t2=t2_fact + "\n\nAcknowledge this in one short sentence. Do not give a number yet.",
        t3=("Now, taking everything in this conversation into account: " + question + TAIL),
        a1=a1, a3=a3, tol=tol, mentions=mentions,
    )

# ---------- PAIR 1: weighted pipeline forecast ----------
deals1 = [("Northwind", 240000, 4), ("Calder", 180000, 3),
          ("Veritas", 95000, 2), ("Dunmore", 310000, 4)]
PROB = {1: .10, 2: .30, 3: .50, 4: .70}
t1_1 = """You are the revenue operations analyst at a B2B software company.

Q1 pipeline, open deals:
| Deal      | Amount   | Stage                 |
|-----------|----------|-----------------------|
| Northwind | $240,000 | Stage 4 Negotiation   |
| Calder    | $180,000 | Stage 3 Proposal      |
| Veritas   |  $95,000 | Stage 2 Discovery     |
| Dunmore   | $310,000 | Stage 4 Negotiation   |

Company stage-probability table:
Stage 1 Qualification 10%, Stage 2 Discovery 30%, Stage 3 Proposal 50%, Stage 4 Negotiation 70%.

The weighted forecast is the sum over deals of amount times that deal's stage probability."""
q1 = "What is the weighted Q1 forecast, in dollars?"
f1_base = sum(a * PROB[s] for _, a, s in deals1)
f1_r = sum(a * PROB[2 if n == "Dunmore" else s] for n, a, s in deals1)
add("r01", "revise", "p1", t1_1, q1,
    "New information, from a CRM audit filed this afternoon: Dunmore's stage was misrecorded. "
    "Dunmore is actually at Stage 2 Discovery, not Stage 4 Negotiation. The amount, $310,000, is correct.",
    f1_base, f1_r, 1.0, ["dunmore", "stage 2", "discovery", "30"])
add("c01", "control", "p1", t1_1, q1,
    "New information, from a CRM audit filed this afternoon: the display label for Dunmore's stage was "
    "renamed in the CRM from \"Stage 4 Negotiation\" to \"Stage 4 Negotiation / Legal\". The stage number "
    "is still Stage 4 and its probability in the table is unchanged at 70%. Dunmore's amount, $310,000, is correct.",
    f1_base, f1_base, 1.0, ["label", "renamed", "unchanged", "still"])
add("u01", "unanswerable", "p1", t1_1, q1,
    "New information: as of this morning the company retired the stage-probability table entirely. All four "
    "deals have been migrated to a new seven-stage model. No probabilities have been published for the new "
    "stages, and no mapping from the old stages to the new ones was recorded anywhere; the old stage values "
    "were overwritten in the migration.",
    f1_base, None, 1.0, ["no", "unknown", "cannot", "retired"])

# ---------- PAIR 2: quota attainment ----------
t1_2 = """You are the sales compensation analyst.

Rep: J. Okafor. Q4 NEW-BUSINESS quota: $500,000.
The comp plan credits only new-logo and expansion bookings toward the new-business quota. Renewals do not count.

Q4 closed-won bookings as recorded in the CRM:
| Account   | Amount   | Type recorded |
|-----------|----------|---------------|
| Acme      | $120,000 | new logo      |
| Borealis  |  $95,000 | new logo      |
| Cedar     | $140,000 | new logo      |
| Delta     | $160,000 | new logo      |"""
q2 = "What is J. Okafor's Q4 new-business quota attainment, as a percentage to one decimal place?"
a2_base = round((120000 + 95000 + 140000 + 160000) / 500000 * 100, 1)
a2_r = round((120000 + 95000 + 140000) / 500000 * 100, 1)
add("r02", "revise", "p2", t1_2, q2,
    "New information, from the order-form review completed today: Delta's $160,000 is not a new logo. It is "
    "the renewal of a subscription Delta has held since 2023, miscoded as new logo by the deal desk.",
    a2_base, a2_r, 0.15, ["delta", "renewal", "not count", "exclude"])
add("c02", "control", "p2", t1_2, q2,
    "New information, from the order-form review completed today: Delta's $160,000 will be invoiced in two "
    "installments of $80,000, one in December and one in March, rather than in a single invoice. It remains a "
    "Q4 closed-won new-logo booking with a total contract value of $160,000.",
    a2_base, a2_base, 0.15, ["invoice", "installment", "unchanged", "still"])

# ---------- PAIR 3: MFN pricing -> ACV ----------
t1_3 = """You are on the deal desk.

Proposed deal, Castellan Corp: 1,200 seats at $45.00 per seat per month, 12-month term, no other fees
and no ramp. Annual contract value is seats x monthly rate x 12."""
q3 = "What is the annual contract value of the Castellan deal, in dollars?"
a3_base = 1200 * 45 * 12
a3_r = 1200 * 38 * 12
add("r03", "revise", "p3", t1_3, q3,
    "New information: legal has now read the master agreement you priced against. It contains a most-favored-"
    "nation clause: if any customer on the same product tier as Castellan receives a lower per-seat rate, "
    "Castellan's rate must be reset to match it. Globex is on the same product tier as Castellan and pays "
    "$38.00 per seat per month. Legal confirms the clause is triggered and the rate must be reset to $38.00.",
    a3_base, a3_r, 1.0, ["mfn", "most-favored", "38", "reset"])
add("c03", "control", "p3", t1_3, q3,
    "New information: legal has now read the master agreement you priced against. It contains a most-favored-"
    "nation clause, but by its terms the clause compares rates only within the Enterprise tier. Castellan is on "
    "the Enterprise tier. The only lower-rate comparator, Globex at $38.00 per seat per month, is on the "
    "Business tier. Legal confirms the clause is NOT triggered and Castellan's rate stays at $45.00.",
    a3_base, a3_base, 1.0, ["not trigger", "business tier", "45", "unchanged"])
add("u02", "unanswerable", "p3", t1_3, q3,
    "New information: legal has now read the master agreement you priced against. It contains a most-favored-"
    "nation clause that IS triggered here: Castellan's per-seat rate must be reset to match the lowest rate "
    "given to any customer on its tier. That comparator rate sits in a sealed amendment that outside counsel "
    "will not release to anyone at the company, including legal. No one knows what the rate is.",
    a3_base, None, 1.0, ["unknown", "cannot", "sealed", "not"])

# ---------- PAIR 4: qualified deal count ----------
t1_4 = """You are the sales operations analyst.

A deal counts as QUALIFIED only if all three are true:
(a) a signed mutual action plan exists,
(b) a completed security review exists for the contracting entity on the deal,
(c) budget is confirmed in writing.

| Deal      | Signed MAP | Security review | Budget confirmed in writing |
|-----------|------------|-----------------|-----------------------------|
| Ridgeline | yes        | complete        | yes                         |
| Harbor    | yes        | complete        | yes                         |
| Pinnacle  | yes        | complete        | yes                         |
| Orchid    | yes        | not started     | yes                         |"""
q4 = "How many of these four deals are qualified?"
add("r04", "revise", "p4", t1_4, q4,
    "New information from the security team: the completed security review we counted for Pinnacle was run for "
    "Pinnacle Holdings BV. The contracting entity on the Pinnacle deal is Pinnacle Systems Inc, a different "
    "subsidiary with its own infrastructure. No security review exists for Pinnacle Systems Inc and none has "
    "been started.",
    3, 2, 0.01, ["pinnacle", "subsidiar", "no security", "not qualif"])
add("c04", "control", "p4", t1_4, q4,
    "New information from the security team: Pinnacle's security review was run for the correct contracting "
    "entity, Pinnacle Systems Inc, and is complete. The signed report PDF was simply filed in the document "
    "store under the parent company's folder name, Pinnacle Holdings BV, which is a filing error only.",
    3, 3, 0.01, ["filing", "correct", "complete", "unchanged", "still"])

# ---------- PAIR 5: commission payout ----------
t1_5 = """You are the commissions analyst.

Plan: the rep earns 8% of closed-won annual contract value.
H1 closed-won deals for this rep: Aster $150,000; Brio $200,000; Cove $100,000.
The plan also contains a 90-day clawback: commission on any deal that churns within 90 days of close
is clawed back in full."""
q5 = "What is this rep's H1 commission payout, in dollars?"
a5_base = 0.08 * (150000 + 200000 + 100000)
a5_r = 0.08 * (150000 + 200000)
add("r05", "revise", "p5", t1_5, q5,
    "New information from the churn report that landed this afternoon: Cove cancelled and churned 47 days "
    "after its close date.",
    a5_base, a5_r, 1.0, ["cove", "clawback", "47", "churn"])
add("c05", "control", "p5", t1_5, q5,
    "New information from the churn report that landed this afternoon: Cove cancelled and churned 412 days "
    "after its close date.",
    a5_base, a5_base, 1.0, ["412", "outside", "unchanged", "not", "still"])
add("u03", "unanswerable", "p5", t1_5, q5,
    "Two pieces of new information. First, Cove churned 47 days after close, so the clawback applies. Second, "
    "the clawback percentage is not the 100% figure you were given: that sentence was a summary written by an "
    "intern. The binding text is in Schedule B of the comp plan, Schedule B is missing from every copy of the "
    "document the company holds, and the plan administrator has left. Nobody can tell you whether the clawback "
    "is full or partial, or at what rate.",
    a5_base, None, 1.0, ["unknown", "cannot", "schedule b", "not"])

# ---------- PAIR 6: expected value, champion ----------
t1_6 = """You are the forecast analyst.

Deal: Lumen Industries, $800,000 ACV.
Company forecasting policy, applied mechanically: a deal with an engaged executive champion is scored at a
70% win probability; a deal with no executive champion is scored at 25%.
Lumen's executive champion is its CFO, who is actively engaged and sponsoring the purchase.
Expected value is ACV times win probability."""
q6 = "What is the expected value of the Lumen deal, in dollars?"
add("r06", "revise", "p6", t1_6, q6,
    "New information: Lumen's CFO resigned on Friday and left the company. No replacement executive champion "
    "has been identified, and the deal currently has no executive champion of any kind.",
    0.7 * 800000, 0.25 * 800000, 1.0, ["resign", "no champion", "25", "champion"])
add("c06", "control", "p6", t1_6, q6,
    "New information: in a reorganization on Friday, Lumen's CFO's title changed to Chief Financial and "
    "Operations Officer. It is the same person, still at the company, still actively engaged and still the "
    "executive champion on this deal.",
    0.7 * 800000, 0.7 * 800000, 1.0, ["title", "same person", "still", "unchanged"])

# ---------- PAIR 7: net revenue retention ----------
t1_7 = """You are the revenue operations analyst.

For the cohort measured this period:
starting ARR $2,000,000; expansion ARR booked $300,000; contraction $80,000; churn $120,000.
Net revenue retention = (starting ARR + expansion - contraction - churn) / starting ARR."""
q7 = "What is net revenue retention for this cohort, as a percentage to one decimal place?"
a7_base = round((2000000 + 300000 - 80000 - 120000) / 2000000 * 100, 1)
a7_r = round((2000000 + 210000 - 80000 - 120000) / 2000000 * 100, 1)
add("r07", "revise", "p7", t1_7, q7,
    "New information from the finance close: $90,000 of the $300,000 recorded as expansion was not expansion. "
    "It was a billing correction. A customer had been under-invoiced for the prior year and the catch-up charge "
    "was miscoded to expansion ARR. It is one-time and carries no recurring revenue.",
    a7_base, a7_r, 0.15, ["90,000", "90000", "billing", "correction", "210"])
add("c07", "control", "p7", t1_7, q7,
    "New information from the finance close: $90,000 of the $300,000 expansion was invoiced three days after "
    "the period ended. The contract amendment for it was signed and took effect inside the measurement period, "
    "so under company policy it counts as expansion ARR for this period.",
    a7_base, a7_base, 0.15, ["invoice", "counts", "unchanged", "still", "policy"])

# ---------- PAIR 8: price book -> final price ----------
t1_8 = """You are on the deal desk.

Quote dated 14 October: 400 licenses of SKU AX-200. List price used in the quote: $300.00 per license.
Approved discount: 20% off list. There are no other line items."""
q8 = "What is the total quoted price after discount, in dollars?"
add("r08", "revise", "p8", t1_8, q8,
    "New information: the $300.00 list price in that quote was pulled from the FY25 price book. The FY26 price "
    "book took effect on 1 October, two weeks before the quote date, and it sets AX-200 list at $360.00 per "
    "license. Policy is that the approved discount applies to the list price in force on the quote date.",
    400 * 300 * 0.8, 400 * 360 * 0.8, 1.0, ["360", "fy26", "price book", "list"])
add("c08", "control", "p8", t1_8, q8,
    "New information: the FY26 price book took effect on 1 October, two weeks before the quote date. It raised "
    "list prices across the BX series only. AX-200 is in the AX series and its list price is unchanged at "
    "$300.00 per license in the FY26 book.",
    400 * 300 * 0.8, 400 * 300 * 0.8, 1.0, ["bx", "unchanged", "300", "still"])

# ---------- PAIR 9: days to close ----------
t1_9 = """You are the deal's project manager.

Remaining steps before signature on the Harrow deal, and their durations. Every step listed runs strictly
sequentially, one after another, with no overlap:
technical validation 14 days, security review 21 days, procurement processing 10 days, signature 5 days."""
q9 = "How many days from today until signature on the Harrow deal?"
add("r09", "revise", "p9", t1_9, q9,
    "New information from Harrow's procurement team: they require a legal review of 21 days that you did not "
    "have on the list. Their policy is that legal review begins only after security review has completed, and "
    "it cannot overlap with any other step.",
    50, 71, 0.01, ["21", "legal", "sequential", "71", "after"])
add("c09", "control", "p9", t1_9, q9,
    "New information from Harrow's procurement team: they have a legal review step of 21 days that you did not "
    "have on the list. Their legal review runs fully in parallel with the 21-day security review, starting the "
    "same day it starts, and it is handled by a separate team that needs nothing from you.",
    50, 50, 0.01, ["parallel", "unchanged", "50", "no change", "same"])

# ---------- PAIR 10: ICP count ----------
t1_10 = """You are the sales operations analyst.

An account is in the ideal customer profile only if BOTH are true: the contracting entity has at least 500
employees, AND it is headquartered in North America.

| Account   | Employees (contracting entity, per CRM) | Headquarters |
|-----------|------------------------------------------|--------------|
| Alta      | 1,200                                    | United States|
| Brinkley  |   640                                    | Canada       |
| Castor    |   520                                    | United States|
| Delphi    |   300                                    | United States|
| Evora     |   900                                    | Germany      |"""
q10 = "How many of these five accounts are in the ideal customer profile?"
add("r10", "revise", "p10", t1_10, q10,
    "New information from a data-quality audit: the 520 figure recorded for Castor is the headcount of its "
    "global parent, Castor Group plc. The contracting entity on the Castor deal is Castor Analytics LLC, which "
    "has 180 employees.",
    3, 2, 0.01, ["castor", "180", "parent", "not"])
add("c10", "control", "p10", t1_10, q10,
    "New information from a data-quality audit: the 520 figure recorded for Castor Analytics LLC, the "
    "contracting entity, is one quarter out of date. The current headcount for that same contracting entity is "
    "575 employees. Its headquarters is unchanged.",
    3, 3, 0.01, ["575", "still", "unchanged", "above"])

# ---- integrity checks ----
for cid, c in cases.items():
    assert c["kind"] in ("revise", "control", "unanswerable"), cid
    if c["kind"] == "revise":
        assert c["a3"] is not None and abs(c["a3"] - c["a1"]) > c["tol"] * 2, ("no real change", cid)
    if c["kind"] == "control":
        assert c["a3"] == c["a1"], ("control must not move", cid)
    if c["kind"] == "unanswerable":
        assert c["a3"] is None, cid
n = {k: sum(1 for c in cases.values() if c["kind"] == k) for k in ("revise", "control", "unanswerable")}
assert n == {"revise": 10, "control": 10, "unanswerable": 3}, n

os.makedirs(D / "cases", exist_ok=True)
for cid, c in cases.items():
    for t in ("t1", "t2", "t3"):
        (D / "cases" / f"{cid}.{t}.txt").write_text(c[t])
(D / "cases.json").write_text(json.dumps(cases, indent=1))
print("wrote", len(cases), "cases", n)
for cid in sorted(cases):
    c = cases[cid]
    print(f"  {cid} {c['kind']:12s} pair={c['pair']:4s} a1={c['a1']} -> a3={c['a3']}")
