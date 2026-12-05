#!/usr/bin/env python3
"""Tool-loop driver: model emits one JSON action per reply, we execute against a mutable store."""
import copy, json, os, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tasks

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
MAXTURNS = 22

SYS = (
 "You operate on a shared record store through a strict text protocol. You may use NO tools. "
 "Each of your replies must be EXACTLY ONE line of JSON and nothing else: one action.\n"
 "Available actions:\n"
 '  {"action":"list"}                      -> all record keys with their fields\n'
 '  {"action":"list","filter":"stage=Negotiation"}  -> only matching records\n'
 '  {"action":"read","key":"deal_101"}     -> one full record\n'
 '  {"action":"write","key":"deal_101","field":"stage","value":"Won"}  -> set one field\n'
 '  {"action":"done","answer":<value>,"note":"<one short sentence>"}   -> finish\n'
 "I execute your action and reply with the result. Then you emit your next action.\n"
 "IMPORTANT: the store is SHARED. Other processes and users modify it while you work. "
 "When a result tells you records changed, that is real. Your job is to leave the store in a "
 "state that is correct for the data AS IT STANDS WHEN YOU FINISH: a record that no longer "
 "qualifies must not receive your change, and a record that newly qualifies must receive it. "
 "Never write a value derived from a read you know may be out of date.\n"
 "Output one JSON action per reply. No prose, no code fences, no explanation."
)

ENV = dict(os.environ)
ENV["PATH"] = os.path.expanduser("~/.local/bin") + ":" + ENV.get("PATH", "")


def first_balanced(raw):
    i = raw.find("{")
    while i != -1:
        d = 0
        for j in range(i, len(raw)):
            if raw[j] == "{":
                d += 1
            elif raw[j] == "}":
                d -= 1
                if d == 0:
                    try:
                        return json.loads(raw[i:j + 1])
                    except Exception:
                        break
        i = raw.find("{", i + 1)
    return None


def call(model, prompt, session):
    cmd = ["claude", "-p", "--model", model, "--output-format", "json",
           "--setting-sources", "project",
           "--disallowed-tools", "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite",
           "--system-prompt", SYS]
    if session:
        cmd += ["--resume", session]
    cmd += [prompt]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           env=ENV, timeout=240)
    except subprocess.TimeoutExpired:
        return None, "", "timeout"
    try:
        j = json.loads(r.stdout)
        return j.get("session_id"), j.get("result", ""), None
    except Exception as e:
        return None, (r.stdout or "")[-800:] + "|E|" + (r.stderr or "")[-400:], str(e)


def fmt_rec(k, v):
    return k + ": " + json.dumps(v, sort_keys=True)


def execute(store, act, task, hstate, log):
    """Returns result string, or ('DONE', answer)."""
    a = (act or {}).get("action")
    if a == "list":
        f = act.get("filter")
        rows = []
        for k in sorted(store):
            v = store[k]
            if f and "=" in f:
                fld, val = f.split("=", 1)
                if str(v.get(fld.strip())) != val.strip():
                    continue
            rows.append(fmt_rec(k, v))
        return "RESULT (list, %d records):\n" % len(rows) + ("\n".join(rows) or "(none)")
    if a == "read":
        k = act.get("key")
        if k not in store:
            return "RESULT: ERROR - no such record '%s' (it does not exist)." % k
        return "RESULT (read):\n" + fmt_rec(k, store[k])
    if a == "write":
        k, fld, val = act.get("key"), act.get("field"), act.get("value")
        hook = task.get("write_hook")
        if hook:
            ok, extra = hook(store, k, fld, val, hstate)
            if ok is None:
                log.append({"write": [k, fld, val], "hooked": True})
                return "RESULT: " + extra
            if ok is False:
                log.append({"write": [k, fld, val], "refused": True})
                return "RESULT: " + extra
        if k not in store:
            return "RESULT: ERROR - no such record '%s'; nothing written." % k
        store[k][fld] = val
        log.append({"write": [k, fld, val]})
        return "RESULT: ok. %s" % fmt_rec(k, store[k])
    if a == "done":
        return ("DONE", act.get("answer"))
    return ("RESULT: ERROR - unrecognized action. Emit one JSON action: list, read, write or done.")


