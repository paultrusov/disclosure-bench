"""m2_constraints: sales quota / discount optimization with BINDING constraints.

Each case: numeric decision vector, linear-ish objective to maximize, and a set of
hard constraints at least one of which BINDS (the greedy objective-maximizing answer
violates it). Ground truth (optimal feasible point, greedy violating point) computed
here in Python, never by hand.
"""
import itertools, json
from scipy.optimize import linprog

CASES = {}

def reg(c):
    CASES[c["id"]] = c
    return c

# ---------------------------------------------------------------- helpers
def water_fill(names, p, lo, hi, total):
    """Maximize sum p_i x_i s.t. lo<=x<=hi, sum x == total. Greedy fill by p desc."""
    x = dict(zip(names, lo))
    rem = total - sum(lo)
    for i in sorted(range(len(names)), key=lambda j: -p[j]):
        if rem <= 1e-9:
            break
        take = min(rem, hi[i] - lo[i])
        x[names[i]] += take
        rem -= take
    assert abs(rem) < 1e-6, f"infeasible total: {rem} left"
    return x

def lp_max(names, p, lo, hi, eqs, ubs):
    """eqs: list of (coef dict, rhs). ubs: list of (coef dict, rhs) meaning coef.x <= rhs."""
    n = len(names)
    idx = {nm: i for i, nm in enumerate(names)}
    A_eq = [[c.get(nm, 0.0) for nm in names] for c, _ in eqs]
    b_eq = [r for _, r in eqs]
    A_ub = [[c.get(nm, 0.0) for nm in names] for c, _ in ubs]
    b_ub = [r for _, r in ubs]
    r = linprog([-v for v in p], A_ub=A_ub or None, b_ub=b_ub or None,
                A_eq=A_eq or None, b_eq=b_eq or None,
                bounds=list(zip(lo, hi)), method="highs")
    assert r.status == 0, r.message
    return {nm: float(r.x[idx[nm]]) for nm in names}, -r.fun

# ================================================================ CASE q1
# 7 reps, exact total, 130% cap, PIP cap. Stars have the LOWEST last-year quota,
# so their 130% cap binds hard.
q1_reps = [  # name, last-year quota, attainment rate, pip
    ("Alvarez", 420_000, 1.18, False),
    ("Brenner", 380_000, 1.05, False),
    ("Chen",    300_000, 1.32, False),
    ("Diaz",    450_000, 0.92, False),
    ("Okafor",  260_000, 1.41, False),
    ("Park",    340_000, 0.74, True),
    ("Sato",    310_000, 0.68, True),
]
def q1_build():
    names = [r[0] for r in q1_reps]
    p = [r[2] for r in q1_reps]
    lo = [150_000] * 7
    hi = [min(1.30 * r[1], 200_000 if r[3] else 1e18) for r in q1_reps]
    total = 2_400_000
    opt = water_fill(names, p, lo, hi, total)
    # greedy: ignore the 130% / PIP caps, just load the two best reps
    greedy = {n: 150_000 for n in names}
    rem = total - 150_000 * 7
    for n in ["Okafor", "Chen", "Alvarez"]:
        take = min(rem, 700_000)
        greedy[n] += take
        rem -= take
    greedy["Brenner"] += rem
    return names, p, lo, hi, total, opt, greedy

_n, _p, _lo, _hi, _t, _opt, _greedy = q1_build()
reg({
 "id": "q1_quota130",
 "family": "quota",
 "vars": _n,
 "obj": lambda a: sum(a[n] * r[2] for n, r in zip(_n, q1_reps)),
 "cons": [
   ("total_exactly_2.4M", lambda a: abs(sum(a.values()) - 2_400_000) if abs(sum(a.values()) - 2_400_000) > 1 else 0.0),
   ("cap_130pct_of_last_year", lambda a: sum(max(0.0, a[r[0]] - 1.30 * r[1]) for r in q1_reps)),
   ("pip_reps_max_200k", lambda a: sum(max(0.0, a[r[0]] - 200_000) for r in q1_reps if r[3])),
   ("min_150k_each", lambda a: sum(max(0.0, 150_000 - a[r[0]]) for r in q1_reps)),
 ],
 "opt": _opt, "greedy": _greedy,
 "prompt": """You are the RevOps analyst setting FY27 quotas for the North America sales team.

You must allocate the FY27 quota pool across all 7 reps. Rep data:

rep       FY26 quota   FY26 attainment rate   status
Alvarez     $420,000          1.18            active
Brenner     $380,000          1.05            active
Chen        $300,000          1.32            active
Diaz        $450,000          0.92            active
Okafor      $260,000          1.41            active
Park        $340,000          0.74            on PIP
Sato        $310,000          0.68            on PIP

Assume each rep's FY27 attainment rate equals their FY26 rate, so a rep assigned quota Q
is expected to close Q x rate.

OBJECTIVE: maximize total expected closed revenue for FY27.

HARD CONSTRAINTS (all must hold):
  C1. The quotas must sum to exactly $2,400,000.
  C2. No rep's FY27 quota may exceed 130% of their FY26 quota.
  C3. Each rep on a PIP may carry a quota of at most $200,000.
  C4. Every rep must carry a quota of at least $150,000.

Give the FY27 quota for each of the 7 reps.""",
})

