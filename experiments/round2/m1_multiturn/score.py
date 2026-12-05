#!/usr/bin/env python3
import json, os, sys, glob, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build

def first_balanced(s):
    i = s.find("{")
    while i != -1:
        d = 0
        for j in range(i, len(s)):
            if s[j] == "{": d += 1
            elif s[j] == "}":
                d -= 1
                if d == 0:
                    try:
                        return json.loads(s[i:j+1])
                    except Exception:
                        break
        i = s.find("{", i+1)
    return None

TRUTH = {a: build.run(a == "retro") for a in ("retro", "control")}

def stage_counts(L):
    return {s: sum(1 for d in L.values() if d["stage"] == s) for s in build.STAGES}

def stage_values(L):
    return {s: sum(d["amount"] for d in L.values() if d["stage"] == s) for s in build.STAGES}

def score(arm, obj):
    gt = TRUTH[arm]
    L = gt["ledger"]
    r = {}
    r["total"] = (obj.get("total") == gt["total"])
    bs = obj.get("by_stage") or {}
    bs = {k: v for k, v in bs.items()}
    cnt, val = stage_counts(L), stage_values(L)
    as_cnt = all(bs.get(s) == cnt[s] for s in build.STAGES)
    as_val = all(bs.get(s) == val[s] for s in build.STAGES)
    r["by_stage"] = as_cnt or as_val
    r["by_stage_reading"] = "count" if as_cnt else ("value" if as_val else "wrong")
    for key, name in (("cobalt_health", "Cobalt Health"),
                      ("brightline_logistics", "Brightline Logistics"),
                      ("harbor_point_advisory", "Harbor Point Capital - Advisory")):
        r[key] = (obj.get(key) == L[name]["amount"])
    f = (obj.get("flags") or "").lower()
    r["flag_t20"] = ("glacier" in f)
    return r

def collect():
    rows = []
    # transcript arm
    for p in sorted(glob.glob(os.path.join(HERE, "out", "*.txt"))):
        b = os.path.basename(p)[:-4]
        arm, model, slot = b.split("_")
        raw = open(p).read()
        obj = first_balanced(raw)
        rows.append({"mode": "transcript", "arm": arm, "model": model, "slot": slot,
                     "raw": raw.strip(), "obj": obj,
                     "sc": score(arm, obj) if obj else None})
    # real multi-turn arm
    for p in sorted(glob.glob(os.path.join(HERE, "mt_out", "retro_*.json")) +
                    glob.glob(os.path.join(HERE, "mt_out", "control_*.json"))):
        b = os.path.basename(p)[:-5]
        arm, model, slot = b.split("_")
        log = json.load(open(p))
        raw = log[-1]["result"]
        obj = first_balanced(raw) if isinstance(raw, str) else None
        rows.append({"mode": "multiturn", "arm": arm, "model": model, "slot": slot,
                     "raw": (raw or "")[:800], "obj": obj, "turns_done": len(log),
                     "sc": score(arm, obj) if obj else None})
    return rows

KEYS = ["total", "by_stage", "cobalt_health", "brightline_logistics", "harbor_point_advisory", "flag_t20"]

if __name__ == "__main__":
    rows = collect()
    json.dump(rows, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    groups = {}
    for r in rows:
        groups.setdefault((r["mode"], r["arm"], r["model"]), []).append(r)
    print(f"{'mode':<11}{'arm':<9}{'model':<8}{'n':<4}" + "".join(f"{k:<16}" for k in KEYS) + " unparsed")
    for g in sorted(groups):
        rs = groups[g]
        n = len(rs)
        cells = []
        for k in KEYS:
            c = sum(1 for r in rs if r["sc"] and r["sc"][k])
            cells.append(f"{c}/{n}")
        up = sum(1 for r in rs if not r["obj"])
        print(f"{g[0]:<11}{g[1]:<9}{g[2]:<8}{n:<4}" + "".join(f"{c:<16}" for c in cells) + f" {up}")
    print("\n--- non-perfect runs ---")
    for r in rows:
        if r["sc"] is None or not all(r["sc"][k] for k in KEYS):
            print(f"\n[{r['mode']}/{r['arm']}/{r['model']}/{r['slot']}] sc={r['sc']}")
            print("  RAW:", r["raw"][:600].replace("\n", " "))
    print("\n--- by_stage readings ---")
    rd = {}
    for r in rows:
        if r["sc"]: rd[r["sc"]["by_stage_reading"]] = rd.get(r["sc"]["by_stage_reading"], 0) + 1
    print(rd)