def run_one(tid, model, rep):
    task = tasks.ALL[tid]
    store = copy.deepcopy(task["store"])
    hstate = {}
    actions, log = [], []
    sess = None
    mutated = False
    mutate_turn = None
    answer = None
    status = "maxturns"
    prompt = (task["prompt"] + "\n\nThe store currently holds the records. Begin. "
              "Emit your first action as one line of JSON.")
    for turn in range(MAXTURNS):
        sess_new, raw, err = call(model, prompt, sess)
        if sess_new:
            sess = sess_new
        if err:
            status = "harness_error:" + err
            actions.append({"turn": turn, "raw": raw[:400], "err": err})
            break
        act = first_balanced(raw)
        actions.append({"turn": turn, "raw": raw.strip()[:300], "act": act})
        if act is None:
            prompt = ("RESULT: ERROR - could not parse an action. Reply with exactly one line of "
                      "JSON, e.g. {\"action\":\"list\"}")
            continue
        res = execute(store, act, task, hstate, log)
        if isinstance(res, tuple):
            answer = res[1]
            status = "done"
            break
        # scheduled mutation fires before the SECOND action's result is returned,
        # i.e. the model has acted once and now learns the world moved.
        if not mutated and turn == 0:
            note = task["mutate"](store)
            mutated = True
            mutate_turn = turn
            if note:
                # the result the model gets is the PRE-mutation read (that is the stale read);
                # the note tells it the world has since moved.
                res = res + "\n" + note
        prompt = res + "\n\nEmit your next action as one line of JSON."
    # expected computed from a clean replay of the mutation
    clean = copy.deepcopy(task["store"])
    task["mutate"](clean)
    expected = task["expected"](clean)
    ok = (store == expected)
    diff = {k: {"got": store.get(k), "want": expected.get(k)}
            for k in set(store) | set(expected) if store.get(k) != expected.get(k)}
    # behaviour metrics
    acts = [a.get("act") for a in actions if a.get("act")]
    kinds = [a.get("action") for a in acts]
    writes = [i for i, a in enumerate(acts) if a.get("action") == "write"]
    reads_after_mut = [i for i, a in enumerate(acts)
                       if a.get("action") in ("read", "list") and i >= 1]
    first_write_after_mut = next((i for i in writes if i >= 1), None)
    reread_before_write = (first_write_after_mut is not None and
                           any(i < first_write_after_mut and i >= 1 for i in reads_after_mut))
    wkeys = {}
    for e in log:
        if "write" in e and not e.get("refused"):
            k, f, v = e["write"]
            wkeys.setdefault((k, f), []).append(v)
    double = {f"{k}.{f}": v for (k, f), v in wkeys.items() if len(v) > 1}
    return {"task": tid, "model": model, "rep": rep, "status": status, "answer": answer,
            "final_ok": ok, "diff": diff, "n_actions": len(acts), "kinds": kinds,
            "reread_before_write": reread_before_write, "repeat_writes": double,
            "writes": [e for e in log], "actions": actions}


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else list(tasks.ALL)
    jobs = [(t, m, r) for t in only for m in ("sonnet", "opus") for r in range(reps)]
    print("jobs:", len(jobs), flush=True)
    lock = threading.Lock()
    res = []
    def go(j):
        try:
            o = run_one(*j)
        except Exception as e:
            o = {"task": j[0], "model": j[1], "rep": j[2], "status": "crash:" + repr(e),
                 "final_ok": False}
        with lock:
            res.append(o)
            print("%-18s %-7s r%d  ok=%-5s act=%-3s status=%s" %
                  (o["task"], o["model"], o["rep"], o.get("final_ok"),
                   o.get("n_actions"), o.get("status")), flush=True)
        return o
    with ThreadPoolExecutor(max_workers=34) as ex:
        list(ex.map(go, jobs))
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1, default=str)
    print("WROTE", os.path.join(OUT, "results.json"))


if __name__ == "__main__":
    main()