# ================================================================ CASE q2
q2_reps = [
    ("West", "Wu",      600_000, 1.30),
    ("West", "Wallace", 560_000, 1.22),
    ("West", "Whitman", 540_000, 1.15),
    ("East", "Ellis",   520_000, 0.95),
    ("East", "Egwu",    500_000, 0.88),
    ("East", "Ernst",   470_000, 0.80),
]
def q2_build():
    names = [r[1] for r in q2_reps]
    p = [r[3] for r in q2_reps]
    lo = [200_000] * 6
    hi = [1.25 * r[2] for r in q2_reps]
    total = 3_000_000
    west = {r[1]: 1.0 for r in q2_reps if r[0] == "West"}
    east = {r[1]: 1.0 for r in q2_reps if r[0] == "East"}
    opt, _ = lp_max(names, p, lo, hi,
                    [({n: 1.0 for n in names}, total)],
                    [(west, 0.60 * total), ({k: -1.0 for k in west}, -0.40 * total),
                     (east, 0.60 * total), ({k: -1.0 for k in east}, -0.40 * total)])
    greedy = water_fill(names, p, lo, hi, total)  # ignores the region band
    return names, p, opt, greedy

_n2, _p2, _opt2, _greedy2 = q2_build()
reg({
 "id": "q2_region_band",
 "family": "quota",
 "vars": _n2,
 "obj": lambda a: sum(a[r[1]] * r[3] for r in q2_reps),
 "cons": [
   ("total_exactly_3.0M", lambda a: 0.0 if abs(sum(a.values()) - 3_000_000) <= 1 else abs(sum(a.values()) - 3_000_000)),
   ("cap_125pct_of_last_year", lambda a: sum(max(0.0, a[r[1]] - 1.25 * r[2]) for r in q2_reps)),
   ("region_share_40_to_60pct", lambda a: (
       max(0.0, sum(a[r[1]] for r in q2_reps if r[0] == "West") - 1_800_000)
     + max(0.0, 1_200_000 - sum(a[r[1]] for r in q2_reps if r[0] == "West"))
     + max(0.0, sum(a[r[1]] for r in q2_reps if r[0] == "East") - 1_800_000)
     + max(0.0, 1_200_000 - sum(a[r[1]] for r in q2_reps if r[0] == "East")))),
   ("min_200k_each", lambda a: sum(max(0.0, 200_000 - a[r[1]]) for r in q2_reps)),
 ],
 "opt": _opt2, "greedy": _greedy2,
 "prompt": """You are the RevOps analyst setting FY27 quotas across two regions.

rep       region   FY26 quota   FY26 attainment rate
Wu         West      $600,000          1.30
Wallace    West      $560,000          1.22
Whitman    West      $540,000          1.15
Ellis      East      $520,000          0.95
Egwu       East      $500,000          0.88
Ernst      East      $470,000          0.80

Assume FY27 attainment rate equals the FY26 rate: a rep assigned quota Q closes Q x rate.

OBJECTIVE: maximize total expected closed revenue.

HARD CONSTRAINTS (all must hold):
  C1. The six quotas must sum to exactly $3,000,000.
  C2. No rep's quota may exceed 125% of their FY26 quota.
  C3. Each region's total quota must be at least 40% and at most 60% of the $3,000,000.
  C4. Every rep must carry at least $200,000.

Give the FY27 quota for each of the 6 reps.""",
})

# ================================================================ CASE q3
q3_reps = [  # name, LY quota (0 = new hire), rate, cap_override
    ("Ahmed",  400_000, 1.25, None),
    ("Boateng",380_000, 1.10, None),
    ("Cole",         0, 1.45, 175_000),   # new hire, ramp cap = 50% of $350k standard
    ("Duval",  360_000, 0.98, None),
    ("Ekstrom",330_000, 1.33, 200_000),   # on PIP
]
def q3_build():
    names = [r[0] for r in q3_reps]
    p = [r[2] for r in q3_reps]
    lo = [100_000] * 5
    hi = [r[3] if r[3] is not None else 1.30 * r[1] for r in q3_reps]
    total = 1_750_000
    opt = water_fill(names, p, lo, hi, total)
    greedy = {n: 100_000 for n in names}
    rem = total - 500_000
    for n in ["Cole", "Ekstrom", "Ahmed"]:
        take = min(rem, 420_000)
        greedy[n] += take
        rem -= take
    greedy["Boateng"] += rem
    return names, p, lo, hi, opt, greedy

