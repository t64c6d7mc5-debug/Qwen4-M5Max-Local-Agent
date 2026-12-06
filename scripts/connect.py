#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Open the staged Qwen Code client with normal interactive approvals."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:18085"
MODEL = "Qwen4-35B-A3B-oQ8e-mtp"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    args = parser.parse_args()
    stage = args.stage.expanduser().resolve()
    lock = json.loads((ROOT / "configs/upstream-lock.json").read_text())["qwen_code"]
    client = stage / "qwen-code"
    if hashlib.sha256((client / lock["file"]).read_bytes()).hexdigest() != lock["after"]:
        parser.exit(1, "Staged client fingerprint mismatch\n")
    cfg = json.loads((stage / "client-home/settings.json").read_text())
    if cfg != json.loads((ROOT / "configs/qwen-profile.json").read_text()):
        parser.exit(1, "Staged client profile differs from the reviewed loopback profile\n")
    opener = build_opener(ProxyHandler({}))
    with opener.open(URL + "/health", timeout=4) as reply:
        health = json.load(reply)
    if health.get("default_model") != MODEL:
        parser.exit(1, "Expected the dedicated Qwen4 service on loopback\n")
    auth = json.loads((stage / "server/settings.json").read_text())["auth"]
    env = dict(os.environ, QWEN_HOME=str(stage / "client-home"), OMLX_QWEN4_KEY=auth["api_key"],
               NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost",
               QWEN_CODE_MODELS_DEV_REFRESH="0")
    launch = str(client / "bin/qwen")
    os.chdir(stage / "workspace")
    os.execve(launch, [launch, "--model", MODEL, "--auth-type", "openai", "--approval-mode", "default"], env)


if __name__ == "__main__":
    main()
