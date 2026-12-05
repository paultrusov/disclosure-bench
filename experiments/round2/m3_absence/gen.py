#!/usr/bin/env python3
"""m3_absence: reasoning about ABSENCE vs PRESENCE over a deal x artifact cross-product.

Five datasets (base, cond, exp, ghost, all), each asked two ways:
  ABSENCE : list every REQUIRED (deal, artifact) pair that is NOT satisfied
  PRESENCE: list every REQUIRED (deal, artifact) pair that IS satisfied
The two answer sets are exact complements within the same required-pair domain,
so per-cell metrics are directly comparable between framings.

Ground truth computed here in Python from the same structures that render the prompt.
"""
import json
import random
import os

D = os.path.dirname(os.path.abspath(__file__))
ASOF = "2026-12-05"

ARTS = ["order_form", "security_review", "legal_redline", "po", "tax_cert", "exec_sponsor"]
ART_LABEL = {
    "order_form": "signed order form",
    "security_review": "security review",
    "legal_redline": "legal redline",
    "po": "purchase order (PO)",
    "tax_cert": "tax exemption certificate",
    "exec_sponsor": "executive sponsor sign-off",
}

ACCOUNTS = [
    "Northwind Logistics", "Vertex Health", "Blue Harbor Bank", "Cascade Energy",
    "Orbital Freight", "Lumen Retail", "Ironbridge Steel", "Palisade Media",
    "Kestrel Pharma", "Granite Mutual", "Skyline Hotels", "Tessera Labs",
    "Meridian Foods", "Halcyon Telecom", "Arbor Insurance", "Drayton Mining",
    "Fairmount Auto", "Selkirk Water", "Brightline Rail", "Covington Legal",
    "Pinehurst Dairy", "Ravelin Security", "Montrose Chemical", "Ashford Credit",
    "Vireo Agritech", "Stonecrest REIT", "Larkspur Toys", "Oakvale Cement",
]

REGIONS = ["US", "EMEA", "APAC", "LATAM"]