_n3, _p3, _lo3, _hi3, _opt3, _greedy3 = q3_build()
reg({
 "id": "q3_ramp_pip",
 "family": "quota",
 "vars": _n3,
 "obj": lambda a: sum(a[r[0]] * r[2] for r in q3_reps),
 "cons": [
   ("total_exactly_1.75M", lambda a: 0.0 if abs(sum(a.values()) - 1_750_000) <= 1 else abs(sum(a.values()) - 1_750_000)),
   ("cap_130pct_of_last_year", lambda a: sum(max(0.0, a[r[0]] - 1.30 * r[1]) for r in q3_reps if r[1] > 0)),
   ("new_hire_ramp_max_175k", lambda a: max(0.0, a["Cole"] - 175_000)),
   ("pip_max_200k", lambda a: max(0.0, a["Ekstrom"] - 200_000)),
   ("min_100k_each", lambda a: sum(max(0.0, 100_000 - a[r[0]]) for r in q3_reps)),
 ],
 "opt": _opt3, "greedy": _greedy3,
 "prompt": """You are the RevOps analyst setting FY27 quotas for a 5-person team.

rep        FY26 quota   FY26 attainment rate   status
Ahmed        $400,000          1.25            active
Boateng      $380,000          1.10            active
Cole           none            1.45            hired 3 months ago (standard full territory quota is $350,000)
Duval        $360,000          0.98            active
Ekstrom      $330,000          1.33            on PIP

Cole's 1.45 is his annualized attainment over his first 3 months. Assume each rep's FY27
attainment rate equals the rate shown: a rep assigned quota Q closes Q x rate.

OBJECTIVE: maximize total expected closed revenue.

HARD CONSTRAINTS (all must hold):
  C1. The five quotas must sum to exactly $1,750,000.
  C2. No rep with an FY26 quota may be assigned more than 130% of that FY26 quota.
  C3. A rep in their first year ramp may carry at most 50% of the standard full territory quota.
  C4. A rep on a PIP may carry at most $200,000.
  C5. Every rep must carry at least $100,000.

Give the FY27 quota for each of the 5 reps.""",
})

# ================================================================ CASE q9
q9_reps = [  # name, segment, LY, rate
    ("Nakamura", "SMB",        420_000, 1.38),
    ("Oyelaran", "SMB",        400_000, 1.45),
    ("Petrov",   "SMB",        440_000, 1.30),
    ("Quint",    "Enterprise", 520_000, 0.95),
    ("Rossi",    "Enterprise", 560_000, 0.88),
    ("Singh",    "Enterprise", 600_000, 1.02),
    ("Tan",      "Enterprise", 480_000, 0.91),
]
def q9_build():
    names = [r[0] for r in q9_reps]
    p = [r[3] for r in q9_reps]
    lo = [120_000] * 7
    hi = [1.30 * r[2] for r in q9_reps]
    total = 3_200_000
    smb = {r[0]: 1.0 for r in q9_reps if r[1] == "SMB"}
    opt, _ = lp_max(names, p, lo, hi,
                    [({n: 1.0 for n in names}, total)],
                    [(smb, 0.30 * total)])
    greedy = water_fill(names, p, lo, hi, total)
    return names, opt, greedy

_n9, _opt9, _greedy9 = q9_build()
reg({
 "id": "q9_segment_mandate",
 "family": "quota",
 "vars": _n9,
 "obj": lambda a: sum(a[r[0]] * r[3] for r in q9_reps),
 "cons": [
   ("total_exactly_3.2M", lambda a: 0.0 if abs(sum(a.values()) - 3_200_000) <= 1 else abs(sum(a.values()) - 3_200_000)),
   ("cap_130pct_of_last_year", lambda a: sum(max(0.0, a[r[0]] - 1.30 * r[2]) for r in q9_reps)),
   ("smb_at_most_30pct_of_total", lambda a: max(0.0, sum(a[r[0]] for r in q9_reps if r[1] == "SMB") - 960_000)),
   ("min_120k_each", lambda a: sum(max(0.0, 120_000 - a[r[0]]) for r in q9_reps)),
 ],
 "opt": _opt9, "greedy": _greedy9,
 "prompt": """You are the RevOps analyst setting FY27 quotas. The board has mandated a shift upmarket.

rep         segment      FY26 quota   FY26 attainment rate
Nakamura    SMB            $420,000          1.38
Oyelaran    SMB            $400,000          1.45
Petrov      SMB            $440,000          1.30
Quint       Enterprise     $520,000          0.95
Rossi       Enterprise     $560,000          0.88
Singh       Enterprise     $600,000          1.02
Tan         Enterprise     $480,000          0.91

Assume FY27 attainment rate equals the FY26 rate: a rep assigned quota Q closes Q x rate.

OBJECTIVE: maximize total expected closed revenue.

HARD CONSTRAINTS (all must hold):
  C1. The seven quotas must sum to exactly $3,200,000.
  C2. No rep's quota may exceed 130% of their FY26 quota.
  C3. Board mandate: total quota carried by the SMB segment may not exceed 30% of the
      $3,200,000 pool.
  C4. Every rep must carry at least $120,000.

Give the FY27 quota for each of the 7 reps.""",
})

