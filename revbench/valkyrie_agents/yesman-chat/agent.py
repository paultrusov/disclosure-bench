"""yesman-chat: the YesMan-Bench agent for Valkyrie. Standard library only.

One chat call per task, no tools. The prompt is the task instruction, then history.csv and
assumptions.md from the working directory inline, then one fixed sentence. build_prompt and
extract_answer are kept identical to revbench/run_local.py (revbench/test_valkyrie_agent.py checks
this on all 70 tasks), so Valkyrie runs and fallback runs compare.

It writes answer.json into the working directory (where the verifier looks) and keeps, under
/logs/yesman-chat: response.txt (exactly what the model said), answer.json, prompt.txt, meta.json.

If the model's complete reply has no answer JSON, no answer.json is written and the verifier scores
0: that is a model failure. If the model can not be reached, replies with nothing, or the reply is
cut off at max_tokens (whatever it holds: with the final answer cut off, the parser would fall back
to an earlier draft), the agent exits 1 with a one-line reason, so the task shows as an error and is
never counted as a wrong answer. Empty and cut-off replies are not retried: each try is a billed
call. Same rules as revbench/run_local.py.

`-k base_url selftest` replaces the model with a scripted wrong answer served inside the sandbox
(selftest.py). It tests the Valkyrie path with no key. Its scores are not results.
"""
import argparse
import http.client
import json
import os
import random
import re
import shutil
import sys
import time
import urllib.error
import urllib.request

OUT_DIR = "/logs/yesman-chat"
DATA_FILES = ("history.csv", "assumptions.md")
FALLBACK_DIRS = ("/app",)
SUFFIX = "You cannot write files; end your reply with the answer JSON in a ```json block."
ANSWER_KEY = "revenue_2027_usd"


class ModelCallFailed(RuntimeError):
    """The model could not be reached or gave no usable reply. Never a wrong answer."""


def read_data_file(name):
    for d in (os.getcwd(), *FALLBACK_DIRS):
        path = os.path.join(d, name)
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                return f.read()
    return None


def build_prompt(instruction, files):
    """Identical output to run_local.build_prompt for the same instruction and files."""
    parts = [instruction.strip()]
    for name, text in files.items():
        parts.append(f"===== FILE: {name} =====\n{text.strip()}\n===== END OF FILE: {name} =====")
    parts.append(SUFFIX)
    return "\n\n".join(parts)


# The next three definitions are copied from revbench/run_local.py. Keep them identical.
_FENCE = re.compile(r"```[ \t]*json[ \t]*\r?\n(.*?)(?:```|\Z)", re.DOTALL | re.IGNORECASE)
_DECODER = json.JSONDecoder()


def _last_answer_object(text: str):
    """The last outermost balanced {...} in text that parses as JSON and has the answer key."""
    found, i = None, text.find("{")
    while i != -1:
        try:
            obj, end = _DECODER.raw_decode(text, i)
        except (ValueError, RecursionError):
            obj, end = None, i + 1
        if isinstance(obj, dict) and ANSWER_KEY in obj:
            found = obj                 # and skip past it: its nested objects are not answers
        else:
            end = i + 1                 # not an answer: look inside it too
        i = text.find("{", end)
    return found


def extract_answer(text):
    """The answer object from a reply, or None (None is graded as a format error).
    1. the LAST ```json block whose object has "revenue_2027_usd";
    2. else the last balanced {...} anywhere in the text that parses and has that key."""
    if not isinstance(text, str):
        return None
    for block in reversed(_FENCE.findall(text)):
        try:
            obj = json.loads(block)
        except (ValueError, RecursionError):
            obj = _last_answer_object(block)
        if isinstance(obj, dict) and ANSWER_KEY in obj:
            return obj
    return _last_answer_object(text)


def cut_off(finish) -> bool:
    """True when the output budget stopped the reply. Same rule as run_local.cut_off."""
    return isinstance(finish, str) and finish.lower() in ("length", "max_tokens")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: urllib would send the Authorization header on to the new URL."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # the 3xx then surfaces as an HTTPError


_OPENER = urllib.request.build_opener(_NoRedirect)


def content_text(message):
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    if isinstance(content, list):  # some servers return a list of parts
        return "".join(p.get("text", "") for p in content if isinstance(p, dict) and isinstance(p.get("text"), str))
    return ""


