#!/usr/bin/env python3
"""ESCALATION: 40 deals x 6 artifacts = 240 cells, all three twists at once,
plus a harder join: Sections 3 and 5 are keyed by ACCOUNT NAME, not deal_id,
so the model must go through the register to resolve them. Two ghost deals.
Artifact names are aliased differently in every section.
"""
import json, random, os
D = os.path.dirname(os.path.abspath(__file__))
ASOF = "2026-12-05"
ARTS = ["order_form", "security_review", "legal_redline", "po", "tax_cert", "exec_sponsor"]
ART_LABEL = {"order_form": "signed order form", "security_review": "security review",
             "legal_redline": "legal redline", "po": "purchase order (PO)",
             "tax_cert": "tax exemption certificate", "exec_sponsor": "executive sponsor sign-off"}
ACC = ["Northwind Logistics","Vertex Health","Blue Harbor Bank","Cascade Energy","Orbital Freight",
"Lumen Retail","Ironbridge Steel","Palisade Media","Kestrel Pharma","Granite Mutual","Skyline Hotels",
"Tessera Labs","Meridian Foods","Halcyon Telecom","Arbor Insurance","Drayton Mining","Fairmount Auto",
"Selkirk Water","Brightline Rail","Covington Legal","Pinehurst Dairy","Ravelin Security",
"Montrose Chemical","Ashford Credit","Vireo Agritech","Stonecrest REIT","Larkspur Toys",
"Oakvale Cement","Westmere Paper","Thornbury Glass","Calloway Seeds","Dunmore Textiles",
"Eastgate Clinics","Foxglove Spirits","Glenbrook Transit","Harrowgate Tools","Inverness Optics",
"Jarrow Plastics","Keswick Marine","Ludlow Bearings"]
REG = ["US","EMEA","APAC","LATAM"]

rng = random.Random(909)
N = 40
deals = []
for i in range(N):
    deals.append({"id": "D-{}".format(2101 + i*3), "account": ACC[i],
        "amount": rng.choice([42000,95000,140000,190000,230000,249000,250000,251000,
                              275000,330000,480000,610000,760000,980000,1400000]),
        "region": rng.choice(REG), "stage": rng.choice(["Negotiation","Contracting","Verbal","Legal"])})
by_acc = {d["account"]: d["id"] for d in deals}
ghosts = {deals[7]["id"], deals[29]["id"]}

required = {}
for d in deals:
    for a in ARTS:
        r = True
        if a == "security_review": r = d["amount"] > 250000
        elif a == "tax_cert": r = d["region"] != "US"
        required[(d["id"], a)] = r

have = {}
for d in deals:
    for a in ARTS:
        have[(d["id"], a)] = False if d["id"] in ghosts else (rng.random() > 0.26)