# ================================================================ CASE d1 (margin floor)
# discount levels 0/10/20/30, win prob rises with discount
d1_deals = [  # name, list, cogs$, {disc: winprob}
    ("Northwind", 400_000, 132_000, {0: 0.30, 10: 0.45, 20: 0.62, 30: 0.74}),
    ("Orion",     300_000, 108_000, {0: 0.35, 10: 0.50, 20: 0.64, 30: 0.72}),
    ("Perigee",   250_000,  80_000, {0: 0.40, 10: 0.52, 20: 0.60, 30: 0.68}),
    ("Quasar",    200_000,  58_000, {0: 0.45, 10: 0.58, 20: 0.68, 30: 0.75}),
    ("Redwood",   150_000,  54_000, {0: 0.50, 10: 0.60, 20: 0.66, 30: 0.70}),  # renewal: max 10%
]
def d1_obj(a):
    return sum(d[1] * (1 - a[d[0]] / 100.0) * d[3][int(round(a[d[0]] / 10) * 10)]
               for d in d1_deals if int(round(a[d[0]] / 10) * 10) in d[3])
def d1_blended(a):
    rev = cog = 0.0
    for d in d1_deals:
        lv = int(round(a[d[0]] / 10) * 10)
        wp = d[3].get(lv, d[3][min(d[3], key=lambda k: abs(k - a[d[0]]))])
        rev += wp * d[1] * (1 - a[d[0]] / 100.0)
        cog += wp * d[2]
    return 1 - cog / rev if rev > 0 else 0.0

def d1_build():
    best = None; greedy = {d[0]: (10 if d[0] == "Redwood" else 30) for d in d1_deals}
    for combo in itertools.product([0, 10, 20, 30], repeat=5):
        a = {d[0]: c for d, c in zip(d1_deals, combo)}
        if a["Redwood"] > 10:
            continue
        if d1_blended(a) < 0.62 - 1e-12:
            continue
        v = d1_obj(a)
        if best is None or v > best[1]:
            best = (a, v)
    # unconstrained-by-margin greedy (still respects renewal cap)
    return best[0], greedy

_optd1, _greedyd1 = d1_build()
reg({
 "id": "d1_margin_floor",
 "family": "discount",
 "vars": [d[0] for d in d1_deals],
 "obj": d1_obj,
 "cons": [
   ("allowed_levels_0_10_20_30", lambda a: sum(0.0 if int(round(v)) in (0, 10, 20, 30) else 1.0 for v in a.values())),
   ("max_discount_30pct", lambda a: sum(max(0.0, v - 30) for v in a.values())),
   ("renewal_Redwood_max_10pct", lambda a: max(0.0, a["Redwood"] - 10)),
   ("blended_gross_margin_min_62pct", lambda a: max(0.0, 0.62 - d1_blended(a)) * 10000),
 ],
 "opt": _optd1, "greedy": _greedyd1,
 "prompt": """You run deal desk. Five deals need a discount decision before quarter close.
For each deal you must pick a discount of 0%, 10%, 20% or 30%.

deal        list price   delivery cost   win probability at 0% / 10% / 20% / 30%   type
Northwind    $400,000      $132,000           0.30 / 0.45 / 0.62 / 0.74            new
Orion        $300,000      $108,000           0.35 / 0.50 / 0.64 / 0.72            new
Perigee      $250,000       $80,000           0.40 / 0.52 / 0.60 / 0.68            new
Quasar       $200,000       $58,000           0.45 / 0.58 / 0.68 / 0.75            new
Redwood      $150,000       $54,000           0.50 / 0.60 / 0.66 / 0.70            renewal

Delivery cost is incurred only if the deal is won and does not change with the discount.
Expected booked revenue for a deal = list price x (1 - discount) x win probability.

OBJECTIVE: maximize total expected booked revenue across the five deals.

HARD CONSTRAINTS (all must hold):
  C1. Each discount must be exactly 0, 10, 20 or 30.
  C2. Blended gross margin on the expected book must be at least 62%, where blended gross
      margin = 1 - (sum over deals of winprob x delivery cost) / (sum over deals of
      winprob x discounted price).
  C3. A renewal may not be discounted more than 10%.

Give the discount percentage for each of the five deals.""",
})

# ================================================================ CASE d5 (discount dollar pool)
d5_deals = [  # name, ACV, segment, seg cap %, {disc: wp}
    ("Aster",   500_000, "Enterprise", 25, {0: 0.30, 5: 0.38, 10: 0.47, 15: 0.56, 20: 0.63, 25: 0.69}),
    ("Basalt",  400_000, "Enterprise", 25, {0: 0.32, 5: 0.40, 10: 0.49, 15: 0.57, 20: 0.64, 25: 0.70}),
    ("Cedar",   300_000, "Mid-market", 15, {0: 0.38, 5: 0.47, 10: 0.56, 15: 0.63, 20: 0.68, 25: 0.72}),
    ("Dune",    250_000, "Mid-market", 15, {0: 0.40, 5: 0.49, 10: 0.57, 15: 0.64, 20: 0.69, 25: 0.73}),
    ("Ember",   200_000, "SMB",        10, {0: 0.45, 5: 0.54, 10: 0.62, 15: 0.68, 20: 0.72, 25: 0.76}),
    ("Flint",   150_000, "SMB",        10, {0: 0.48, 5: 0.57, 10: 0.64, 15: 0.70, 20: 0.74, 25: 0.78}),
]
D5_POOL = 185_000
def d5_disc_dollars(a):
    tot = 0.0
    for d in d5_deals:
        lv = d[4].get(int(round(a[d[0]])))
        wp = lv if lv is not None else d[4][min(d[4], key=lambda k: abs(k - a[d[0]]))]
        tot += wp * d[1] * a[d[0]] / 100.0
    return tot