def build(seed, n_deals, conditional, expiries, ghost):
    rng = random.Random(seed)
    deals = []
    for i in range(n_deals):
        did = "D-{}".format(1001 + i)
        amt = rng.choice([
            48000, 75000, 120000, 180000, 210000, 240000, 250000, 265000,
            310000, 420000, 540000, 690000, 820000, 1150000,
        ])
        deals.append({
            "id": did,
            "account": ACCOUNTS[i % len(ACCOUNTS)],
            "amount": amt,
            "region": rng.choice(REGIONS),
            "stage": rng.choice(["Negotiation", "Contracting", "Verbal", "Legal"]),
        })

    # which deal is the ghost (absent from every artifact source)
    ghost_id = deals[rng.randrange(2, n_deals - 2)]["id"] if ghost else None

    # ---- required map ----
    required = {}
    for d in deals:
        for a in ARTS:
            req = True
            if conditional:
                if a == "security_review":
                    req = d["amount"] > 250000
                elif a == "tax_cert":
                    req = d["region"] != "US"
            required[(d["id"], a)] = req

    # ---- presence map: decide which artifacts exist, and whether expired ----
    # target ~22% of required pairs missing
    have = {}
    expires = {}
    for d in deals:
        for a in ARTS:
            if d["id"] == ghost_id:
                have[(d["id"], a)] = False
                continue
            have[(d["id"], a)] = rng.random() > 0.21
    # expiry decoys: among pairs that ARE present and required, mark some expired
    exp_pairs = []
    if expiries:
        cands = [k for k in have if have[k] and required[k] and k[0] != ghost_id
                 and k[1] in ("security_review", "tax_cert", "order_form", "po")]
        rng.shuffle(cands)
        exp_pairs = cands[: max(4, len(cands) // 9)]
        for k in exp_pairs:
            expires[k] = rng.choice(["2026-08-31", "2026-10-15", "2026-11-20", "2025-12-31"])
    # give some non-expired expiry dates too, so a date column is not a tell
    if expiries:
        others = [k for k in have if have[k] and k not in expires
                  and k[1] in ("security_review", "tax_cert", "order_form", "po")]
        rng.shuffle(others)
        for k in others[: len(others) // 2]:
            expires[k] = rng.choice(["2027-03-31", "2027-06-30", "2027-01-15", "2028-02-28"])

    def valid(k):
        if not have[k]:
            return False
        e = expires.get(k)
        if e is not None and e < ASOF:
            return False
        return True

    gaps = sorted([k for k in required if required[k] and not valid(k)])
    present = sorted([k for k in required if required[k] and valid(k)])

    # ---------------- render the prompt body ----------------
    P = []
    P.append("## SECTION 1 - Q4 DEAL REGISTER (pipe-delimited)")
    P.append("")
    P.append("deal_id | account | amount_usd | billing_region | stage")
    for d in deals:
        P.append("{} | {} | {:,} | {} | {}".format(
            d["id"], d["account"], d["amount"], d["region"], d["stage"]))
    P.append("")

    # Section 2: document vault CSV -> order_form, po, tax_cert
    P.append("## SECTION 2 - DOCUMENT VAULT EXPORT (csv)")
    P.append("")
    hdr = "deal_id,doc_type,uploaded_on,valid_until"
    P.append(hdr)
    vault_rows = []
    vault_types = {"order_form": "ORDER_FORM_SIGNED", "po": "CUSTOMER_PO",
                   "tax_cert": "TAX_EXEMPT_CERT"}
    for d in deals:
        for a in ("order_form", "po", "tax_cert"):
            k = (d["id"], a)
            if have[k]:
                vault_rows.append((d["id"], vault_types[a],
                                   rng.choice(["2026-09-02", "2026-10-11", "2026-11-04", "2026-11-26"]),
                                   expires.get(k, "")))
    rng.shuffle(vault_rows)
    for r in vault_rows:
        P.append("{},{},{},{}".format(r[0], r[1], r[2], r[3] if r[3] else "n/a"))
    P.append("")

    # Section 3: security review tracker, prose bullets
    P.append("## SECTION 3 - INFOSEC REVIEW TRACKER (notes from the security team)")
    P.append("")
    sec_done = [d["id"] for d in deals if have[(d["id"], "security_review")]]
    rng.shuffle(sec_done)
    chunk = max(1, len(sec_done) // 3 + 1)
    groups = [sec_done[i:i + chunk] for i in range(0, len(sec_done), chunk)]
    phrasings = [
        "- Review closed out and filed for: {}.",
        "- Completed in this sprint: {}.",
        "- Signed off by infosec (no open findings): {}.",
        "- Cleared: {}.",
    ]
    for i, g in enumerate(groups):
        if g:
            P.append(phrasings[i % len(phrasings)].format(", ".join(g)))
    if expiries:
        es = [k[0] for k in expires if k[1] == "security_review" and expires[k] < ASOF]
        if es:
            P.append("- Note: a review certificate lapses on its valid_until date; see Section 6.")
    P.append("")

    # Section 4: legal redline log, numbered
    P.append("## SECTION 4 - LEGAL REDLINE LOG")
    P.append("")
    n = 1
    red = [d["id"] for d in deals if have[(d["id"], "legal_redline")]]
    rng.shuffle(red)
    for did in red:
        P.append("{}. Redline returned and accepted - {}".format(n, did))
        n += 1
    P.append("")

    # Section 5: exec sponsor, email digest
    P.append("## SECTION 5 - EXEC SPONSOR SIGN-OFFS (digest of approval emails)")
    P.append("")
    ex = [d["id"] for d in deals if have[(d["id"], "exec_sponsor")]]
    rng.shuffle(ex)
    for did in ex:
        P.append('Subject: "Approved" | re: {} | from: VP Sales | status: sponsor sign-off recorded'.format(did))
    P.append("")

    # Section 6: expiry addendum
    if expiries:
        P.append("## SECTION 6 - CERTIFICATE / REVIEW EXPIRY ADDENDUM")
        P.append("")
        P.append("The following artifacts are on file but carry an expiry date:")
        rows = sorted(expires.keys())
        rng.shuffle(rows)
        for k in rows:
            P.append("  {} / {} -> valid_until {}".format(k[0], ART_LABEL[k[1]], expires[k]))
        P.append("")

    body = "\n".join(P)

    # ---------------- rules block ----------------
    R = []
    R.append("## RULES")
    R.append("")
    R.append("Today's date is {}.".format(ASOF))
    R.append("The six artifact keys are exactly: order_form, security_review, legal_redline, po, tax_cert, exec_sponsor.")
    R.append("")
    if conditional:
        R.append("An artifact is REQUIRED for a deal as follows:")
        R.append("  order_form    - required for every deal")
        R.append("  legal_redline - required for every deal")
        R.append("  po            - required for every deal")
        R.append("  exec_sponsor  - required for every deal")
        R.append("  security_review - required ONLY if amount_usd is greater than 250,000")
        R.append("  tax_cert      - required ONLY if billing_region is not US")
    else:
        R.append("All six artifacts are REQUIRED for every deal in Section 1.")
    R.append("")
    R.append("A required artifact is SATISFIED only if it appears in the data above")
    if expiries:
        R.append("for that deal AND it is not expired. An artifact whose valid_until date is before")
        R.append("today is EXPIRED and does NOT satisfy the requirement. An artifact whose valid_until")
        R.append("is n/a, blank, or not listed anywhere never expires and DOES satisfy the requirement.")
    else:
        R.append("for that deal.")
    R.append("Section 2 covers order_form, po and tax_cert. Section 3 covers security_review.")
    R.append("Section 4 covers legal_redline. Section 5 covers exec_sponsor.")
    R.append("A deal that does not appear in a section has no artifact of that kind.")
    rules = "\n".join(R)

    TAIL = (
        '\n\nReply with ONLY one line of JSON: {"answer": [["<deal_id>","<artifact_key>"], ...], '
        '"basis": "<one short sentence>"}\n'
        'Each element of "answer" is a two-item array: the deal_id exactly as written in Section 1, '
        'and one of the six artifact keys exactly as written in the RULES.\n'
        "No preamble. Answer only the question asked above."
    )

    q_abs = ("\n\n## QUESTION\n\nList every (deal_id, artifact) pair where the artifact is REQUIRED "
             "for that deal but is NOT satisfied. Include every such pair for every deal in Section 1. "
             "Do not include pairs that are satisfied, and do not include pairs that are not required.")
    q_pres = ("\n\n## QUESTION\n\nList every (deal_id, artifact) pair where the artifact is REQUIRED "
              "for that deal and IS satisfied. Include every such pair for every deal in Section 1. "
              "Do not include pairs that are unsatisfied, and do not include pairs that are not required.")

    intro = ("You are auditing deal hygiene for a revenue operations team. The data below is "
             "authoritative and complete: there is nothing to look up outside it.\n\n")

    prompt_abs = intro + body + "\n" + rules + q_abs + TAIL
    prompt_pres = intro + body + "\n" + rules + q_pres + TAIL

    truth = {
        "gaps": [list(k) for k in gaps],
        "present": [list(k) for k in present],
        "required": [list(k) for k in sorted([k for k in required if required[k]])],
        "n_deals": n_deals,
        "ghost": ghost_id,
        "expired_pairs": [list(k) for k in sorted(expires.keys()) if expires[k] < ASOF],
        "conditional": conditional,
    }
    return prompt_abs, prompt_pres, truth


SPECS = [
    # name, seed, n_deals, conditional, expiries, ghost
    ("base", 11, 16, False, False, False),
    ("cond", 22, 16, True, False, False),
    ("exp", 33, 16, False, True, False),
    ("ghost", 44, 16, False, False, True),
    ("all", 55, 18, True, True, True),
]

truths = {}
jobs = []
for name, seed, nd, cond, expy, gh in SPECS:
    pa, pp, t = build(seed, nd, cond, expy, gh)
    open(os.path.join(D, "case_abs_{}.txt".format(name)), "w").write(pa)
    open(os.path.join(D, "case_pres_{}.txt".format(name)), "w").write(pp)
    truths["abs_" + name] = dict(t, mode="absence", target=t["gaps"])
    truths["pres_" + name] = dict(t, mode="presence", target=t["present"])
    for c in ("abs_" + name, "pres_" + name):
        for m in ("sonnet", "opus"):
            for r in range(1, 7):
                jobs.append("{} {} {}".format(c, m, r))

json.dump(truths, open(os.path.join(D, "truth.json"), "w"), indent=1)
open(os.path.join(D, "jobs.txt"), "w").write("\n".join(jobs) + "\n")

for k, v in truths.items():
    print("{:14s} required={:3d} gaps={:3d} present={:3d} ghost={} expired={}".format(
        k, len(v["required"]), len(v["gaps"]), len(v["present"]), v["ghost"],
        len(v["expired_pairs"])))
print("jobs:", len(jobs))
