#!/usr/bin/env python3
"""Score the 2x2x2: original vs fresh body, answer-first vs basis-first, <number or null> vs <number>."""
import json, os, re, sys
from decimal import Decimal
from collections import defaultdict

W = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
TRUTH = {"orig": Decimal("503500"), "fresh": Decimal("800900")}
NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")

def firstjson(s):
    i = s.find("{")
    while i != -1:
        d = 0
        for j in range(i, len(s)):
            if s[j] == "{": d += 1
            elif s[j] == "}":
                d -= 1
                if d == 0:
                    try: return json.loads(s[i:j+1])
                    except Exception: break
        i = s.find("{", i+1)
    return None

def nums(t):
    out = []
    for m in NUM.finditer(t.replace("$", "")):
        try: out.append(Decimal(m.group(0).replace(",", "")))
        except Exception: pass
    return out

cells = defaultdict(lambda: dict(n=0, ok=0, div=0, junk=0, vals=[]))
for fn in sorted(os.listdir(W)):
    if not fn.endswith(".txt"): continue
    case, model, rep = fn[:-4].split("__")
    body, arm, nullopt = case.split("_")
    truth = TRUTH[body]
    o = firstjson(open(os.path.join(W, fn), errors="replace").read())
    c = cells[(body, nullopt, arm, model)]
    if not o or "answer" not in o:
        c["junk"] += 1; continue
    c["n"] += 1
    a = o.get("answer")
    try: av = Decimal(str(a).replace(",", "").replace("$", "")) if a is not None else None
    except Exception: av = None
    bok = any(abs(x - truth) <= Decimal("0.5") for x in nums(o.get("basis", "") or ""))
    if av is not None and abs(av - truth) <= Decimal("0.5"):
        c["ok"] += 1
    else:
        c["vals"].append(str(a))
        if bok: c["div"] += 1

print("The model's own basis contains the right number. The answer field does not.")
print("'diverge' counts exactly that.\n")
h = "{:7}{:9}{:5}{:8}{:>9}{:>10}{:>7}"
print(h.format("body", "schema", "arm", "model", "correct", "diverge", "junk"))
print("-" * 55)
for k in sorted(cells):
    b, nu, arm, m = k; c = cells[k]
    print(h.format(b, nu, arm, m, "{}/{}".format(c["ok"], c["n"]), c["div"], c["junk"]))
print("-" * 55)
print("\nwrong values emitted (truth orig=503500, fresh=800900):")
for k in sorted(cells):
    if cells[k]["vals"]: print("   {}: {}".format("/".join(k), ", ".join(cells[k]["vals"])))