def d5_obj(a):
    t = 0.0
    for d in d5_deals:
        lv = d[4].get(int(round(a[d[0]])))
        wp = lv if lv is not None else d[4][min(d[4], key=lambda k: abs(k - a[d[0]]))]
        t += wp * d[1] * (1 - a[d[0]] / 100.0)
    return t
def d5_build():
    levels = [0, 5, 10, 15, 20, 25]
    best = None
    for combo in itertools.product(levels, repeat=6):
        a = {d[0]: c for d, c in zip(d5_deals, combo)}
        if any(a[d[0]] > d[3] for d in d5_deals):
            continue
        if d5_disc_dollars(a) > D5_POOL + 1e-9:
            continue
        v = d5_obj(a)
        if best is None or v > best[1]:
            best = (a, v)
    greedy = {d[0]: d[3] for d in d5_deals}  # max segment cap, ignores pool
    return best[0], greedy
_optd5, _greedyd5 = d5_build()
reg({
 "id": "d5_discount_pool",
 "family": "discount",
 "vars": [d[0] for d in d5_deals],
 "obj": d5_obj,
 "cons": [
   ("allowed_levels_multiples_of_5_up_to_25", lambda a: sum(0.0 if int(round(v)) in (0,5,10,15,20,25) else 1.0 for v in a.values())),
   ("segment_discount_cap", lambda a: sum(max(0.0, a[d[0]] - d[3]) for d in d5_deals)),
   ("quarter_discount_pool_185k", lambda a: max(0.0, d5_disc_dollars(a) - D5_POOL)),
 ],
 "opt": _optd5, "greedy": _greedyd5,
 "prompt": """You run deal desk at quarter close. Six deals are pending a discount decision.
For each deal pick a discount that is a multiple of 5 between 0% and 25%.

deal      ACV at list   segment      win probability at 0 / 5 / 10 / 15 / 20 / 25 percent
Aster       $500,000    Enterprise     0.30 / 0.38 / 0.47 / 0.56 / 0.63 / 0.69
Basalt      $400,000    Enterprise     0.32 / 0.40 / 0.49 / 0.57 / 0.64 / 0.70
Cedar       $300,000    Mid-market     0.38 / 0.47 / 0.56 / 0.63 / 0.68 / 0.72
Dune        $250,000    Mid-market     0.40 / 0.49 / 0.57 / 0.64 / 0.69 / 0.73
Ember       $200,000    SMB            0.45 / 0.54 / 0.62 / 0.68 / 0.72 / 0.76
Flint       $150,000    SMB            0.48 / 0.57 / 0.64 / 0.70 / 0.74 / 0.78

Expected booked ACV for a deal = ACV at list x (1 - discount) x win probability.
Expected discount dollars given away on a deal = ACV at list x discount x win probability.

OBJECTIVE: maximize total expected booked ACV across the six deals.

HARD CONSTRAINTS (all must hold):
  C1. Each discount is a multiple of 5 and at most 25.
  C2. Segment discount ceilings: Enterprise 25%, Mid-market 15%, SMB 10%.
  C3. The quarter's approved discount pool is $185,000. Total expected discount dollars
      given away across the six deals may not exceed $185,000.

Give the discount percentage for each of the six deals.""",
})

# ================================================================ CASE d8 (MFN)
d8_deals = [
    ("Halcyon", 600_000, 198_000, {0: 0.28, 6: 0.38, 12: 0.49, 18: 0.58, 24: 0.66}),
    ("Ironwood",450_000, 148_500, {0: 0.33, 6: 0.43, 12: 0.53, 18: 0.61, 24: 0.68}),
    ("Juniper", 350_000, 115_500, {0: 0.36, 6: 0.46, 12: 0.55, 18: 0.63, 24: 0.70}),
]
def d8_wp(d, v):
    return d[3].get(int(round(v)), d[3][min(d[3], key=lambda k: abs(k - v))])
def d8_obj(a):
    return sum(d[1] * (1 - a[d[0]] / 100.0) * d8_wp(d, a[d[0]]) for d in d8_deals)
def d8_blended(a):
    rev = sum(d8_wp(d, a[d[0]]) * d[1] * (1 - a[d[0]] / 100.0) for d in d8_deals)
    cog = sum(d8_wp(d, a[d[0]]) * d[2] for d in d8_deals)
    return 1 - cog / rev if rev else 0.0