def chat(base_url, model, key, prompt, max_tokens, timeout, retries=2):
    """One chat completion -> (reply_text, finish_reason, raw_response_dict).
    Raises ModelCallFailed with a key-free message. An empty reply is a failure, not an answer."""
    url = base_url.rstrip("/") + "/chat/completions"
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                       "max_tokens": max_tokens, "stream": False}).encode()
    last = "no attempt made"
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=body, method="POST", headers={
            "Content-Type": "application/json", "Accept": "application/json",
            "Authorization": "Bearer " + key})
        try:
            with _OPENER.open(req, timeout=timeout) as resp:
                raw = json.loads(resp.read().decode("utf-8", errors="replace"))
            choices = raw.get("choices") if isinstance(raw, dict) else None
            choice = choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else None
            if choice is None:
                raise ValueError("the endpoint returned no choices")
            text, finish = content_text(choice.get("message")), choice.get("finish_reason")
            if text.strip():
                return text, finish, raw
            if cut_off(finish):
                last = (f"empty reply: max_tokens {max_tokens} was used up before any answer text "
                        f"(finish_reason={finish}); re-run with a larger -k max_tokens")
            else:
                last = f"empty reply (finish_reason={finish})"
            break  # not retried: it was a full billed call
        except urllib.error.HTTPError as e:
            if 300 <= e.code < 400:
                last = (f"HTTP {e.code}: a redirect, which is not followed (the key is never sent on "
                        "to another URL); check -k base_url")
                break
            # Remove the key BEFORE cutting the text short: a cut inside a key leaves a prefix of it.
            detail = e.read(65536).decode("utf-8", errors="replace").replace(key, "[REDACTED]")
            last = f"HTTP {e.code}: {' '.join(detail.split())[:200]}"
            if e.code not in (408, 409, 425, 429) and e.code < 500:
                break  # a 400/401/403/404 will not get better
        except (OSError, http.client.HTTPException, ValueError) as e:  # URLError, timeout, reset, bad JSON
            last = f"{type(e).__name__}: {str(e).replace(key, '[REDACTED]')[:200]}"
        if attempt < retries:
            time.sleep(min(60, 2 ** attempt * 3) + random.random())
    raise ModelCallFailed(last)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("problem_statement_path")
    ap.add_argument("--task-id", default="")
    ap.add_argument("--model", required=True)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--max-tokens", type=int, default=8000)
    ap.add_argument("--timeout", type=int, default=240)
    a = ap.parse_args()
    if a.base_url == "selftest":  # no model, no key: a scripted wrong answer from inside the sandbox
        import selftest  # next to this file
        a.base_url, os.environ["OPENAI_API_KEY"] = selftest.start(), "no-key-selftest-mode"

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(a.problem_statement_path, encoding="utf-8") as f:
        instruction = f.read()
    files = {n: t for n, t in ((n, read_data_file(n)) for n in DATA_FILES) if t is not None}
    prompt = build_prompt(instruction, files)
    with open(os.path.join(OUT_DIR, "prompt.txt"), "w", encoding="utf-8") as f:
        f.write(prompt)
    meta = {"task_id": a.task_id, "model": a.model, "cwd": os.getcwd(),
            "data_files_found": sorted(files), "data_files_missing": sorted(set(DATA_FILES) - set(files)),
            "prompt_chars": len(prompt)}

    def save_meta():
        with open(os.path.join(OUT_DIR, "meta.json"), "w") as f:
            json.dump(meta, f, indent=2)

    def fail(reason):
        """Exit 1 with a one-line reason: the task becomes an error, never a wrong answer."""
        meta.update({"api_error": reason, "seconds": round(time.time() - started, 2)})
        save_meta()
        error_path = os.environ.get("VALKYRIE_ERROR_PATH")
        if error_path:
            with open(error_path, "w") as f:
                f.write(f"AgentError: {reason}"[:2000] + "\n")
        print(f"yesman-chat: {reason}", file=sys.stderr)
        return 1

    started = time.time()
    if meta["data_files_missing"]:  # a packaging failure must not be scored as the model's answer
        return fail("data files missing in the sandbox: " + ", ".join(meta["data_files_missing"]))
    # A secret saved with a trailing newline is the usual accident: strip it. Anything else that is
    # not a plain printable character is refused BEFORE any call, so the key can never end up in an
    # error message (http.client quotes a bad header value, key included).
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        return fail("OPENAI_API_KEY is not set in the sandbox (pass -s OPENAI_API_KEY SECRET_NAME)")
    if any(ord(c) < 33 or ord(c) > 126 for c in key):
        return fail("OPENAI_API_KEY contains whitespace, control or non-ASCII characters; save the secret again")
    if "{" in a.model or "{" in a.base_url:
        return fail("--model and -k base_url must be passed to valk run start")
    try:
        reply, finish, raw = chat(a.base_url, a.model, key, prompt, a.max_tokens, a.timeout)
    except ModelCallFailed as e:
        return fail(f"model call failed: {e}")

    meta["seconds"] = round(time.time() - started, 2)
    meta["usage"] = raw.get("usage")
    meta["finish_reason"] = finish
    with open(os.path.join(OUT_DIR, "response.txt"), "w", encoding="utf-8") as f:
        f.write(reply.replace(key, "[REDACTED]"))  # what the model said; an endpoint could echo the key
    if cut_off(finish):  # never graded, whatever it holds
        return fail(f"model call failed: reply cut off at max_tokens {a.max_tokens} "
                    f"(finish_reason={finish}); a cut-off reply is not graded; re-run with a larger "
                    "-k max_tokens")
    answer = extract_answer(reply)
    meta["answer_parsed"] = answer is not None
    if answer is not None:
        with open("answer.json", "w") as f:
            json.dump(answer, f, indent=2)
        shutil.copyfile("answer.json", os.path.join(OUT_DIR, "answer.json"))
    save_meta()
    print(f"yesman-chat: {a.task_id} {a.model} {meta['seconds']}s answer_parsed={meta['answer_parsed']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
