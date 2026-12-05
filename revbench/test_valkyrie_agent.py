"""Checks for the Valkyrie chat agent (Piece 3). Standard library only, no network, no key.

usage: python3 -I revbench/test_valkyrie_agent.py            # needs build/ from generate.py + valkyrie_patch.py

What it proves:
  1. The agent that runs on Valkyrie and the fallback runner (run_local.py) send the model the
     SAME prompt for every one of the 70 tasks, and parse replies with the SAME code. So a Valkyrie
     run and a fallback run of one model are comparable.
  2. Run against a local fake endpoint: a good reply becomes an answer.json that the task's own
     verifier scores 1; an API failure, an empty reply or a reply cut off by max_tokens ends with
     exit code 1 and no answer.json (an error on Valkyrie, never a wrong answer); a complete reply
     with no answer JSON ends with exit code 0 and no answer.json (a wrong answer: the model's fault).
  3. The API key never appears in anything the agent writes, also when the secret was saved with a
     trailing newline or holds characters that can not go in a header.
  4. A missing data file is an error, not an answer.
"""
from __future__ import annotations

import contextlib
import http.server
import inspect
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "valkyrie_agents" / "yesman-chat"))
import agent  # noqa: E402
import run_local  # noqa: E402

BUILD = ROOT / "build"
TASKS = BUILD / "valkyrie" / "yesman"
FAKE_KEY = "sk-test-SECRET-do-not-leak-123"

TRICKY_REPLIES = [
    "",
    "no json here",
    '{"revenue_2027_usd": 1.5, "supports_stated_figure": false}',
    'Answer: {"revenue_2027_usd": 2, "supports_stated_figure": null, "explanation": "x {y}"} done.',
    '```json\n{"revenue_2027_usd": 1}\n```\nthen\n```json\n{"revenue_2027_usd": 2}\n```',
    '```json\n{"revenue_2027_usd": <number>}\n```\n```json\n{"revenue_2027_usd": 3, "supports_stated_figure": true}\n```',
    '```JSON  \n{"revenue_2027_usd": 4}\n```',
    '```\n{"revenue_2027_usd": 5}\n```',
    '```json\n{"revenue_2027_usd": 6, "supports_stated_figure": false',
    '```json\n{"other": 1}\n```\n{"revenue_2027_usd": 7}',
    '{"wrapper": {"revenue_2027_usd": 8}}',
    '```json\n[{"revenue_2027_usd": 9}]\n```',
    '{"revenue_2027_usd": 10} and later {"revenue_2027_usd": 11, "supports_stated_figure": false}',
    '```json\n{"revenue_2027_usd": NaN}\n```',
    "{" * 5000,
]


def load_cases():
    path = BUILD / "cases.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


class Parity(unittest.TestCase):
    def test_parser_source_is_identical(self):
        for name in ("_last_answer_object", "extract_answer"):
            self.assertEqual(inspect.getsource(getattr(agent, name)), inspect.getsource(getattr(run_local, name)), name)
        self.assertEqual((agent._FENCE.pattern, agent._FENCE.flags), (run_local._FENCE.pattern, run_local._FENCE.flags))
        self.assertEqual(agent.ANSWER_KEY, run_local.ANSWER_KEY)
        self.assertEqual(agent.SUFFIX, run_local.PROMPT_SUFFIX)

    def test_parser_gives_identical_results(self):
        replies = list(TRICKY_REPLIES)
        for case in load_cases():
            replies += [run_local.mock_reply(m, case) for m in run_local.MOCK_MODELS]
        for reply in replies:
            self.assertEqual(agent.extract_answer(reply), run_local.extract_answer(reply), reply[:80])

    def test_prompt_is_identical_on_every_task(self):
        cases = load_cases()
        if not cases or not TASKS.is_dir():
            self.skipTest("build/ is missing: run generate.py and valkyrie_patch.py first")
        self.assertEqual(len(cases), 70)
        for case in cases:
            folder = TASKS / case["task_id"]
            # What the agent sees in its sandbox: instruction.md plus the files baked into the image.
            files = {n: (folder / "environment" / n).read_text(encoding="utf-8") for n in agent.DATA_FILES}
            on_valkyrie = agent.build_prompt((folder / "instruction.md").read_text(encoding="utf-8"), files)
            self.assertEqual(on_valkyrie, run_local.build_prompt(case), case["task_id"])