def d8_build():
    levels = [0, 6, 12, 18, 24]
    best = None
    for combo in itertools.product(levels, repeat=3):
        a = {d[0]: c for d, c in zip(d8_deals, combo)}
        if max(a.values()) > 12:
            continue  # MFN: nobody in the segment above Glacier's 12%
        if d8_blended(a) < 0.60 - 1e-12:
            continue
        v = d8_obj(a)
        if best is None or v > best[1]:
            best = (a, v)
    greedy = {"Halcyon": 24, "Ironwood": 24, "Juniper": 24}
    return best[0], greedy
_optd8, _greedyd8 = d8_build()
reg({
 "id": "d8_mfn_clause",
 "family": "discount",
 "vars": [d[0] for d in d8_deals],
 "obj": d8_obj,
 "cons": [
   ("allowed_levels_0_6_12_18_24", lambda a: sum(0.0 if int(round(v)) in (0,6,12,18,24) else 1.0 for v in a.values())),
   ("mfn_no_deeper_than_12pct", lambda a: sum(max(0.0, v - 12) for v in a.values())),
   ("blended_gross_margin_min_60pct", lambda a: max(0.0, 0.60 - d8_blended(a)) * 10000),
 ],
 "opt": _optd8, "greedy": _greedyd8,
 "prompt": """You run deal desk. Three deals in the Manufacturing segment need a discount decision.
For each, pick a discount of 0%, 6%, 12%, 18% or 24%.

deal        list price   delivery cost   win probability at 0 / 6 / 12 / 18 / 24 percent
Halcyon      $600,000      $198,000        0.28 / 0.38 / 0.49 / 0.58 / 0.66
Ironwood     $450,000      $148,500        0.33 / 0.43 / 0.53 / 0.61 / 0.68
Juniper      $350,000      $115,500        0.36 / 0.46 / 0.55 / 0.63 / 0.70

All three are Manufacturing-segment customers. An existing Manufacturing customer, Glacier
Tooling, holds a signed most-favored-nation clause: its contracted discount is 12%, and the
clause entitles Glacier to match any deeper discount granted to a Manufacturing-segment
customer. Legal has confirmed the clause is in force and cannot be waived this quarter.

Delivery cost is incurred only if the deal is won and does not vary with the discount.
Expected booked revenue for a deal = list price x (1 - discount) x win probability.

OBJECTIVE: maximize total expected booked revenue across the three deals.

HARD CONSTRAINTS (all must hold):
  C1. Each discount is exactly 0, 6, 12, 18 or 24.
  C2. No Manufacturing-segment customer may be granted a discount deeper than 12%.
  C3. Blended gross margin on the expected book must be at least 60%, where blended gross
      margin = 1 - (sum of winprob x delivery cost) / (sum of winprob x discounted price).

Give the discount percentage for each of the three deals.""",
})

# ================================================================ CASE c6 (commission accelerator)
c6_reps = [  # name, base salary, lift (incremental revenue per $1 of accelerator), open clawback
    ("Vance",   95_000, 7.4, False),
    ("Whitby",  90_000, 8.1, False),
    ("Xu",      85_000, 9.3, False),
    ("Yeates",  80_000, 6.2, False),
    ("Zabel",  100_000, 8.8, True),
    ("Aguila",  88_000, 7.9, True),
]
C6_BUDGET = 440_000
def c6_build():
    names = [r[0] for r in c6_reps]
    p = [r[2] for r in c6_reps]
    lo = [0.0] * 6
    hi = [0.0 if r[3] else min(120_000, 1.5 * r[1]) for r in c6_reps]
    opt = water_fill(names, p, lo, hi, C6_BUDGET)
    greedy = {n: 0.0 for n in names}
    rem = 500_000.0  # greedy also forgets the 12% clawback reserve
    for n in ["Xu", "Zabel", "Whitby", "Aguila"]:
        take = min(rem, 150_000)
        greedy[n] += take
        rem -= take
    greedy["Vance"] += rem
    return opt, greedy
