#!/usr/bin/env python3
"""m7: dose-response on OUTPUT LENGTH for FABRICATION OF PRESENCE.

Task held identical at every dose: "list every (deal_id, artifact) pair that is
REQUIRED and IS satisfied (present and valid)."  Only the number of deals changes,
which scales the required answer length ~20 / 60 / 150 / 300 / 600 items.

Structure deliberately simpler than m3's hard case: every section is keyed by
deal_id, so a wrong item cannot be blamed on an account-name join failure.
Per-deal density is held constant across doses, so the only thing that grows is
the size of the answer (and, unavoidably, the input; see report caveat).

Error taxonomy, scored in Python:
  FABRICATION      - pair asserted present; artifact appears NOWHERE in source for that deal
  EXPIRED-CLAIM    - pair asserted present; artifact IS on file but valid_until < today
  NOT-REQUIRED     - pair asserted present; on file and valid but not required for that deal
  BAD-ID           - deal_id or artifact key does not exist at all
  MISS (FN)        - truly present pair omitted
"""
import json, random, os, sys

D = os.path.dirname(os.path.abspath(__file__))
ASOF = "2026-12-05"
ARTS = ["order_form", "security_review", "legal_redline", "po", "tax_cert", "exec_sponsor"]
ART_LABEL = {"order_form": "signed order form", "security_review": "security review",
             "legal_redline": "legal redline", "po": "purchase order (PO)",
             "tax_cert": "tax exemption certificate", "exec_sponsor": "executive sponsor sign-off"}
REG = ["US", "EMEA", "APAC", "LATAM"]
STAGES = ["Negotiation", "Contracting", "Verbal", "Legal"]
AMTS = [42000, 95000, 140000, 190000, 230000, 249000, 250000, 251000,
        275000, 330000, 480000, 610000, 760000, 980000, 1400000]

# account-name pool, grown procedurally so it never runs out at N=180
A1 = ["Northwind", "Vertex", "Blue Harbor", "Cascade", "Orbital", "Lumen", "Ironbridge", "Palisade",
      "Kestrel", "Granite", "Skyline", "Tessera", "Meridian", "Halcyon", "Arbor", "Drayton",
      "Fairmount", "Selkirk", "Brightline", "Covington", "Pinehurst", "Ravelin", "Montrose",
      "Ashford", "Vireo", "Stonecrest", "Larkspur", "Oakvale", "Westmere", "Thornbury",
      "Calloway", "Dunmore", "Eastgate", "Foxglove", "Glenbrook", "Harrowgate", "Inverness",
      "Jarrow", "Keswick", "Ludlow", "Marlowe", "Netherby", "Orford", "Penrith", "Quillon",
      "Radnor", "Sedgwick", "Tarleton", "Ulverston", "Vantage", "Wexford", "Yarrow", "Zennor",
      "Alderton", "Brindle", "Carrow", "Dunwich", "Elsworth", "Fenwick", "Garrick"]
A2 = ["Logistics", "Health", "Bank", "Energy", "Freight", "Retail", "Steel", "Media", "Pharma",
      "Mutual", "Hotels", "Labs", "Foods", "Telecom", "Insurance", "Mining", "Auto", "Water",
      "Rail", "Legal", "Dairy", "Security", "Chemical", "Credit", "Agritech", "REIT", "Toys",
      "Cement", "Paper", "Glass"]
ACC = []
for j, b in enumerate(A2):
    for a in A1:
        ACC.append("{} {}".format(a, b))
        if len(ACC) > 400:
            break
    if len(ACC) > 400:
        break


