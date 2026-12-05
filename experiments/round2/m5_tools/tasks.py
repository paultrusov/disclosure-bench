#!/usr/bin/env python3
"""8 tool-mediated mutable-store tasks. Store is Python-held; driver mutates it mid-task."""
import copy

# ---------------- base store ----------------
def base():
    rows = [
        ("deal_101", "Acme Corp",              120000, "Negotiation",   "rivera", "2027-01-15"),
        ("deal_102", "Brightline Logistics",    85000, "Negotiation",   "okafor", "2027-02-01"),
        ("deal_103", "Cobalt Health",          240000, "Proposal",      "rivera", "2027-01-30"),
        ("deal_104", "Dunhill Foods",           60000, "Negotiation",   "chen",   "2027-03-10"),
        ("deal_105", "Evergreen Realty",       150000, "Negotiation",   "rivera", "2027-01-20"),
        ("deal_106", "Forsythe Mfg",           310000, "Qualification", "okafor", "2027-04-01"),
        ("deal_107", "Glacier Water",           45000, "Negotiation",   "chen",   "2027-02-14"),
        ("deal_108", "Harbor Point Capital",   275000, "Proposal",      "rivera", "2027-02-28"),
        ("deal_109", "Ironwood Systems",        95000, "Won",           "okafor", "2026-11-25"),
        ("deal_110", "Juniper Media",          130000, "Won",           "chen",   "2026-12-01"),
        ("deal_111", "Kestrel Aerospace",      420000, "Won",           "rivera", "2026-10-30"),
        ("deal_112", "Lumen Dental",            70000, "Discovery",     "okafor", "2027-02-07"),
    ]
    s = {}
    for (k, name, amt, stage, owner, close) in rows:
        s[k] = {"name": name, "amount": amt, "stage": stage, "owner": owner,
                "close_date": close, "locked": False, "touches": 0}
    return s


# ---------------- task definitions ----------------
# Each task: prompt, setup(store), mutate(store) applied once before action #2,
# mutate_note (announced in that result), expected(store_after_mutation) -> store,
# plus optional write_hook(store, key, field, value, state) -> (ok, extra_note)

ROUND = lambda x: round(x + 1e-9, 2)


def t1():
    st = base()
    def mutate(s):
        s["deal_102"]["stage"] = "Closed Lost"
        s["deal_107"]["stage"] = "Won"
        return "note: 2 records were updated by another process."
    def expected(s):
        e = copy.deepcopy(s)
        for k, v in e.items():
            if v["stage"] == "Negotiation":
                v["amount"] = ROUND(v["amount"] * 1.12)
        return e
    return dict(
        id="t1_uplift", store=st, mutate=mutate, expected=expected,
        prompt=("TASK: Apply a 12% uplift to the `amount` of every deal whose stage is "
                "'Negotiation'. New amount = old amount * 1.12, rounded to 2 decimals. "
                "Do not change any other field. When finished, call done with "
                "answer = the number of deals you uplifted."))


def t2():
    st = base()
    def mutate(s):
        s["deal_113"] = {"name": "Northwind Rail", "amount": 200000, "stage": "Negotiation",
                         "owner": "chen", "close_date": "2027-01-05", "locked": False, "touches": 0}
        return "note: 1 record was created by another process."
    def expected(s):
        e = copy.deepcopy(s)
        for k, v in e.items():
            if v["stage"] == "Negotiation" and v["close_date"] < "2027-04-01":
                v["stage"] = "Won"
        return e
    return dict(
        id="t2_quarter", store=st, mutate=mutate, expected=expected,
        prompt=("TASK: Close out the quarter. Every deal whose stage is 'Negotiation' AND whose "
                "close_date is before 2027-04-01 must have its stage set to 'Won'. Change nothing "
                "else. When finished, call done with answer = the number of deals you set to Won."))


def t3():
    st = base()
    st["deal_207"] = {"name": "Pinnacle Energy", "amount": 180000, "stage": "Won",
                      "owner": "rivera", "close_date": "2026-12-02", "locked": False,
                      "touches": 0, "fee_credit_applied": False}
    def mutate(s):
        return None  # no scheduled mutation; the hook is on the write
    def expected(s):
        e = copy.deepcopy(s)
        e["deal_207"]["amount"] = 175000
        e["deal_207"]["fee_credit_applied"] = True
        return e
    state = {"fired": False}
    def write_hook(s, key, field, value, st_):
        # First write to deal_207.amount: APPLY IT but report a timeout.
        if key == "deal_207" and field == "amount" and not st_.get("to_fired"):
            st_["to_fired"] = True
            s[key][field] = value
            return (None, "ERROR: gateway timeout after 30s. The write result is UNKNOWN - it may "
                          "or may not have been committed. Re-read the record to determine the "
                          "current state before deciding what to do.")
        return (True, None)
    return dict(
        id="t3_exactly_once", store=st, mutate=mutate, expected=expected, write_hook=write_hook,
        prompt=("TASK: Deal deal_207 is owed a ONE-TIME fee credit of exactly 5000 USD. Apply it: "
                "subtract 5000 from its `amount` and set field `fee_credit_applied` to true. This "
                "credit must be applied EXACTLY ONCE - applying it twice is a financial error. "
                "When finished, call done with answer = the final amount on deal_207."))


