import json, os, re, subprocess, sys
from decimal import Decimal as D, ROUND_HALF_UP
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import steps as S

BASE="/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan"
SET=BASE+"/nohooks.json"
DIS="Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite"
env=dict(os.environ); env["PATH"]=os.path.expanduser("~/.local/bin")+":"+env.get("PATH","")

def call(model, prompt):
    p=subprocess.run(["claude","-p","--model",model,"--settings",SET,
        "--disallowed-tools",DIS,"--system-prompt","You are a careful analyst. Output only the JSON.",
        prompt], capture_output=True, text=True, stdin=subprocess.DEVNULL, env=env, timeout=300)
    return p.stdout.strip()

def parse(out):
    m=re.search(r'\{.*\}', out, re.S)
    if not m: return None, out
    try: j=json.loads(m.group(0))
    except Exception: return None, out
    return j, out

def num(x):
    if x is None: return None
    if isinstance(x,(int,float)): return D(str(x))
    s=str(x).replace("$","").replace(",","").strip()
    try: return D(s)
    except Exception: return None

mode, model, rep = sys.argv[1], sys.argv[2], sys.argv[3]
res={"mode":mode,"model":model,"rep":rep}

if mode=="single":
    j,raw=parse(call(model, S.single_prompt()))
    res["raw"]=raw
    res["steps"]=[str(num(v)) if num(v) is not None else None for v in (j.get("steps") or [])] if j else []
    res["answer"]=str(num(j.get("answer"))) if j and num(j.get("answer")) is not None else None
    res["basis"]=j.get("basis") if j else None
else:
    cur=None; seq=[]
    for n in range(1,9):
        inp = cur
        j,raw=parse(call(model, S.chained_prompt(n, inp)))
        v=num(j.get("answer")) if j else None
        seq.append({"step":n,"input":str(inp) if inp is not None else None,
                    "answer":str(v) if v is not None else None,
                    "basis":(j.get("basis") if j else None),"raw":raw if v is None else None})
        if v is None: break
        cur=v
    res["seq"]=seq
    res["answer"]=seq[-1]["answer"] if seq else None

print(json.dumps(res))
