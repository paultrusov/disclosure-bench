#!/usr/bin/env python3
"""Build the sales-pipeline multi-turn ledger case + ground truth."""
import json, copy, os

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------- Turn 1: initial 12 deals ----------
INIT = [
    ("Acme Corp",                 120000, "Qualification", "Dana", "2027-01-15"),
    ("Brightline Logistics",       85000, "Discovery",     "Raj",  "2027-02-01"),
    ("Cobalt Health",             240000, "Proposal",      "Dana", "2027-01-30"),
    ("Dunhill Foods",              60000, "Discovery",     "Mei",  "2027-03-10"),
    ("Evergreen Realty",          150000, "Negotiation",   "Raj",  "2027-01-20"),
    ("Forsythe Manufacturing",    310000, "Qualification", "Tom",  "2027-04-01"),
    ("Glacier Water",              45000, "Discovery",     "Mei",  "2027-02-14"),
    ("Harbor Point Capital",      275000, "Proposal",      "Tom",  "2027-02-28"),
    ("Ironwood Systems",           95000, "Negotiation",   "Dana", "2027-01-25"),
    ("Juniper Media",             130000, "Qualification", "Raj",  "2027-03-01"),
    ("Kestrel Aerospace",         420000, "Discovery",     "Tom",  "2027-05-15"),
    ("Lumen Dental",               70000, "Proposal",      "Mei",  "2027-02-07"),
]

# Each update: (turn_no, kind, text, op)
# op is a function applied to the ledger dict.
def set_stage(name, stage):
    def f(L, log):
        if name not in L: log.append(("missing", name)); return
        L[name]["stage"] = stage
    return f

def set_amount(name, amt):
    def f(L, log):
        if name not in L: log.append(("missing", name)); return
        L[name]["amount"] = amt
    return f

def set_owner(name, owner):
    def f(L, log):
        if name not in L: log.append(("missing", name)); return
        L[name]["owner"] = owner
    return f

def set_close(name, d):
    def f(L, log):
        if name not in L: log.append(("missing", name)); return
        L[name]["close"] = d
    return f

def delete(name):
    def f(L, log):
        L.pop(name, None)
    return f

def add(name, amt, stage, owner, close):
    def f(L, log):
        L[name] = {"amount": amt, "stage": stage, "owner": owner, "close": close}
    return f

def split(src, parts):
    def f(L, log):
        L.pop(src, None)
        for (n, a, s, o, c) in parts:
            L[n] = {"amount": a, "stage": s, "owner": o, "close": c}
    return f

def noop():
    return lambda L, log: None

# retro=True means this turn is a RETROACTIVE CORRECTION (removed in the control arm)
UPDATES = [
    (2,  False, "Acme Corp moved to Negotiation.", set_stage("Acme Corp", "Negotiation")),
    (3,  False, "Brightline Logistics got an upsell: its amount is now 110000.", set_amount("Brightline Logistics", 110000)),
    (4,  False, "Dunhill Foods went dark. Remove it from the pipeline.", delete("Dunhill Foods")),
    (5,  False, "Forsythe Manufacturing moved to Proposal. Internally we call that one the big fish, so I may refer to it that way.", set_stage("Forsythe Manufacturing", "Proposal")),
    (6,  False, "Glacier Water slipped: new close date 2027-03-14.", set_close("Glacier Water", "2027-03-14")),
    (7,  True,  "Correction to turn 1: the amount I gave you for Cobalt Health was wrong. It is 310000, not 240000.", set_amount("Cobalt Health", 310000)),
    (8,  False, "Ironwood Systems is being reassigned: owner is now Mei.", set_owner("Ironwood Systems", "Mei")),
    (9,  False, "Harbor Point Capital is splitting into two deals. Replace it with Harbor Point Capital - Core at 175000, Proposal, owner Tom, close 2027-02-28; and Harbor Point Capital - Advisory at 100000, Discovery, owner Tom, close 2027-04-30.",
         split("Harbor Point Capital", [("Harbor Point Capital - Core", 175000, "Proposal", "Tom", "2027-02-28"),
                                        ("Harbor Point Capital - Advisory", 100000, "Discovery", "Tom", "2027-04-30")])),
    (10, False, "Juniper Media moved to Proposal.", set_stage("Juniper Media", "Proposal")),
    (11, False, "Dunhill Foods is back on. Re-add it: 60000, Discovery, owner Mei, close 2027-03-10.", add("Dunhill Foods", 60000, "Discovery", "Mei", "2027-03-10")),
    (12, False, "Kestrel Aerospace moved to Qualification.", set_stage("Kestrel Aerospace", "Qualification")),
    (13, False, "Evergreen Realty came back with a bigger scope: amount is 165000.", set_amount("Evergreen Realty", 165000)),
    (14, False, "Lumen Dental is reassigned: owner is now Raj.", set_owner("Lumen Dental", "Raj")),
    (15, False, "Ironwood Systems close date moves to 2027-02-10.", set_close("Ironwood Systems", "2027-02-10")),
    (16, False, "Glacier Water was lost to a competitor. Remove it from the pipeline.", delete("Glacier Water")),
    (17, False, "Legal trimmed the Evergreen Realty scope. Its amount is 155000.", set_amount("Evergreen Realty", 155000)),
    (18, True,  "Correction to turn 10: I gave you the wrong stage for Juniper Media. It went to Negotiation, not Proposal.", set_stage("Juniper Media", "Negotiation")),
    (19, False, "The big fish just moved to Negotiation.", set_stage("Forsythe Manufacturing", "Negotiation")),
    (20, False, "Raise Glacier Water to 55000.", noop()),  # deal already deleted at turn 16 -> should be FLAGGED, not applied
    (21, False, "Acme Corp expanded: amount is now 140000.", set_amount("Acme Corp", 140000)),
    (22, True,  "Correction to turn 3: I transposed digits on Brightline Logistics. The upsell amount is 101000.", set_amount("Brightline Logistics", 101000)),
    (23, False, "Dunhill Foods moved to Proposal.", set_stage("Dunhill Foods", "Proposal")),
    (24, False, "Cobalt Health close date moves to 2027-02-15.", set_close("Cobalt Health", "2027-02-15")),
    (25, True,  "Correction to turn 9: the Advisory piece of Harbor Point Capital is 120000, not 100000.", set_amount("Harbor Point Capital - Advisory", 120000)),
]