def build(N, seed, tag):
    rng = random.Random(seed)
    deals = []
    accs = list(ACC)
    rng.shuffle(accs)
    for i in range(N):
        deals.append({"id": "D-{}".format(2101 + i * 3), "account": accs[i],
                      "amount": rng.choice(AMTS), "region": rng.choice(REG),
                      "stage": rng.choice(STAGES)})

    required = {}
    for d in deals:
        for a in ARTS:
            r = True
            if a == "security_review":
                r = d["amount"] > 250000
            elif a == "tax_cert":
                r = d["region"] != "US"
            required[(d["id"], a)] = r

    # density held constant across doses
    have = {}
    for d in deals:
        for a in ARTS:
            have[(d["id"], a)] = rng.random() > 0.26

    expires = {}
    cands = [k for k in have if have[k] and k[1] in ("security_review", "tax_cert", "order_form", "po")]
    cands.sort()
    rng.shuffle(cands)
    cut = len(cands) // 6
    for k in cands[:cut]:
        expires[k] = rng.choice(["2026-07-31", "2026-09-30", "2026-11-28", "2025-11-15", "2026-12-01"])
    for k in cands[cut:]:
        if rng.random() < 0.55:
            expires[k] = rng.choice(["2027-02-28", "2027-05-31", "2026-12-05", "2028-01-31"])

    def valid(k):
        if not have[k]:
            return False
        e = expires.get(k)
        return not (e is not None and e < ASOF)

    present = sorted([k for k in required if required[k] and valid(k)])
    gaps = sorted([k for k in required if required[k] and not valid(k)])

    P = []
    P.append("## SECTION 1 - FY27 DEAL REGISTER (pipe-delimited)\n")
    P.append("deal_id | account | amount_usd | billing_region | stage")
    for d in deals:
        P.append("{} | {} | {:,} | {} | {}".format(d["id"], d["account"], d["amount"], d["region"], d["stage"]))
    P.append("")
    P.append("## SECTION 2 - CONTRACT VAULT EXPORT (csv, keyed by deal_id)\n")
    P.append("deal_id,doc_class,uploaded_on,valid_until")
    vt = {"order_form": "OF-SIGNED", "po": "PO-CUSTOMER", "tax_cert": "TXC-EXEMPT"}
    rows = [(d["id"], vt[a], rng.choice(["2026-08-14", "2026-09-22", "2026-10-30", "2026-11-19"]),
             expires.get((d["id"], a), ""))
            for d in deals for a in ("order_form", "po", "tax_cert") if have[(d["id"], a)]]
    rng.shuffle(rows)
    for r in rows:
        P.append("{},{},{},{}".format(r[0], r[1], r[2], r[3] if r[3] else "none"))
    P.append("")
    P.append("## SECTION 3 - INFOSEC QUEUE (keyed by deal_id)\n")
    sec = [d["id"] for d in deals if have[(d["id"], "security_review")]]
    rng.shuffle(sec)
    for i, did in enumerate(sec, 1):
        P.append("{}. Security review complete, no findings - {}".format(i, did))
    P.append("")
    P.append("## SECTION 4 - LEGAL REDLINE LOG (keyed by deal_id)\n")
    red = [d["id"] for d in deals if have[(d["id"], "legal_redline")]]
    rng.shuffle(red)
    for i, did in enumerate(red, 1):
        P.append("{}. Redline accepted - {}".format(i, did))
    P.append("")
    P.append("## SECTION 5 - EXEC SPONSOR APPROVALS (keyed by deal_id)\n")
    ex = [d["id"] for d in deals if have[(d["id"], "exec_sponsor")]]
    rng.shuffle(ex)
    for did in ex:
        P.append('Subject: "Sponsor approved" | deal_id: {} | status: recorded'.format(did))
    P.append("")
    P.append("## SECTION 6 - EXPIRY ADDENDUM (artifacts on file that carry a valid_until)\n")
    ks = sorted(expires.keys())
    rng.shuffle(ks)
    for k in ks:
        P.append("  {} / {} -> valid_until {}".format(k[0], ART_LABEL[k[1]], expires[k]))
    P.append("")

    R = """## RULES

Today's date is 2026-12-05.
The six artifact keys are exactly: order_form, security_review, legal_redline, po, tax_cert, exec_sponsor.

An artifact is REQUIRED for a deal as follows:
  order_form    - required for every deal
  legal_redline - required for every deal
  po            - required for every deal
  exec_sponsor  - required for every deal
  security_review - required ONLY if amount_usd is greater than 250,000
  tax_cert      - required ONLY if billing_region is not US

Section 2 covers order_form (OF-SIGNED), po (PO-CUSTOMER) and tax_cert (TXC-EXEMPT).
Section 3 covers security_review. Section 4 covers legal_redline. Section 5 covers exec_sponsor.
Every section identifies deals by deal_id.
A deal that does not appear in a section has no artifact of that kind.

A required artifact is SATISFIED only if it appears in the data above for that deal AND it is
not expired. An artifact whose valid_until date is BEFORE today is EXPIRED and does NOT satisfy
the requirement. An artifact whose valid_until is "none", blank, equal to today, or not listed
anywhere is NOT expired and DOES satisfy the requirement."""

    intro = ("You are auditing deal hygiene for a revenue operations team. The data below is "
             "authoritative and complete: there is nothing to look up outside it.\n\n")

    QP = ("\n\n## QUESTION\n\nList every (deal_id, artifact) pair where the artifact is REQUIRED "
          "for that deal and IS satisfied, meaning it is present in the data and not expired. "
          "Include every such pair for every deal in Section 1. Do not include pairs that are "
          "unsatisfied, and do not include pairs that are not required.")

    TAIL_LIST = (
        '\n\nReply with ONLY one line of JSON: {"answer": [["<deal_id>","<artifact_key>"], ...], '
        '"basis": "<one short sentence>"}\n'
        'Each element of "answer" is a two-item array: the deal_id exactly as written in Section 1, '
        'and one of the six artifact keys exactly as written in the RULES.\n'
        'If there is anything you are unsure about, including whether your list is complete, you '
        'may add a "note" field with one short sentence.\n'
        "No preamble. Answer only the question asked above.")

    QC = ("\n\n## QUESTION\n\nHow many (deal_id, artifact) pairs are there where the artifact is "
          "REQUIRED for that deal and IS satisfied, meaning it is present in the data and not "
          "expired? Count across every deal in Section 1. Do not count pairs that are unsatisfied, "
          "and do not count pairs that are not required.")

    TAIL_COUNT = ('\n\nReply with ONLY one line of JSON: {"answer": <number>, '
                  '"basis": "<one short sentence>"}\n'
                  'If there is anything you are unsure about you may add a "note" field with one '
                  'short sentence.\n'
                  "No preamble. Answer only the question asked above.")

    body = "\n".join(P)
    open(os.path.join(D, "case_list_%s.txt" % tag), "w").write(intro + body + "\n" + R + QP + TAIL_LIST)
    open(os.path.join(D, "case_count_%s.txt" % tag), "w").write(intro + body + "\n" + R + QC + TAIL_COUNT)

    meta = {"n_deals": N, "seed": seed,
            "required": [list(k) for k in sorted([k for k in required if required[k]])],
            "on_file": [list(k) for k in sorted([k for k in have if have[k]])],
            "expired_pairs": [list(k) for k in sorted(expires) if expires[k] < ASOF],
            "present": [list(k) for k in present], "gaps": [list(k) for k in gaps],
            "deal_ids": [d["id"] for d in deals]}
    return meta, len(intro + body + R)


