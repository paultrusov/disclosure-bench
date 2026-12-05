#!/usr/bin/env python3
"""Real multi-turn runner: one `claude -p` call per turn, chained with --resume."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build

ARM = sys.argv[1]
MODEL = sys.argv[2]
SLOT = sys.argv[3]
OUT = os.path.join(HERE, "mt_out")
os.makedirs(OUT, exist_ok=True)

COMMON = ["--setting-sources", "project",
          "--disallowed-tools", "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite",
          "--system-prompt", "You are tracking a sales pipeline ledger for the user across this conversation. After each instruction, acknowledge in at most two short sentences. Do not restate the whole ledger unless asked."]

env = dict(os.environ)
env["PATH"] = os.path.expanduser("~/.local/bin") + ":" + env.get("PATH", "")


def call(prompt, session=None):
    cmd = ["claude", "-p", "--model", MODEL, "--output-format", "json"] + COMMON
    if session:
        cmd += ["--resume", session]
    cmd += [prompt]
    r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                       env=env, timeout=300)
    try:
        j = json.loads(r.stdout)
        return j.get("session_id"), j.get("result", ""), None
    except Exception as e:
        return None, r.stdout[-2000:] + "||STDERR||" + r.stderr[-1000:], str(e)


gt = build.run(ARM == "retro")

t1 = ["Here is my sales pipeline. Twelve deals. Columns: deal, amount in USD, stage, owner, close date.",
      "I will send you updates one at a time. Keep the ledger current."]
for (n, a, s, o, c) in build.INIT:
    t1.append(f"  {n} | {a} | {s} | {o} | {c}")
prompts = ["\n".join(t1)] + [text for (t, retro, text) in gt["turns"]]
prompts.append(build.TAIL.strip())

log = []
sess = None
for i, p in enumerate(prompts):
    sess_new, res, err = call(p, sess)
    log.append({"i": i, "prompt": p[:200], "result": res, "err": err})
    if sess_new:
        sess = sess_new
    if err:
        break

open(os.path.join(OUT, f"{ARM}_{MODEL}_{SLOT}.json"), "w").write(json.dumps(log, indent=1))
print("FINAL:", log[-1]["result"][:600])
