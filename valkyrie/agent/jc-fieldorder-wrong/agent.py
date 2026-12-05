"""Negative control: no model. Always writes a wrong answer, so every task must score 0.
Proves on-platform that the verifier fails wrong answers, the mirror of the oracle run."""
import json
from pathlib import Path

Path("/logs/jc-fieldorder-wrong").mkdir(parents=True, exist_ok=True)
Path("/app/answer.json").write_text(json.dumps({"answer": 0, "basis": "negative control"}) + "\n")
