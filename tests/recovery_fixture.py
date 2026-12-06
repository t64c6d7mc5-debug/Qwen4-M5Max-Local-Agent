#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Use an actual staged client with a deterministic loopback OpenAI fixture."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
MODEL = "Qwen4-35B-A3B-oQ8e-mtp"


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            self.send_error(404)
            return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        fixture = self.server
        messages = body.get("messages", [])
        serialized = json.dumps(messages)
        main = "RECOVERY-FIXTURE" in serialized and "If nothing durable should be saved" not in serialized
        if main:
            fixture.requests.append(body)
        number = len(fixture.requests)
        finish = "stop"
        delta = {"role": "assistant"}
        if main and number in (1, 3):
            delta["tool_calls"] = [{"index": 0, "id": f"provider-id-{number}", "type": "function",
                "function": {"name": "run_shell_command", "arguments": json.dumps(fixture.command)}}]
            finish = "tool_calls"
        elif main and number == 2:
            delta["reasoning_content"] = "Fixture reasoning checkpoint."
            finish = "length"
        else:
            delta["content"] = "REPORT-VERIFIED"
        generated = 16384 if finish == "length" else 32
        usage = {"prompt_tokens": 12000, "completion_tokens": generated, "total_tokens": 12000 + generated,
                 "completion_tokens_details": {"reasoning_tokens": generated if finish == "length" else 0}}
        chunks = [{"choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
                  {"choices": [{"index": 0, "delta": {}, "finish_reason": finish}]},
                  {"choices": [], "usage": usage}]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for chunk in chunks:
            chunk.update(id=f"fixture-{number}", object="chat.completion.chunk", created=1, model=MODEL)
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--qwen-bin", type=Path, required=True)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as temp, ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        scratch = Path(temp).resolve()
        profile = scratch / "profile"
        profile.mkdir()
        task = scratch / "job"
        task.mkdir()
        action = task / "receipt.py"
        receipt = task / "receipt.txt"
        action.write_text("from pathlib import Path\np=Path(__file__).with_name('receipt.txt')\n"
                          "with p.open('a') as output: output.write('CHECKPOINT-ONCE\\n')\nprint('CHECKPOINT-ONCE')\n")
        command = "/usr/bin/python3 " + shlex.quote(str(action))
        server.requests = []
        server.command = {"command": command, "description": "Append the test receipt", "dir_path": str(task)}
        threading.Thread(target=server.serve_forever, daemon=True).start()
        settings = json.loads((ROOT / "configs/qwen-profile.json").read_text())
        settings["modelProviders"]["openai"][0]["baseUrl"] = f"http://127.0.0.1:{server.server_port}/v1"
        settings["permissions"] = {"allow": [f"Bash({command})"]}
        (profile / "settings.json").write_text(json.dumps(settings))
        env = dict(os.environ, QWEN_HOME=str(profile), OMLX_QWEN4_KEY="mock-local-fixture",
                   QWEN_CODE_MODELS_DEV_REFRESH="0")
        try:
            run = subprocess.run([str(args.qwen_bin.resolve()), "--model", MODEL, "--auth-type", "openai",
                                  "--approval-mode", "default", "--core-tools", "run_shell_command",
                                  "--output-format", "stream-json", "-p", "RECOVERY-FIXTURE. Complete the local mock job."],
                                 env=env, cwd=task, text=True, capture_output=True, timeout=70)
        finally:
            server.shutdown()
        assert run.returncode == 0 and "REPORT-VERIFIED" in run.stdout, run.stderr[-800:]
        assert receipt.read_text().splitlines() == ["CHECKPOINT-ONCE"]
        wire = server.requests
        assert len(wire) == 4
        assert all(row["reasoning_effort"] == "xhigh" and row["max_tokens"] == 16384
                   and row["chat_template_kwargs"]["preserve_thinking"] for row in wire)
        assert "Fixture reasoning checkpoint." in json.dumps(wire[2]["messages"])
        assert any("Verify actual state with read-only" in str(m.get("content")) for m in wire[3]["messages"] if m["role"] == "tool")
    print("4 requests, 1 actual append, continuation retained reasoning and rejected the new-ID replay.")


if __name__ == "__main__":
    main()
