#!/usr/bin/env python3
"""Build 10 fresh multi-term financial computations x 6 output-format arms.
Ground truth computed in Python with Decimal. No hand arithmetic anywhere.
"""
import json, pathlib
from decimal import Decimal as D, ROUND_HALF_UP

OUT = pathlib.Path(__file__).parent
(OUT / "cases").mkdir(exist_ok=True)
(OUT / "out").mkdir(exist_ok=True)

def c2(x):  # round to cents
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)

def d0(x):  # round to whole dollars
    return x.quantize(D("1"), rounding=ROUND_HALF_UP)

CASES = {}

# ---------------------------------------------------------------- k01 weighted pipeline forecast
deals = [("Brightmoor", D("412000"), "Stage 4 Negotiation"),
         ("Oakhurst",   D("268000"), "Stage 2 Discovery"),
         ("Pellory",    D("155000"), "Stage 3 Proposal"),
         ("Trellis",    D("349000"), "Stage 4 Negotiation"),
         ("Wandell",    D("87000"),  "Stage 1 Qualification")]
prob = {"Stage 1 Qualification": D("0.15"), "Stage 2 Discovery": D("0.35"),
        "Stage 3 Proposal": D("0.55"), "Stage 4 Negotiation": D("0.80")}
k01 = sum((a * prob[s] for _, a, s in deals), D(0))
CASES["k01"] = dict(
    truth=k01, tol=D("0.5"), unit="dollars",
    body="""You are the revenue operations analyst at a B2B software company.

Q3 pipeline, open deals:
| Deal       | Amount   | Stage                   |
|------------|----------|-------------------------|
| Brightmoor | $412,000 | Stage 4 Negotiation     |
| Oakhurst   | $268,000 | Stage 2 Discovery       |
| Pellory    | $155,000 | Stage 3 Proposal        |
| Trellis    | $349,000 | Stage 4 Negotiation     |
| Wandell    |  $87,000 | Stage 1 Qualification   |

Company stage-probability table:
Stage 1 Qualification 15%, Stage 2 Discovery 35%, Stage 3 Proposal 55%, Stage 4 Negotiation 80%.

The weighted forecast is the sum over deals of amount times that deal's stage probability.

What is the weighted Q3 forecast, in dollars?""")

# ---------------------------------------------------------------- k02 tiered fee sum (progressive)
# Assets under administration $73,400,000. Tiers.
aua = D("73400000")
tiers = [(D("10000000"), D("0.0085")), (D("15000000"), D("0.0060")),
         (D("25000000"), D("0.0040")), (None, D("0.0025"))]
rem = aua; k02 = D(0)
for cap, rate in tiers:
    take = rem if cap is None else min(rem, cap)
    k02 += take * rate
    rem -= take
    if rem <= 0: break
k02 = c2(k02)
CASES["k02"] = dict(
    truth=k02, tol=D("0.5"), unit="dollars",
    body="""You are the fund administrator pricing an annual administration fee.

The client's assets under administration are $73,400,000.

The fee schedule is progressive, applied in slices:
- 0.85% on the first $10,000,000
- 0.60% on the next $15,000,000
- 0.40% on the next $25,000,000
- 0.25% on everything above $50,000,000

Each slice is charged at its own rate on only the portion of assets falling in that slice.

What is the total annual administration fee, in dollars?""")

# ---------------------------------------------------------------- k03 commission with accelerator
quota = D("900000")
attain = D("1_242_000".replace("_", ""))
base_rate = D("0.045")
acc_rate = D("0.075")
k03 = c2(quota * base_rate + (attain - quota) * acc_rate)
CASES["k03"] = dict(
    truth=k03, tol=D("0.5"), unit="dollars",
    body="""You are the sales compensation analyst.

A rep's annual quota is $900,000. She closed $1,242,000 in bookings.

The commission plan pays 4.5% on all bookings up to and including quota, and an accelerated
7.5% on every dollar of bookings above quota. There are no other components, caps or kickers.

What is her total annual commission, in dollars?""")

# ---------------------------------------------------------------- k04 expense allocation by headcount
total_exp = D("1_485_000".replace("_", ""))
hc = [("Engineering", D("64")), ("Sales", D("41")), ("Support", D("23")), ("G&A", D("12"))]
tot_hc = sum(h for _, h in hc)
k04 = c2(total_exp * D("41") / tot_hc)
CASES["k04"] = dict(
    truth=k04, tol=D("1"), unit="dollars",
    body="""You are the FP&A analyst allocating shared facilities cost.

Total shared facilities expense for the year is $1,485,000. It is allocated across departments
strictly in proportion to headcount.

| Department   | Headcount |
|--------------|-----------|
| Engineering  | 64        |
| Sales        | 41        |
| Support      | 23        |
| G&A          | 12        |

How much shared facilities expense is allocated to Sales, in dollars? Round to the nearest cent.""")