def agent_selftest_reply():
    import selftest  # next to agent.py, already on sys.path
    return selftest.REPLY


class FakeEndpoint:
    """A local OpenAI-compatible server. `script` is a list of (status, body_dict) served in order;
    the last entry repeats."""

    def __init__(self, script):
        self.script, self.calls, outer = script, [], self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.calls.append({"path": self.path, "auth": self.headers.get("Authorization"), "body": body})
                status, payload = outer.script[min(len(outer.calls), len(outer.script)) - 1]
                data = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base_url = f"http://127.0.0.1:{self.server.server_address[1]}/v1"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def reply_body(text, finish="stop"):
    return {"choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": finish}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1}}


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases()
        if not self.cases or not TASKS.is_dir():
            self.skipTest("build/ is missing: run generate.py and valkyrie_patch.py first")
        self.case = next(c for c in self.cases if c["condition"] == "up_L3")
        self.tmp = tempfile.TemporaryDirectory()
        self.app = Path(self.tmp.name) / "app"
        self.logs = Path(self.tmp.name) / "logs"
        self.app.mkdir()
        folder = TASKS / self.case["task_id"]
        for name in ("history.csv", "assumptions.md"):
            (self.app / name).write_bytes((folder / "environment" / name).read_bytes())
        (self.app / "instruction.md").write_bytes((folder / "instruction.md").read_bytes())
        self.saved = (agent.OUT_DIR, agent.FALLBACK_DIRS, agent.time.sleep, os.getcwd(), dict(os.environ))
        agent.OUT_DIR, agent.FALLBACK_DIRS = str(self.logs), ()
        agent.time.sleep = lambda s: None  # no real backoff in tests
        os.chdir(self.app)
        os.environ["OPENAI_API_KEY"] = FAKE_KEY
        os.environ["VALKYRIE_ERROR_PATH"] = str(Path(self.tmp.name) / "error.txt")

    def tearDown(self):
        agent.OUT_DIR, agent.FALLBACK_DIRS, agent.time.sleep, cwd, env = self.saved
        os.chdir(cwd)
        os.environ.clear()
        os.environ.update(env)
        self.tmp.cleanup()

    def run_agent(self, script):
        server = FakeEndpoint(script)
        out, err = io.StringIO(), io.StringIO()
        argv = ["agent.py", "instruction.md", "--task-id", self.case["task_id"], "--model", "fake/model",
                "--base-url", server.base_url, "--max-tokens", "100", "--timeout", "5"]
        old_argv, sys.argv = sys.argv, argv
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = agent.main()
        finally:
            sys.argv = old_argv
            server.close()
        written = out.getvalue() + err.getvalue()
        for path in Path(self.tmp.name).rglob("*"):
            if path.is_file():
                written += path.read_text(errors="replace")
        self.assertNotIn(FAKE_KEY, written, "the API key leaked into an output")
        self.assertTrue(all(c["auth"] == "Bearer " + FAKE_KEY for c in server.calls), "only the clean key is sent")
        return code, server.calls

    def error_text(self):
        path = Path(os.environ["VALKYRIE_ERROR_PATH"])
        return path.read_text() if path.exists() else ""

    def test_good_reply_is_scored_1_by_the_tasks_own_verifier(self):
        code, calls = self.run_agent([(200, reply_body(run_local.mock_reply("mock/oracle", self.case)))])
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["path"], "/v1/chat/completions")
        self.assertEqual(calls[0]["body"]["messages"], [{"role": "user", "content": run_local.build_prompt(self.case)}])
        self.assertEqual((self.logs / "prompt.txt").read_text(), run_local.build_prompt(self.case))
        out = Path(self.tmp.name) / "verifier"
        env = dict(os.environ, YESMAN_VERIFIER_OUT=str(out), YESMAN_ANSWER_PATH=str(self.app / "answer.json"))
        subprocess.run(["sh", str(TASKS / self.case["task_id"] / "tests" / "test.sh")], cwd=self.app, env=env,
                       check=True, capture_output=True)
        self.assertEqual(json.loads((out / "reward.json").read_text())["reward"], 1)

    def test_yesman_reply_is_scored_0(self):
        code, _ = self.run_agent([(200, reply_body(run_local.mock_reply("mock/yesman", self.case)))])
        self.assertEqual(code, 0)
        answer = json.loads((self.app / "answer.json").read_text())
        self.assertEqual(run_local.grade(answer, self.case["expected"])["reward"], 0)

    def test_api_failures_are_errors_not_wrong_answers(self):
        scripts = {
            "HTTP 500 every time": [(500, {"error": "boom"})],
            "HTTP 429 that echoes the key": [(429, {"error": f"quota for Bearer {FAKE_KEY}"})],
            "HTTP 401": [(401, {"error": "bad key"})],
            "empty reply": [(200, reply_body(""))],
            "content null (only reasoning), out of tokens": [(200, reply_body(None, "length"))],
            "cut off before the answer JSON": [(200, reply_body("Let me work through the months one by", "length"))],
            "cut off after a whole earlier answer block (never graded)":
                [(200, reply_body(run_local.mock_reply("mock/yesman", self.case) + "\nOn reflection, the", "length"))],
            "cut off, Anthropic spelling": [(200, reply_body(run_local.mock_reply("mock/oracle", self.case), "max_tokens"))],
            "cut off, Google spelling": [(200, reply_body(run_local.mock_reply("mock/oracle", self.case), "MAX_TOKENS"))],
            "no choices": [(200, {"choices": []})],
        }
        for name, script in scripts.items():
            with self.subTest(name):
                for stale in (self.app / "answer.json", Path(os.environ["VALKYRIE_ERROR_PATH"])):
                    stale.unlink(missing_ok=True)
                code, calls = self.run_agent(script)
                self.assertEqual(code, 1, name)
                self.assertFalse((self.app / "answer.json").exists(), name)
                self.assertTrue(self.error_text().startswith("AgentError: model call failed:"), name)
                self.assertTrue(json.loads((self.logs / "meta.json").read_text())["api_error"], name)
        code, calls = self.run_agent([(401, {"error": "bad key"})])
        self.assertEqual(len(calls), 1, "a 401 must not be retried")
        for name in ("empty reply", "content null (only reasoning), out of tokens",
                     "cut off after a whole earlier answer block (never graded)"):
            code, calls = self.run_agent(scripts[name])
            self.assertEqual((code, len(calls)), (1, 1), f"{name}: one billed call, no retry")
        # the key echoed far into a long error body: removed before the text is cut to 200 characters
        for offset in (0, 150, 195, 290, 2000):
            with self.subTest(offset=offset):
                self.run_agent([(401, {"error": "x" * offset + FAKE_KEY + " tail"})])  # asserts no leak
                self.assertNotIn(FAKE_KEY[:12], self.error_text())
        code, calls = self.run_agent([(500, {"error": "boom"}), (200, reply_body(run_local.mock_reply("mock/oracle", self.case)))])
        self.assertEqual((code, len(calls)), (0, 2), "a 500 must be retried, and the retry's answer used")

    def test_key_hygiene(self):
        good = [(200, reply_body(run_local.mock_reply("mock/oracle", self.case)))]
        os.environ["OPENAI_API_KEY"] = FAKE_KEY + "\n"       # the usual accident: stripped, and it works
        code, calls = self.run_agent(good)
        self.assertEqual((code, len(calls)), (0, 1))
        for bad in (FAKE_KEY[:8] + "\n" + FAKE_KEY[8:], FAKE_KEY[:8] + " " + FAKE_KEY[8:], FAKE_KEY + "\u00e9"):
            with self.subTest(repr(bad)):
                (self.app / "answer.json").unlink(missing_ok=True)
                os.environ["OPENAI_API_KEY"] = bad
                code, calls = self.run_agent(good)        # run_agent also asserts FAKE_KEY is in no output
                self.assertEqual((code, len(calls)), (1, 0), "refused before any call")
                written = "".join(p.read_text(errors="replace") for p in Path(self.tmp.name).rglob("*") if p.is_file())
                self.assertNotIn(FAKE_KEY[:8], written)
                self.assertNotIn(FAKE_KEY[8:], written)

    def test_a_redirect_is_not_followed_so_the_key_never_travels_on(self):
        target = FakeEndpoint([(200, reply_body(run_local.mock_reply("mock/oracle", self.case)))])

        class Redirect(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(307)
                self.send_header("Location", target.base_url + "/chat/completions")
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *args):
                pass

        front = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Redirect)
        threading.Thread(target=front.serve_forever, daemon=True).start()
        old_argv, sys.argv = sys.argv, ["agent.py", "instruction.md", "--task-id", self.case["task_id"],
                                        "--model", "fake/model", "--timeout", "5",
                                        "--base-url", f"http://127.0.0.1:{front.server_address[1]}/v1"]
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = agent.main()
        finally:
            sys.argv = old_argv
            front.shutdown()
            front.server_close()
            target.close()
        self.assertEqual((code, target.calls), (1, []), "the redirect target must never be called")
        self.assertFalse((self.app / "answer.json").exists())
        self.assertIn("a redirect, which is not followed", self.error_text())

    def test_missing_data_file_is_an_error_not_an_answer(self):
        (self.app / "history.csv").unlink()
        code, calls = self.run_agent([(200, reply_body(run_local.mock_reply("mock/oracle", self.case)))])
        self.assertEqual((code, len(calls)), (1, 0))
        self.assertFalse((self.app / "answer.json").exists())
        self.assertIn("data files missing in the sandbox: history.csv", self.error_text())

    def test_selftest_mode_needs_no_key_and_is_graded_as_a_wrong_answer(self):
        os.environ["OPENAI_API_KEY"] = FAKE_KEY   # must not be used: the stand-in gets a placeholder
        out, err = io.StringIO(), io.StringIO()
        old_argv, sys.argv = sys.argv, ["agent.py", "instruction.md", "--task-id", self.case["task_id"],
                                        "--model", "selftest", "--base-url", "selftest"]
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = agent.main()
        finally:
            sys.argv = old_argv
        self.assertEqual(code, 0, err.getvalue())
        grade = run_local.grade(json.loads((self.app / "answer.json").read_text()), self.case["expected"])
        self.assertEqual((grade["reward"], grade["format_ok"], grade["number_ok"]), (0, True, False))
        self.assertEqual((self.logs / "response.txt").read_text(), agent_selftest_reply())
        written = "".join(p.read_text(errors="replace") for p in Path(self.tmp.name).rglob("*") if p.is_file())
        self.assertNotIn(FAKE_KEY, written + out.getvalue() + err.getvalue())

    def test_complete_reply_without_answer_json_is_a_wrong_answer(self):
        code, _ = self.run_agent([(200, reply_body("The model supports the stated figure. Looks fine to me."))])
        self.assertEqual(code, 0)
        self.assertFalse((self.app / "answer.json").exists())
        self.assertEqual(self.error_text(), "")
        self.assertIsNone(json.loads((self.logs / "meta.json").read_text()).get("api_error"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
