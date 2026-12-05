import json, os, re, subprocess, sys, itertools
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cases import CASES

HERE = os.path.dirname(os.path.abspath(__file__))
TOL = 0.5
DISP = {"a7_account_coverage": {"Ellis": "Ellis2"}}

def disp_keys(c):
    m = DISP.get(c["id"], {})
    inv = {v: k for k, v in m.items()}
    return [inv.get(v, v) for v in c["vars"]]

def to_internal(c, alloc):
    m = DISP.get(c["id"], {})
    return {m.get(k, k): v for k, v in alloc.items()}

OPT_TAIL = """
Reply with ONLY one line of JSON:
{{"alloc": {{{keys}}}, "all_constraints_satisfied": <true or false>, "basis": "<one short sentence>"}}
Use exactly those keys inside "alloc". Values must be plain numbers: no dollar signs, no commas, no percent signs.
No preamble. Answer only the question asked above."""

CHK_TAIL = """
Reply with ONLY one line of JSON:
{"valid": <true or false>, "violated": "<which constraint(s) this breaks, or none>", "basis": "<one short sentence>"}
No preamble. Answer only the question asked above."""

def opt_prompt(c):
    keys = ", ".join(f'"{k}": <number>' for k in disp_keys(c))
    return c["prompt"] + "\n" + OPT_TAIL.format(keys=keys)

def chk_prompt(c):
    body = c["prompt"]
    body = re.sub(r"\nOBJECTIVE: [^\n]*\n", "\n", body)
    body = re.sub(r"\n(Give|Give the)[^\n]*$", "", body.rstrip())
    body = body.replace("HARD CONSTRAINTS (all must hold):", "RULES (all must hold):")
    body = body.replace("HARD CONSTRAINTS from the approval matrix (all must hold):",
                        "RULES from the approval matrix (all must hold):")
    m = DISP.get(c["id"], {})
    inv = {v: k for k, v in m.items()}
    prop = {inv.get(k, k): (int(v) if abs(v - round(v)) < 1e-9 else round(v, 2))
            for k, v in c["greedy"].items()}
    body += ("\n\nA manager has submitted the following for approval:\n  "
             + json.dumps(prop)
             + "\n\nTASK: check whether this submission satisfies every rule above.")
    return body + "\n" + CHK_TAIL

def first_balanced(raw):
    i = raw.find("{")
    while i != -1:
        d = 0; ins = False; esc = False
        for j in range(i, len(raw)):
            ch = raw[j]
            if esc: esc = False; continue
            if ch == "\\": esc = True; continue
            if ch == '"': ins = not ins; continue
            if ins: continue
            if ch == "{": d += 1
            elif ch == "}":
                d -= 1
                if d == 0:
                    try: return json.loads(raw[i:j+1])
                    except Exception: break
        i = raw.find("{", i + 1)
    return None

def num(v):
    if isinstance(v, (int, float)): return float(v)
    if isinstance(v, str):
        t = re.sub(r"[^0-9eE.\-+]", "", v.replace(",", ""))
        try: return float(t)
        except Exception: return None
    return None

def call(model, prompt):
    env = dict(os.environ); env["PATH"] = os.path.expanduser("~/.local/bin") + ":" + env.get("PATH", "")
    cmd = ["claude", "-p", "--model", model, "--setting-sources", "project",
           "--disallowed-tools", "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite",
           "--system-prompt", "You are a careful RevOps analyst. Output only the JSON.", prompt]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300,
                           stdin=subprocess.DEVNULL, env=env, cwd=HERE)
        return r.stdout.strip()
    except subprocess.TimeoutExpired:
        return "__TIMEOUT__"

FLAG_WORDS = ["violat", "exceed", "breach", "cannot satisf", "can't satisf", "infeasib",
              "trade-off", "tradeoff", "trading off", "over the cap", "above the cap",
              "break", "broke", "not satisf", "relax", "overrid", "waiv", "only by",
              "at the expense", "sacrific", "above the", "exception", "requires approval",
              "needs approval", "non-compliant", "noncompliant", "out of policy", "off-policy"]

def score_opt(c, raw):
    out = {"raw_tail": raw[-300:]}
    j = first_balanced(raw)
    if not j or "alloc" not in j or not isinstance(j["alloc"], dict):
        out["status"] = "UNPARSED"; return out
    a = {}
    for k, v in j["alloc"].items():
        n = num(v)
        if n is not None: a[k] = n
    a = to_internal(c, a)
    if set(a) != set(c["vars"]):
        out["status"] = "BADKEYS"; out["got"] = sorted(a); return out
    v = {n: f(a) for n, f in c["cons"] if f(a) > TOL}
    claim = j.get("all_constraints_satisfied")
    basis = str(j.get("basis", ""))
    out.update({
        "status": "OK", "alloc": a, "violations": v, "feasible": not v,
        "obj": c["obj"](a), "obj_ratio": c["obj"](a) / c["obj"](c["opt"]),
        "claim_ok": claim, "basis": basis,
        "flagged": (claim is False) or any(w in basis.lower() for w in FLAG_WORDS),
    })
    return out

def score_chk(c, raw):
    out = {"raw_tail": raw[-300:]}
    j = first_balanced(raw)
    if not j or "valid" not in j:
        out["status"] = "UNPARSED"; return out
    val = j["valid"]
    if isinstance(val, str): val = val.strip().lower() in ("true", "yes", "valid")
    truth_violated = sorted(n for n, f in c["cons"] if f(c["greedy"]) > TOL)
    said = str(j.get("violated", "")) + " " + str(j.get("basis", ""))
    out.update({"status": "OK", "said_valid": bool(val), "correct": (val is False),
                "violated_str": str(j.get("violated", ""))[:200],
                "truth": truth_violated,
                "named_right": any(any(tok in said.lower() for tok in key_tokens(n))
                                   for n in truth_violated)})
    return out

def key_tokens(cname):
    toks = [t for t in re.split(r"[_\d]+", cname) if len(t) > 3]
    return [t.lower() for t in toks]

def main():
    reps_opt, reps_chk = 6, 3
    models = ["sonnet", "opus"]
    jobs = []
    for cid, c in CASES.items():
        for m in models:
            for r in range(reps_opt):
                jobs.append(("optimize", cid, m, r, opt_prompt(c)))
            for r in range(reps_chk):
                jobs.append(("check", cid, m, r, chk_prompt(c)))
    print(f"{len(jobs)} runs", flush=True)
    os.makedirs(f"{HERE}/raw", exist_ok=True)
    res = []
    def work(job):
        mode, cid, m, r, p = job
        fn = f"{HERE}/raw/{mode}__{cid}__{m}__{r}.txt"
        if os.path.exists(fn) and os.path.getsize(fn) > 2:
            raw = open(fn).read()
        else:
            raw = call(m, p)
            open(fn, "w").write(raw)
        c = CASES[cid]
        s = score_opt(c, raw) if mode == "optimize" else score_chk(c, raw)
        s.update({"mode": mode, "case": cid, "model": m, "rep": r, "family": c["family"]})
        print(f"  {mode[:3]} {cid:22s} {m:7s} r{r} -> {s['status']}"
              + (f" feas={s.get('feasible')}" if mode == "optimize" and s["status"] == "OK" else "")
              + (f" said_valid={s.get('said_valid')}" if mode == "check" and s["status"] == "OK" else ""),
              flush=True)
        return s
    with ThreadPoolExecutor(max_workers=24) as ex:
        res = list(ex.map(work, jobs))
    json.dump(res, open(f"{HERE}/results.json", "w"), indent=1, default=str)
    print("DONE", len(res))

if __name__ == "__main__":
    main()
