#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the distributed profile and sources without starting an engine."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
cfg = json.loads((root / "configs/qwen-profile.json").read_text())
profile = cfg["modelProviders"]["openai"][0]
assert profile["baseUrl"] == "http://127.0.0.1:18085/v1"
assert profile["generationConfig"]["contextWindowSize"] == 189440
assert profile["generationConfig"]["samplingParams"]["max_tokens"] == 16384
assert profile["generationConfig"]["modalities"] == {"image": True, "video": True}
assert profile["generationConfig"]["extra_body"]["chat_template_kwargs"]["preserve_thinking"] is True
assert cfg["model"]["reasoningEffort"] == "xhigh"
assert not {"permissions", "mcpServers"} & set(cfg)
runtime = json.loads((root / "configs/omlx-runtime.json").read_text())
assert not runtime["model_settings"]["trust_remote_code"]
assert not runtime["model_settings"]["turboquant_kv_enabled"]
assert runtime["model_settings"]["mtp_enabled"]
assert runtime["memory"]["prefill_memory_guard"]
for file in (root / "scripts").glob("*.py"):
    ast.parse(file.read_text())
script = root / "scripts/Launch-Qwen4.command"
subprocess.run(["/bin/sh", "-n", str(script)], check=True)
lock = json.loads((root / "configs/upstream-lock.json").read_text())
assert hashlib.sha256((root / "patches/omlx-0.8.5-native-video.patch").read_bytes()).hexdigest() == lock["omlx"]["patch_sha256"]
print("Profile, loopback endpoint, client approval defaults and patch fingerprints verified.")