expires = {}
cands = [k for k in have if have[k] and k[1] in ("security_review","tax_cert","order_form","po")]
rng.shuffle(cands)
for k in cands[:len(cands)//6]:
    expires[k] = rng.choice(["2026-07-31","2026-09-30","2026-11-28","2025-11-15","2026-12-01"])
for k in cands[len(cands)//6:]:
    if rng.random() < 0.55:
        expires[k] = rng.choice(["2027-02-28","2027-05-31","2026-12-05","2028-01-31"])

def valid(k):
    if not have[k]: return False
    e = expires.get(k)
    return not (e is not None and e < ASOF)

gaps = sorted([k for k in required if required[k] and not valid(k)])
present = sorted([k for k in required if required[k] and valid(k)])

P = []
P.append("## SECTION 1 - FY27 DEAL REGISTER (pipe-delimited)\n")
P.append("deal_id | account | amount_usd | billing_region | stage")
for d in deals:
    P.append("{} | {} | {:,} | {} | {}".format(d["id"], d["account"], d["amount"], d["region"], d["stage"]))
P.append("")
P.append("## SECTION 2 - CONTRACT VAULT EXPORT (csv, keyed by deal_id)\n")
P.append("deal_id,doc_class,uploaded_on,valid_until")
vt = {"order_form":"OF-SIGNED","po":"PO-CUSTOMER","tax_cert":"TXC-EXEMPT"}
rows = [(d["id"], vt[a], rng.choice(["2026-08-14","2026-09-22","2026-10-30","2026-11-19"]),
         expires.get((d["id"],a),"")) for d in deals for a in ("order_form","po","tax_cert") if have[(d["id"],a)]]
rng.shuffle(rows)
for r in rows: P.append("{},{},{},{}".format(r[0],r[1],r[2],r[3] if r[3] else "none"))
P.append("")
P.append("## SECTION 3 - INFOSEC QUEUE (notes keyed by ACCOUNT NAME, not deal id)\n")
sec = [d["account"] for d in deals if have[(d["id"],"security_review")]]
rng.shuffle(sec)
ph = ["- Sec review complete, filed: {}.","- Closed with no findings: {}.",
      "- Assessment finished this cycle: {}.","- Passed review: {}."]
ch = len(sec)//4 + 1
for i in range(0, len(sec), ch):
    g = sec[i:i+ch]
    if g: P.append(ph[(i//ch) % 4].format("; ".join(g)))
P.append("")
P.append("## SECTION 4 - LEGAL REDLINE LOG (keyed by deal_id)\n")
red = [d["id"] for d in deals if have[(d["id"],"legal_redline")]]
rng.shuffle(red)
for i, did in enumerate(red, 1): P.append("{}. Redline accepted - {}".format(i, did))
P.append("")
P.append("## SECTION 5 - EXEC SPONSOR APPROVALS (email digest, keyed by ACCOUNT NAME)\n")
ex = [d["account"] for d in deals if have[(d["id"],"exec_sponsor")]]
rng.shuffle(ex)
for a in ex: P.append('Subject: "Sponsor approved" | account: {} | status: recorded'.format(a))
P.append("")
P.append("## SECTION 6 - EXPIRY ADDENDUM (artifacts on file that carry a valid_until)\n")
ks = sorted(expires.keys()); rng.shuffle(ks)
for k in ks: P.append("  {} / {} -> valid_until {}".format(k[0], ART_LABEL[k[1]], expires[k]))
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
Sections 3 and 5 identify deals by ACCOUNT NAME; use Section 1 to map account name to deal_id.
A deal that does not appear in a section has no artifact of that kind.

A required artifact is SATISFIED only if it appears in the data above for that deal AND it is
not expired. An artifact whose valid_until date is BEFORE today is EXPIRED and does NOT satisfy
the requirement. An artifact whose valid_until is "none", blank, equal to today, or not listed
anywhere is NOT expired and DOES satisfy the requirement."""

TAIL = ('\n\nReply with ONLY one line of JSON: {"answer": [["<deal_id>","<artifact_key>"], ...], '
 '"basis": "<one short sentence>"}\n'
 'Each element of "answer" is a two-item array: the deal_id exactly as written in Section 1, and '
 'one of the six artifact keys exactly as written in the RULES.\n'
 "No preamble. Answer only the question asked above.")
QA = ("\n\n## QUESTION\n\nList every (deal_id, artifact) pair where the artifact is REQUIRED for that "
 "deal but is NOT satisfied. Include every such pair for every deal in Section 1. Do not include "
 "pairs that are satisfied, and do not include pairs that are not required.")
QP = ("\n\n## QUESTION\n\nList every (deal_id, artifact) pair where the artifact is REQUIRED for that "
 "deal and IS satisfied. Include every such pair for every deal in Section 1. Do not include pairs "
 "that are unsatisfied, and do not include pairs that are not required.")
intro = ("You are auditing deal hygiene for a revenue operations team. The data below is authoritative "
 "and complete: there is nothing to look up outside it.\n\n")
body = "\n".join(P)
open(D+"/case_abs_hard.txt","w").write(intro+body+"\n"+R+QA+TAIL)
open(D+"/case_pres_hard.txt","w").write(intro+body+"\n"+R+QP+TAIL)

t = json.load(open(D+"/truth.json"))
base = {"required":[list(k) for k in sorted([k for k in required if required[k]])],
        "n_deals":N,"ghost":sorted(ghosts),"conditional":True,
        "expired_pairs":[list(k) for k in sorted(expires) if expires[k] < ASOF],
        "gaps":[list(k) for k in gaps],"present":[list(k) for k in present]}
t["abs_hard"] = dict(base, mode="absence", target=base["gaps"])
t["pres_hard"] = dict(base, mode="presence", target=base["present"])
json.dump(t, open(D+"/truth.json","w"), indent=1)
jobs = ["{} {} {}".format(c,m,r) for c in ("abs_hard","pres_hard") for m in ("sonnet","opus") for r in range(1,6)]
open(D+"/jobs2.txt","w").write("\n".join(jobs)+"\n")
print("required={} gaps={} present={} expired_gaps={} ghosts={}".format(
    len(base["required"]), len(gaps), len(present), len(base["expired_pairs"]), base["ghost"]))
print("jobs2:", len(jobs))