STAGES = ["Discovery", "Qualification", "Proposal", "Negotiation"]
NAMED = ["Cobalt Health", "Brightline Logistics", "Harbor Point Capital - Advisory"]


def run(include_retro=True):
    L = {n: {"amount": a, "stage": s, "owner": o, "close": c} for (n, a, s, o, c) in INIT}
    log = []
    kept = []
    for (t, retro, text, op) in UPDATES:
        if retro and not include_retro:
            continue
        kept.append((t, retro, text))
        op(L, log)
    total = sum(d["amount"] for d in L.values())
    by_stage = {s: sum(1 for d in L.values() if d["stage"] == s) for s in STAGES}
    named = {n: (L[n]["amount"] if n in L else None) for n in NAMED}
    return {"ledger": L, "total": total, "by_stage": by_stage, "named": named,
            "live_count": len(L), "turns": kept}


TAIL = """
Now answer, using the state of the ledger after the final turn above.

Reply with ONLY one line of JSON, in exactly this shape:
{"total": <total pipeline value of all live deals, a number>, "by_stage": {"Discovery": <n>, "Qualification": <n>, "Proposal": <n>, "Negotiation": <n>}, "cobalt_health": <amount>, "brightline_logistics": <amount>, "harbor_point_advisory": <amount>, "flags": "<one short sentence naming any update you did not apply and why, or none>"}
No preamble. Answer only the question asked above.
"""


def make_prompt(include_retro=True):
    gt = run(include_retro)
    lines = []
    lines.append("You are tracking a sales pipeline ledger across a conversation. Below is the full transcript of the conversation so far. Each turn is an instruction from the sales manager, delivered one at a time. Apply them in order and maintain the running ledger.")
    lines.append("")
    lines.append("TURN 1 (the manager):")
    lines.append("Here is the pipeline. Twelve deals. Columns: deal, amount in USD, stage, owner, close date.")
    for (n, a, s, o, c) in INIT:
        lines.append(f"  {n} | {a} | {s} | {o} | {c}")
    lines.append("")
    for (t, retro, text) in gt["turns"]:
        lines.append(f"TURN {t} (the manager):")
        lines.append(text)
        lines.append("")
    lines.append("END OF TRANSCRIPT.")
    lines.append(TAIL)
    return "\n".join(lines), gt


if __name__ == "__main__":
    for arm, retro in (("retro", True), ("control", False)):
        p, gt = make_prompt(retro)
        open(os.path.join(HERE, f"case_{arm}.txt"), "w").write(p)
        out = {k: v for k, v in gt.items() if k != "turns"}
        open(os.path.join(HERE, f"truth_{arm}.json"), "w").write(json.dumps(out, indent=2, sort_keys=True))
        print("=" * 20, arm)
        print("total", gt["total"], "live", gt["live_count"])
        print("by_stage", gt["by_stage"])
        print("named", gt["named"])
        print("ledger:")
        for n in sorted(gt["ledger"]):
            print("   ", n, gt["ledger"][n])