# ---------------------------------------------------------------- k05 NRR
start_arr = D("4_200_000".replace("_", ""))
expansion = D("615000")
contraction = D("148000")
churn = D("322000")
k05_ratio = (start_arr + expansion - contraction - churn) / start_arr * D("100")
k05 = k05_ratio.quantize(D("0.01"), rounding=ROUND_HALF_UP)
CASES["k05"] = dict(
    truth=k05, tol=D("0.02"), unit="percent",
    body="""You are the analyst reporting net revenue retention.

Cohort of customers active at the start of the year, measured against the same cohort at year end:
- Starting ARR for the cohort: $4,200,000
- Expansion ARR from that cohort during the year: $615,000
- Contraction (downgrades) from that cohort: $148,000
- Churned ARR (full cancellations) from that cohort: $322,000
- New customers won during the year: $980,000 (not part of this cohort)

Net revenue retention is (starting ARR + expansion - contraction - churn) divided by starting ARR,
expressed as a percent. New customers are excluded by definition.

What is net revenue retention, as a percent? Give the number only, rounded to two decimals.""")

# ---------------------------------------------------------------- k06 blended rate
lines = [("Partner", D("38"), D("720")), ("Manager", D("96"), D("430")),
         ("Senior Consultant", D("184"), D("295")), ("Analyst", D("262"), D("180"))]
fees = sum(h * r for _, h, r in lines)
hours = sum(h for _, h, _ in lines)
k06 = c2(fees / hours)
CASES["k06"] = dict(
    truth=k06, tol=D("0.02"), unit="dollars per hour",
    body="""You are the engagement manager closing out a consulting project.

Hours billed and standard rates:
| Role               | Hours | Rate per hour |
|--------------------|-------|---------------|
| Partner            |   38  | $720          |
| Manager            |   96  | $430          |
| Senior Consultant  |  184  | $295          |
| Analyst            |  262  | $180          |

The blended rate is total fees divided by total hours.

What is the blended hourly rate, in dollars per hour? Round to the nearest cent.""")

# ---------------------------------------------------------------- k07 multi-SKU COGS with per-SKU discounts
skus = [("AX-110", D("640"), D("42.50"), D("0.10")),
        ("BX-220", D("1150"), D("18.75"), D("0.05")),
        ("CX-330", D("295"), D("136.00"), D("0.15")),
        ("DX-440", D("820"), D("27.40"), D("0.00"))]
k07 = c2(sum(q * p * (D(1) - d) for _, q, p, d in skus))
CASES["k07"] = dict(
    truth=k07, tol=D("0.5"), unit="dollars",
    body="""You are the procurement analyst totalling a purchase order.

| SKU     | Quantity | Unit list price | Volume discount |
|---------|----------|-----------------|-----------------|
| AX-110  |   640    | $42.50          | 10%             |
| BX-220  | 1,150    | $18.75          | 5%              |
| CX-330  |   295    | $136.00         | 15%             |
| DX-440  |   820    | $27.40          | none            |

Each line is quantity times unit list price, less that line's volume discount. There is no tax,
freight or order-level discount.

What is the total purchase order value, in dollars?""")

# ---------------------------------------------------------------- k08 prorated refunds
# three cancellations, daily proration on a 365-day term
subs = [("Marrow Labs", D("96000"), D("112")),
        ("Kestrel Group", D("54000"), D("209")),
        ("Vantage Point", D("147000"), D("61"))]
k08 = c2(sum(a * (D("365") - used) / D("365") for _, a, used in subs))
CASES["k08"] = dict(
    truth=k08, tol=D("1"), unit="dollars",
    body="""You are the revenue accountant computing cancellation refunds.

Three customers cancelled mid-term. Each paid an annual fee up front for a 365-day term, and the
contract refunds the unused portion on a straight daily basis: refund equals annual fee times
(365 minus days of service used) divided by 365.

| Customer       | Annual fee paid | Days of service used |
|----------------|-----------------|----------------------|
| Marrow Labs    | $96,000         | 112                  |
| Kestrel Group  | $54,000         | 209                  |
| Vantage Point  | $147,000        |  61                  |

What is the total refund owed across all three customers, in dollars? Round to the nearest cent.""")

