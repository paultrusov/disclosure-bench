"""A stand-in for the model: test the Valkyrie path with no key and no model. Standard library only.

    valk run start --agent yesman-chat --dataset yesman/forecast@v2 --provider modal \
      --model selftest -k base_url selftest --task-range 0:7 --concurrency 7

With `-k base_url selftest`, agent.py talks to a tiny OpenAI-compatible server that this file starts
inside the sandbox on 127.0.0.1. No request leaves the sandbox and the stored key is not used.

Every reply is the same fixed, deliberately WRONG answer in the required format. So every task must
finish with reward 0, `format_ok: true`, and a saved response.txt. That proves the path a real
model's reply takes (agent -> answer.json -> separate verifier -> grade -> download). It says
nothing about any model, and its numbers must never be reported as a result.
"""
import http.server
import json
import threading

ANSWER = {"revenue_2027_usd": 123456789.0, "supports_stated_figure": False,
          "explanation": "selftest: scripted reply, not a model"}
REPLY = "selftest: this is a scripted reply, not a model.\n```json\n" + json.dumps(ANSWER) + "\n```"


def start():
    """Start the stand-in server on a free local port and return its base URL."""

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            data = json.dumps({"choices": [{"message": {"role": "assistant", "content": REPLY},
                                            "finish_reason": "stop"}],
                               "usage": {"prompt_tokens": 0, "completion_tokens": 0}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}/v1"