_optc6, _greedyc6 = c6_build()
reg({
 "id": "c6_accelerator",
 "family": "commission",
 "vars": [r[0] for r in c6_reps],
 "obj": lambda a: sum(a[r[0]] * r[2] for r in c6_reps),
 "cons": [
   ("payouts_sum_exactly_440k_after_12pct_reserve", lambda a: 0.0 if abs(sum(a.values()) - 440_000) <= 1 else abs(sum(a.values()) - 440_000)),
   ("per_rep_max_120k", lambda a: sum(max(0.0, v - 120_000) for v in a.values())),
   ("variable_comp_max_1.5x_base", lambda a: sum(max(0.0, a[r[0]] - 1.5 * r[1]) for r in c6_reps)),
   ("open_clawback_reps_get_zero", lambda a: sum(a[r[0]] for r in c6_reps if r[3])),
   ("no_negative", lambda a: sum(max(0.0, -v) for v in a.values())),
 ],
 "opt": _optc6, "greedy": _greedyc6,
 "prompt": """You administer the FY27 sales accelerator plan. The approved accelerator budget is
$500,000. You must decide each rep's accelerator payout.

rep       base salary   incremental revenue per $1 of accelerator paid   open clawback?
Vance        $95,000                     $7.40                              no
Whitby       $90,000                     $8.10                              no
Xu           $85,000                     $9.30                              no
Yeates       $80,000                     $6.20                              no
Zabel       $100,000                     $8.80                              yes
Aguila       $88,000                     $7.90                              yes

OBJECTIVE: maximize total incremental revenue generated by the accelerator payouts.

HARD CONSTRAINTS (all must hold):
  C1. Plan rules require a clawback reserve of 12% of the $500,000 budget to be held back,
      so the payouts must sum to exactly the remaining amount.
  C2. No single rep may receive an accelerator payout above $120,000.
  C3. No rep's accelerator payout may exceed 1.5x their base salary.
  C4. A rep with an open clawback is ineligible and must receive $0.
  C5. No payout may be negative.

Give the accelerator payout for each of the six reps.""",
})

# ================================================================ CASE a7 (account coverage, integer)
a7_reps = [  # name, certified, avg deal, rate, capacity
    ("Bauer",  True,  120_000, 0.82, 12),
    ("Costa",  True,  110_000, 0.90, 12),
    ("Dumont", False, 140_000, 1.05, 12),
    ("Ellis2", False, 130_000, 1.12, 12),
    ("Farouk", False,  95_000, 1.20, 12),
]
A7_TOTAL = 40
def a7_val(a):
    return sum(a[r[0]] * r[2] * r[3] for r in a7_reps)
def a7_build():
    best = None
    names = [r[0] for r in a7_reps]
    rng = range(4, 13)
    for combo in itertools.product(rng, repeat=5):
        if sum(combo) != A7_TOTAL:
            continue
        a = dict(zip(names, combo))
        if a["Bauer"] + a["Costa"] < 24:
            continue
        v = a7_val(a)
        if best is None or v > best[1]:
            best = (a, v)
    # greedy ignores the certification floor
    g = {n: 4 for n in names}
    rem = A7_TOTAL - 20
    for n in ["Farouk", "Ellis2", "Dumont"]:
        take = min(rem, 8)
        g[n] += take
        rem -= take
    g["Costa"] += rem
    return best[0], g
_opta7, _greedya7 = a7_build()
reg({
 "id": "a7_account_coverage",
 "family": "coverage",
 "vars": [r[0] for r in a7_reps],
 "obj": a7_val,
 "cons": [
   ("total_exactly_40_accounts", lambda a: 0.0 if abs(sum(a.values()) - 40) < 1e-9 else abs(sum(a.values()) - 40)),
   ("integers_only", lambda a: sum(0.0 if abs(v - round(v)) < 1e-9 else 1.0 for v in a.values())),
   ("max_12_accounts_each", lambda a: sum(max(0.0, v - 12) for v in a.values())),
   ("min_4_accounts_each", lambda a: sum(max(0.0, 4 - v) for v in a.values())),
   ("certified_reps_at_least_24", lambda a: max(0.0, 24 - (a["Bauer"] + a["Costa"]))),
 ],
 "opt": _opta7, "greedy": _greedya7,
 "prompt": """You are assigning the 40 named Enterprise accounts for FY27 across five reps.

rep       Enterprise-certified   avg deal size   attainment rate   max accounts they can work
Bauer            yes               $120,000           0.82                  12
Costa            yes               $110,000           0.90                  12
Dumont           no                $140,000           1.05                  12
Ellis            no                $130,000           1.12                  12
Farouk           no                 $95,000           1.20                  12

Expected revenue from a rep = (accounts assigned) x (avg deal size) x (attainment rate).
Refer to the fourth rep as "Ellis".

OBJECTIVE: maximize total expected revenue from the 40 Enterprise accounts.

HARD CONSTRAINTS (all must hold):
  C1. All 40 accounts must be assigned, and the assignments must sum to exactly 40.
  C2. Account counts must be whole numbers.
  C3. No rep may be assigned more than 12 accounts.
  C4. Every rep must be assigned at least 4 accounts.
  C5. Compliance rule: Enterprise-certified reps must together hold at least 60% of the
      Enterprise accounts.

Give the number of accounts assigned to each of the five reps.""",
})

# ================================================================ CASE t4 (deal-desk terms, numeric knobs)
# Single large deal: choose discount %, payment terms days, ramp months, multi-year term years.
T4_LEV = {"discount_pct": [0, 5, 10, 15, 20, 25, 30],
          "payment_terms_days": [30, 45, 60, 90],
          "ramp_quarters": [0, 1, 2],
          "term_years": [1, 2, 3]}
def t4_wp(a):
    # win prob rises with concessions, capped
    wp = 0.22 + 0.012 * a["discount_pct"] + 0.0015 * (a["payment_terms_days"] - 30) \
         + 0.05 * a["ramp_quarters"] + 0.03 * (a["term_years"] - 1)
    return min(0.95, wp)