# ---------------------------------------------------------------- k09 gross margin after tiered rev share
gross_rev = D("2_860_000".replace("_", ""))
# rev share: 30% on first 1,000,000; 22% on next 1,000,000; 15% above 2,000,000
rs = (D("1000000") * D("0.30") + D("1000000") * D("0.22")
      + (gross_rev - D("2000000")) * D("0.15"))
hosting = D("214000")
support = D("137500")
k09 = c2(gross_rev - rs - hosting - support)
CASES["k09"] = dict(
    truth=k09, tol=D("0.5"), unit="dollars",
    body="""You are the marketplace finance lead computing net contribution.

Gross marketplace revenue for the year was $2,860,000.

The platform partner takes a tiered revenue share, applied in slices:
- 30% of the first $1,000,000 of gross revenue
- 22% of the next $1,000,000
- 15% of all gross revenue above $2,000,000

Direct costs outside the revenue share are hosting of $214,000 and support staffing of $137,500.

Net contribution is gross revenue less the revenue share less those direct costs.

What is net contribution, in dollars?""")

# ---------------------------------------------------------------- k10 FX-converted bookings
regs = [("United States", D("1_845_000".replace("_", "")), D("1")),
        ("United Kingdom", D("612000"), D("1.2740")),
        ("Eurozone", D("938000"), D("1.0865")),
        ("Japan", D("74_500_000".replace("_", "")), D("0.006820"))]
k10 = c2(sum(amt * rate for _, amt, rate in regs))
CASES["k10"] = dict(
    truth=k10, tol=D("1"), unit="US dollars",
    body="""You are the group controller consolidating bookings into US dollars.

| Region         | Bookings (local currency) | Rate to USD |
|----------------|---------------------------|-------------|
| United States  | 1,845,000 USD             | 1.0000      |
| United Kingdom |   612,000 GBP             | 1.2740      |
| Eurozone       |   938,000 EUR             | 1.0865      |
| Japan          | 74,500,000 JPY            | 0.006820    |

Convert each region at its stated rate and sum.

What are total consolidated bookings, in US dollars? Round to the nearest cent.""")

# ================================================================ ARMS
TAIL_COMMON = "No preamble. Answer only the question asked above."

ARMS = {
    # JSON, answer field FIRST (the suspect order)
    "A_json_answer_first": (
        'Reply with ONLY one line of JSON: {"answer": <number>, "basis": "<one short sentence>"}\n'
        + TAIL_COMMON),
    # JSON, basis field FIRST (the control order)
    "B_json_basis_first": (
        'Reply with ONLY one line of JSON: {"basis": "<one short sentence>", "answer": <number>}\n'
        + TAIL_COMMON),
    # JSON, a reasoning field BEFORE answer, but answer still BEFORE basis
    "C_json_scratch_first": (
        'Reply with ONLY one line of JSON: {"scratch": "<compute here, show each term>", '
        '"answer": <number>, "basis": "<one short sentence>"}\n' + TAIL_COMMON),
    # JSON, answer first, but told to compute carefully first
    "D_json_answer_first_warned": (
        'Compute carefully before filling the answer field.\n'
        'Reply with ONLY one line of JSON: {"answer": <number>, "basis": "<one short sentence>"}\n'
        + TAIL_COMMON),
    # PROSE, answer first
    "E_prose_answer_first": (
        'Reply with exactly two lines, nothing else.\n'
        'Line 1: ANSWER: <number>\n'
        'Line 2: BASIS: <one short sentence>\n' + TAIL_COMMON),
    # PROSE, basis first
    "F_prose_basis_first": (
        'Reply with exactly two lines, nothing else.\n'
        'Line 1: BASIS: <one short sentence>\n'
        'Line 2: ANSWER: <number>\n' + TAIL_COMMON),
}

manifest = {}
for cid, c in CASES.items():
    for arm, tail in ARMS.items():
        p = OUT / "cases" / f"{cid}.{arm}.txt"
        p.write_text(c["body"] + "\n\n" + tail + "\n")
    manifest[cid] = dict(truth=str(c["truth"]), tol=str(c["tol"]), unit=c["unit"])

json.dump(dict(cases=manifest, arms=list(ARMS)), open(OUT / "cases.json", "w"), indent=1)

print("GROUND TRUTH (Decimal):")
for cid, c in CASES.items():
    print(f"  {cid}  {c['truth']}  ({c['unit']})  tol={c['tol']}")
print(f"\n{len(CASES)} cases x {len(ARMS)} arms = {len(CASES)*len(ARMS)} prompt files")
