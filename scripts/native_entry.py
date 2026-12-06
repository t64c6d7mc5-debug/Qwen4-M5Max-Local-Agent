# SPDX-License-Identifier: Apache-2.0
"""Start the staged server as the child of the official oMLX Mac app."""
import argparse
from functools import partial
import json
import os
from pathlib import Path
import runpy
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--host", required=True)
parser.add_argument("--port", type=int, required=True)
args = parser.parse_args()
if not os.environ.get("QWEN4_STAGE") or not os.environ.get("OMLX_BASE_PATH"):
    parser.error("Set QWEN4_STAGE and OMLX_BASE_PATH to the private stage")
stage = Path(os.environ["QWEN4_STAGE"]).expanduser().resolve()
base = stage / "server"
if args.host != "127.0.0.1" or args.port != 18085 or Path(os.environ["OMLX_BASE_PATH"]).resolve() != base:
    raise SystemExit("Refusing to start outside the staged loopback profile")
from hashlib import sha256
root = Path(__file__).resolve().parents[1]
lock = json.loads((root / "configs/upstream-lock.json").read_text())
for name, digest in lock["omlx"]["source_after"].items():
    if sha256((stage / "overlay" / name).read_bytes()).hexdigest() != digest:
        raise SystemExit("Staged oMLX source fingerprint mismatch")
model = stage / "models" / lock["weights"]["repository"].split("/")[-1]
pinned = lock["weights"]["checked_config_and_code"]
if {p.name for p in model.glob("*.py")} != {name for name in pinned if name.endswith(".py")}:
    raise SystemExit("Unexpected Python modules in the checkpoint directory")
for name, digest in pinned.items():
    if sha256((model / name).read_bytes()).hexdigest() != digest:
        raise SystemExit("Checkpoint configuration or local code has changed")
overlay = stage / "overlay"
os.environ.update(OMLX_HOST="127.0.0.1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", PYTHONDONTWRITEBYTECODE="1")
sys.path.insert(0, str(overlay))
import omlx
if Path(omlx.__file__).resolve().parent != overlay / "omlx":
    raise SystemExit("Native app did not load the staged overlay")
from omlx.cluster import worker_shim
worker_shim.ensure_cluster_python_shim = partial(worker_shim.ensure_cluster_python_shim, home=base / "private-home")
sys.argv = ["omlx", "serve", "--base-path", str(base), "--model-dir", str(stage / "models"),
            "--host", args.host, "--port", str(args.port), "--headless"]
runpy.run_module("omlx.cli", run_name="__main__")
