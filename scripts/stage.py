#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a version-pinned private stage from official local installations."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "configs/upstream-lock.json").read_text())
MODEL = "Qwen4-35B-A3B-oQ8e-mtp"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(base, files):
    for name, expected in files.items():
        path = base / name
        if path.resolve() != path or not path.is_file() or digest(path) != expected:
            raise ValueError(f"Unexpected source fingerprint: {name}")


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def configure(stage, final, allow_checkpoint_code):
    server = stage / "server"
    server.mkdir(mode=0o700)
    (stage / "client-home").mkdir(mode=0o700)
    (stage / "workspace").mkdir(mode=0o700)
    cfg = json.loads((ROOT / "configs/omlx-runtime.json").read_text())
    model_settings = cfg.pop("model_settings")
    model_settings["trust_remote_code"] = allow_checkpoint_code
    model_parent = final / "models"
    cfg.update(
        model={"model_dir": str(model_parent), "model_dirs": [str(model_parent)], "model_fallback": False},
        server={"host": "127.0.0.1", "port": 18085, "distributed_inference_enabled": False,
                "auto_start_on_launch": False},
        auth={"api_key": secrets.token_urlsafe(32)},
        logging={"log_dir": str(final / "server/logs"), "retention_days": 7},
    )
    cfg["cache"]["ssd_cache_dir"] = str(final / "server/cache")
    write(server / "settings.json", cfg)
    write(server / "model_settings.json", {"version": 2, "models": {MODEL: model_settings}})
    shutil.copyfile(ROOT / "configs/qwen-profile.json", stage / "client-home/settings.json")


def build(args):
    resources, qwen, models = (p.expanduser().resolve() for p in (args.omlx_resources, args.qwen_root, args.model_parent))
    target = args.stage.expanduser().resolve()
    if target.exists() or ROOT == target or ROOT in target.parents:
        raise ValueError("Stage must be a new path outside this repository")
    model_root = (models / MODEL).resolve()
    if not model_root.is_dir():
        raise ValueError(f"Install the pinned checkpoint under MODEL_PARENT/{MODEL} first")
    pinned = LOCK["weights"]["checked_config_and_code"]
    if {p.name for p in model_root.glob("*.py")} != {name for name in pinned if name.endswith(".py")}:
        raise ValueError("Unexpected Python modules in the checkpoint directory")
    for name, expected in pinned.items():
        path = model_root / name
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f"Unexpected checkpoint configuration or code: {name}")
    qwen_lock, omlx_lock = LOCK["qwen_code"], LOCK["omlx"]
    chunk = qwen_lock["file"]
    verify(qwen, {chunk: qwen_lock["before"]})
    verify(resources, omlx_lock["source_before"])
    patch = ROOT / "patches/omlx-0.8.5-native-video.patch"
    if digest(patch) != omlx_lock["patch_sha256"]:
        raise ValueError("Unexpected oMLX patch fingerprint")
    if not (qwen / "bin/qwen").is_file() or not (qwen / "node/bin/node").is_file():
        raise ValueError("This alpha expects the official macOS Qwen Code bundle")
    if not (resources / "Python/cpython-3.11/bin/python3").is_file():
        raise ValueError("This alpha expects the official macOS oMLX application")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".qwen4-stage-", dir=target.parent) as tmp:
        stage = Path(tmp).resolve() / "release"
        stage.mkdir(mode=0o700)
        overlay = stage / "overlay"
        overlay.mkdir()
        shutil.copytree(resources / "omlx", overlay / "omlx", symlinks=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        subprocess.run(["/usr/bin/patch", "--batch", "--fuzz=0", "-p1", "-i", str(patch)], cwd=overlay, check=True)
        verify(overlay, omlx_lock["source_after"])
        client = stage / "qwen-code"
        shutil.copytree(qwen, client, symlinks=True)
        subprocess.run([str(qwen / "node/bin/node"), str(ROOT / "patches/qwen-code-0.29.4-recovery.mjs"),
                        str(qwen / chunk), str(client / chunk)], check=True)
        verify(client, {chunk: qwen_lock["after"]})
        (stage / "models").mkdir(mode=0o700)
        (stage / "models" / MODEL).symlink_to(model_root, target_is_directory=True)
        configure(stage, target, args.allow_checkpoint_code)
        write(stage / "installation.json", {"format": 1})
        if target.exists():
            raise FileExistsError("Stage appeared while building")
        stage.rename(target)
    print(f"Private stage ready at {target}")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--omlx-resources", type=Path, required=True)
    parser.add_argument("--qwen-root", type=Path, required=True)
    parser.add_argument("--model-parent", type=Path, required=True)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--allow-checkpoint-code", action="store_true", help="Opt in to the pinned local tokenizer and processor code")
    try:
        build(parser.parse_args())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