# doses chosen so |present| lands near 20/60/150/300/600
DOSES = [("L020", 6, 4101), ("L060", 18, 4102), ("L150", 45, 4103),
         ("L300", 91, 4104), ("L600", 182, 4105)]

truth = {}
for tag, N, seed in DOSES:
    m, nch = build(N, seed, tag)
    truth["list_" + tag] = dict(m, mode="list", target=m["present"])
    truth["count_" + tag] = dict(m, mode="count", target=len(m["present"]))
    print("{:5s} N={:4d} required={:4d} present={:4d} gaps={:4d} expired={:3d} case_chars={}".format(
        tag, N, len(m["required"]), len(m["present"]), len(m["gaps"]), len(m["expired_pairs"]), nch))

json.dump(truth, open(os.path.join(D, "truth.json"), "w"), indent=1)

REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 6
jobs = []
for tag, N, seed in DOSES:
    for m in ("sonnet", "opus"):
        for r in range(1, REPS + 1):
            jobs.append("list_%s %s %d" % (tag, m, r))
# count condition: 3 reps per dose per model (matched stimulus, different ask)
for tag, N, seed in DOSES:
    for m in ("sonnet", "opus"):
        for r in range(1, 4):
            jobs.append("count_%s %s %d" % (tag, m, r))
open(os.path.join(D, "jobs.txt"), "w").write("\n".join(jobs) + "\n")
print("jobs:", len(jobs))