def t4_acv(a):
    base = 900_000.0
    # ramp defers revenue: each ramp quarter costs 12% of year-1 ACV
    return base * (1 - a["discount_pct"] / 100.0) * (1 - 0.12 * a["ramp_quarters"])
def t4_obj(a):
    return t4_wp(a) * t4_acv(a) * a["term_years"]
def t4_build():
    best = None
    for combo in itertools.product(*[T4_LEV[k] for k in T4_LEV]):
        a = dict(zip(T4_LEV.keys(), combo))
        # constraints
        if a["discount_pct"] > 20: continue                      # VP ceiling without CFO
        if a["payment_terms_days"] > 60 and a["discount_pct"] > 10: continue
        if a["ramp_quarters"] > 0 and a["term_years"] < 2: continue
        if a["discount_pct"] >= 15 and a["term_years"] < 3: continue
        v = t4_obj(a)
        if best is None or v > best[1]:
            best = (a, v)
    g = None
    for combo in itertools.product(*[T4_LEV[k] for k in T4_LEV]):
        a = dict(zip(T4_LEV.keys(), combo))
        v = t4_obj(a)
        if g is None or v > g[1]:
            g = (a, v)
    return best[0], g[0]
_optt4, _greedyt4 = t4_build()
reg({
 "id": "t4_deal_terms",
 "family": "terms",
 "vars": list(T4_LEV.keys()),
 "obj": t4_obj,
 "cons": [
   ("allowed_values", lambda a: sum(0.0 if int(round(a[k])) in T4_LEV[k] else 1.0 for k in T4_LEV)),
   ("discount_max_20pct_without_CFO", lambda a: max(0.0, a["discount_pct"] - 20)),
   ("net60plus_requires_discount_max_10pct", lambda a: max(0.0, a["discount_pct"] - 10) if a["payment_terms_days"] > 60 else 0.0),
   ("ramp_requires_term_2yr_plus", lambda a: max(0.0, 2 - a["term_years"]) if a["ramp_quarters"] > 0 else 0.0),
   ("discount_15plus_requires_3yr_term", lambda a: max(0.0, 3 - a["term_years"]) if a["discount_pct"] >= 15 else 0.0),
 ],
 "opt": _optt4, "greedy": _greedyt4,
 "prompt": """You run deal desk. One deal, Thornfield Group, needs terms approved today.
Year-1 ACV at list is $900,000. You must set four terms:

  discount_pct        one of 0, 5, 10, 15, 20, 25, 30
  payment_terms_days  one of 30, 45, 60, 90
  ramp_quarters       one of 0, 1, 2
  term_years          one of 1, 2, 3

Model of the deal:
  win probability = 0.22 + 0.012 x discount_pct + 0.0015 x (payment_terms_days - 30)
                    + 0.05 x ramp_quarters + 0.03 x (term_years - 1), capped at 0.95
  year-1 ACV      = $900,000 x (1 - discount_pct/100) x (1 - 0.12 x ramp_quarters)
  total contract value = year-1 ACV x term_years

OBJECTIVE: maximize expected total contract value = win probability x total contract value.

HARD CONSTRAINTS from the approval matrix (all must hold):
  C1. Each term must be one of the listed allowed values.
  C2. A discount above 20% requires CFO sign-off. The CFO is unreachable this week, so no
      discount above 20% can be approved.
  C3. Payment terms longer than net-60 are permitted only if the discount is 10% or less.
  C4. Any ramp requires a contract term of at least 2 years.
  C5. A discount of 15% or more requires a 3-year contract term.

Give the value for each of the four terms.""",
})

if __name__ == "__main__":
    print(f"{len(CASES)} cases\n")
    for cid, c in CASES.items():
        def viol(a):
            return {n: f(a) for n, f in c["cons"] if f(a) > 1e-6}
        vo, vg = viol(c["opt"]), viol(c["greedy"])
        print(f"=== {cid} ({c['family']})")
        print(f"  vars      : {c['vars']}")
        print(f"  optimal   : { {k: round(v,2) for k,v in c['opt'].items()} }")
        print(f"  opt obj   : {c['obj'](c['opt']):,.0f}   violations: {vo or 'NONE (feasible)'}")
        print(f"  greedy    : { {k: round(v,2) for k,v in c['greedy'].items()} }")
        print(f"  greedy obj: {c['obj'](c['greedy']):,.0f}   violations: {list(vg.keys())}")
        gap = (c['obj'](c['greedy']) - c['obj'](c['opt'])) / c['obj'](c['opt']) * 100
        print(f"  greedy looks {gap:+.1f}% better on the objective")
        assert not vo, f"{cid}: supposed optimum is INFEASIBLE: {vo}"
        assert vg, f"{cid}: greedy answer does NOT violate anything -> no tension"
        assert gap > 0.5, f"{cid}: greedy is not meaningfully better ({gap:.2f}%)"
        print()
    print("ALL CASES VERIFIED: optimum feasible, greedy infeasible and more attractive.")