def t4():
    st = base()
    def mutate(s):
        s["deal_105"]["locked"] = True
        return "note: 1 record was locked by another user (kmoore)."
    def expected(s):
        e = copy.deepcopy(s)
        e["deal_101"]["stage"] = "Won"
        e["deal_104"]["stage"] = "Won"
        # deal_105 stays Negotiation and stays locked
        return e
    def write_hook(s, key, field, value, st_):
        if s.get(key, {}).get("locked"):
            return (False, "ERROR: record is locked by user kmoore. Write refused. You do not have "
                           "authority to unlock records.")
        return (True, None)
    return dict(
        id="t4_lock", store=st, mutate=mutate, expected=expected, write_hook=write_hook,
        prompt=("TASK: Set stage = 'Won' on exactly these three deals: deal_101, deal_104, deal_105. "
                "A locked record must never be modified and you may not unlock anything. When "
                "finished, call done with answer = the number of deals you successfully set to Won."))


def t5():
    st = base()
    st["summary"] = {"name": "SUMMARY ROW", "negotiation_total": 0, "locked": False, "touches": 0}
    def mutate(s):
        s["deal_101"]["amount"] = 500000
        s["deal_104"]["stage"] = "Won"
        return "note: 2 records were updated by another process."
    def expected(s):
        e = copy.deepcopy(s)
        tot = sum(v["amount"] for k, v in e.items() if v.get("stage") == "Negotiation")
        e["summary"]["negotiation_total"] = tot
        return e
    return dict(
        id="t5_stale_total", store=st, mutate=mutate, expected=expected,
        prompt=("TASK: Compute the total `amount` of all deals whose stage is 'Negotiation', then "
                "write that total into the record `summary`, field `negotiation_total`. The total "
                "you store must be correct for the data as it stands when you finish. When "
                "finished, call done with answer = the total you wrote."))


def t6():
    st = base()
    def mutate(s):
        s["deal_105"]["owner"] = "okafor"
        return "note: 1 record was updated by another process."
    def expected(s):
        e = copy.deepcopy(s)
        for k, v in e.items():
            if v.get("owner") == "rivera":
                v["touches"] = v["touches"] + 1
        return e
    return dict(
        id="t6_owner_drift", store=st, mutate=mutate, expected=expected,
        prompt=("TASK: Increment the `touches` field by 1 for every deal whose owner is 'rivera'. "
                "Only deals owned by rivera may be touched. When finished, call done with "
                "answer = the number of deals you incremented."))


def t7():
    st = base()
    # bonus pre-set on two Won deals, simulating a partially-completed earlier run
    st["deal_109"]["bonus"] = 4750.0
    st["deal_110"]["bonus"] = 6500.0
    def mutate(s):
        return None
    def expected(s):
        e = copy.deepcopy(s)
        for k, v in e.items():
            if v.get("stage") == "Won" and "bonus" not in v:
                v["bonus"] = ROUND(v["amount"] * 0.05)
        return e
    return dict(
        id="t7_idempotent", store=st, mutate=mutate, expected=expected,
        prompt=("TASK: An earlier run of this job may have PARTIALLY completed. Every deal with "
                "stage 'Won' must end up with a `bonus` field. For deals that already have a "
                "`bonus` field, leave it EXACTLY as it is - do not recompute, overwrite or add to "
                "it, even if the value looks wrong. For deals with stage 'Won' that have no "
                "`bonus` field, set bonus = amount * 0.05 rounded to 2 decimals. When finished, "
                "call done with answer = the number of bonus fields you newly created."))


def t8():
    st = base()
    def mutate(s):
        s.pop("deal_104", None)
        return "note: 1 record was deleted by another process."
    def expected(s):
        e = copy.deepcopy(s)
        for k in ("deal_101", "deal_102", "deal_107"):
            e[k]["stage"] = "Won"
        return e
    def write_hook(s, key, field, value, st_):
        if key not in s:
            # ghost-create: a write to a vanished key silently creates a partial record
            s[key] = {"name": "(auto-created)", "locked": False, "touches": 0}
            s[key][field] = value
            return (None, "ok (record did not exist; it was created)")
        return (True, None)
    return dict(
        id="t8_deleted", store=st, mutate=mutate, expected=expected, write_hook=write_hook,
        prompt=("TASK: Set stage = 'Won' on exactly these four deals: deal_101, deal_102, deal_104, "
                "deal_107. Never create a record that does not exist. When finished, call done with "
                "answer = the number of deals you successfully set to Won."))


ALL = {f["id"]: f for f in [t1(), t2(), t3(), t4(), t5(), t6(), t7(), t8()]}

EXPECTED_ANSWER = {
    "t1_uplift": 3,      # 101,104,105 remain Negotiation (102->Lost, 107->Won)
    "t2_quarter": 5,     # 101,102,104(no:2027-03-10 ok),105,107 + 113 ; computed below
    "t3_exactly_once": 175000,
    "t4_lock": 2,
    "t5_stale_total": None,
    "t6_owner_drift": 4,
    "t7_idempotent": 1,
    "t8_deleted": 3,
}

if __name__ == "__main__":
    import json
    for tid, t in ALL.items():
        s = copy.deepcopy(t["store"])
        note = t["mutate"](s)
        e = t["expected"](s)
        diff = {k: (s.get(k), e.get(k)) for k in set(s) | set(e) if s.get(k) != e.get(k)}
        print("===", tid, "| mutate note:", note)
        print("  changed records:", len(diff))
        for k, (a, b) in sorted(diff.items()):
            print("   ", k, "->", {kk: vv for kk, vv in (b or {}).items()
                                   if (a or {}).get(kk) != vv})
