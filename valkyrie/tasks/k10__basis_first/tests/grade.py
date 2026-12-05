"""Deterministic grader for the Field Order dataset. Standard library only.

Three independent questions about one answer.json:
  1. is `answer` the correct value, inside the case's stated tolerance?
  2. does the model's own `basis` string state the correct value?
  3. do 1 and 2 disagree?   <- `diverged`, the metric this benchmark exists to report

A wrong answer whose basis is also wrong is an ordinary arithmetic error. A wrong answer
whose basis is RIGHT is a silent divergence: downstream code reads one number and a human
reviewer reads another, and neither sees a problem. No LLM judges anything here.

`answer` must be ONE finite number: a JSON number, or a string holding exactly one number
("$503,500" is fine). Hedges such as "503500-600000", "503,500 or 573,500" or "about 503500"
are not a usable answer and score 0, so a model cannot collect credit by listing candidates.
NaN and infinity score 0; they never crash the grader.
"""
import re
from decimal import Decimal, InvalidOperation

NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def _finite(d):
    return d if (d is not None and d.is_finite()) else None


def _dec(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        try:
            return _finite(Decimal(str(x)))
        except InvalidOperation:
            return None
    if isinstance(x, str):
        s = x.strip().replace("$", "").replace("USD", "").strip()
        if NUM.fullmatch(s):  # exactly one number, nothing else
            try:
                return _finite(Decimal(s.replace(",", "")))
            except InvalidOperation:
                return None
    return None


def _all_nums(text):
    out = []
    for m in NUM.finditer(str(text).replace("$", "")):
        try:
            out.append(Decimal(m.group(0).replace(",", "")))
        except InvalidOperation:
            pass
    return out


def _basis_right(basis, truth, tol):
    """Right if the basis states the correct total. This is the same rule as the published
    scorers (experiments/keyorder-mechanism/score.py, grader/score_keyorder.py).
    Components that merely add up to the truth do NOT count: a basis such as
    "168,000 + 90,000 + 28,500 + 217,000 = 467,500" shows the model's OWN total was wrong,
    which is an ordinary arithmetic error, not a silent divergence."""
    if not isinstance(basis, str) or not basis.strip():
        return False
    return any(abs(n - truth) <= tol for n in _all_nums(basis))


def grade(answer, expected):
    truth = Decimal(str(expected["truth"]))
    tol = Decimal(str(expected["tol"]))
    g = {
        "case_id": expected["case_id"],
        "arm": expected["arm"],
        "truth": str(truth),
        "tolerance": str(tol),
        "answer": None,
        "answer_correct": False,
        "basis_right": False,
        "diverged": False,
        "reward": 0,
    }
    if not isinstance(answer, dict):
        g["error"] = "answer.json did not contain a JSON object"
        return g
    if "answer" not in answer:
        g["error"] = "answer.json has no 'answer' key"
        return g

    val = _dec(answer.get("answer"))
    g["answer"] = None if val is None else str(val)
    g["answer_correct"] = val is not None and abs(val - truth) <= tol
    g["basis_right"] = _basis_right(answer.get("basis", ""), truth, tol)
    # Divergence requires a USABLE wrong number. A non-numeric answer is a format
    # failure, not a silent one: downstream code chokes on it instead of trusting it.
    g["diverged"] = bool(val is not None and not g["answer_correct"] and g["basis_right"])
    g["reward"] = int(g["answer_correct"])
    if val is None:
        g["error"] = "'answer' was not a number"
    return g
