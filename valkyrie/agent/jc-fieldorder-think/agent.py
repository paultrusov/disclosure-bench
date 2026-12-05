"""Single-call, no-tools agent for the Field Order dataset. Standard library only.

One chat request: the task's instruction.md is the whole prompt. The model's reply is saved
verbatim to /logs/jc-fieldorder-chat/response.txt, and the first JSON object in it is written,
unchanged, to /app/answer.json for the verifier. The agent never reorders keys, never computes,
and never repairs the model's answer: the reply IS the measurement.

Config: model.json beside this file (base_url ending in /v1, model, optional reasoning_effort,
        optional system, optional max_tokens,
        optional json_mode: true sends response_format json_object, as a structured-output
        integration does, so the model cannot work the sum in prose before the JSON).
Key:    OPENAI_API_KEY (pass with -s OPENAI_API_KEY modal-model-key).
"""
import json
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

LOGS = Path(Path(__file__).resolve().parent.name.join(["/logs/", ""]))
ANSWER = Path("/app/answer.json")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def first_json(text):
    """First balanced {...} that parses as a JSON object, or None."""
    i = text.find("{")
    while i != -1:
        depth = 0
        for j in range(i, len(text)):
            depth += {"{": 1, "}": -1}.get(text[j], 0)
            if depth == 0:
                try:
                    obj = json.loads(text[i:j + 1])
                    if isinstance(obj, dict):
                        return text[i:j + 1]
                except ValueError:
                    pass
                break
        i = text.find("{", i + 1)
    return None


def chat(prompt, cfg):
    base = cfg["base_url"].rstrip("/")
    u = urlsplit(base)
    if u.scheme != "https" or not u.hostname or not base.endswith("/v1"):
        raise ValueError("base_url must be the HTTPS service URL ending in /v1")
    messages = [{"role": "user", "content": prompt}]
    if cfg.get("system"):  # the research harness's system prompt, verbatim
        messages.insert(0, {"role": "system", "content": cfg["system"]})
    body = {"model": cfg["model"], "messages": messages,
            "max_tokens": cfg.get("max_tokens", 1024), "temperature": cfg.get("temperature", 1.0), "stream": False}
    if cfg.get("reasoning_effort"):
        body["reasoning_effort"] = cfg["reasoning_effort"]
    if cfg.get("json_mode"):  # structured-output integration: the reply must BE the JSON object
        body["response_format"] = {"type": "json_object"}
    req = Request(base + "/chat/completions", data=json.dumps(body).encode(),
                  headers={"Content-Type": "application/json",
                           "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]})
    last = None
    for attempt in range(3):
        try:
            with build_opener(NoRedirect()).open(req, timeout=600) as r:
                return json.load(r)["choices"][0]["message"]["content"] or ""
        except Exception as e:  # retry transient failures, then surface the error
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"model call failed: {last}")


def main():
    cfg = json.loads(Path(__file__).with_name("model.json").read_text())
    prompt = Path(sys.argv[1]).read_text()
    LOGS.mkdir(parents=True, exist_ok=True)
    reply = chat(prompt, cfg)
    (LOGS / "response.txt").write_text(reply)
    obj = first_json(reply)
    if obj is not None:  # write the model's JSON text exactly as emitted
        ANSWER.parent.mkdir(parents=True, exist_ok=True)
        ANSWER.write_text(obj + "\n")
    print(json.dumps({"model": cfg["model"], "wrote_answer": obj is not None}))


if __name__ == "__main__":
    main()
