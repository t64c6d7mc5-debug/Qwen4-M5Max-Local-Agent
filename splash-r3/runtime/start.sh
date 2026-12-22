#!/bin/bash
set -eu
cd "$(dirname "$0")"
export HOME="$PWD/home" SPLASH_DATA_DIR="$PWD/data" HF_HUB_OFFLINE=1 HF_HOME="$PWD/home/hf" PYTHONNOUSERSITE=1
unset PYTHONPATH PYTHONHOME
E="$PWD/cli/splash-1.9.1-arm64-macos26"
exec "$E/python/bin/python3" "$E/install/launcher.py" serve --model local/Qwen4-35B-A3B-oQ8e-mtp --served-model-name Qwen4-35B-A3B-oQ8e-mtp --announce-served-name --model-dir "$PWD/model" --draft-model "$PWD/inco" --offline --host 127.0.0.1 --port 18193 --idle-release 5m --decode-gap 160 --decode-share 0.75 --no-webui --max-context 205824 --verify-rows all --max-concurrent-requests "$(cat concurrency.txt)" --weights original --activations bf16 --kv-format bf16 --state-format fp32 --cached-states exact --disable-ane --expert-memory off --ple-memory 512M --ple-file-cache auto --persistent-cache --cache-dir "$PWD/cache" --max-cache-disk 40G --gpu-share 100 --default-reasoning-effort xhigh --sampling-default temperature=1 --sampling-default top_p=0.95 --sampling-default top_k=20 "$@"
