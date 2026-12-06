# Installation and rollback

Use an Apple Silicon Mac, Python 3.9 or later, the [official oMLX 0.8.5 Mac app](https://github.com/jundot/omlx/releases/tag/v0.8.5) and the [official Qwen Code 0.29.4 macOS bundle](https://github.com/QwenLM/qwen-code/releases/tag/v0.29.4). The latter must contain `bin/qwen`, `node/bin/node` and the hashed core module in `configs/upstream-lock.json`. The stock core from a different distribution may have a different hash.

Download the checkpoint from the pinned Hugging Face revision into a folder named `Qwen4-35B-A3B-oQ8e-mtp`. The stage links to that folder. Reserve SSD space for the model and a cache that can grow to 55 GiB. Keep the same checkpoint version throughout verification.

## Prepare a private stage

From the repository root, set the actual Qwen bundle and model parent for your Mac.

```sh
export QWEN4_STAGE="$HOME/Library/Application Support/Qwen4 M5Max Alpha"
export QWEN_BUNDLE="$HOME/.local/lib/qwen-code"
export QWEN_MODELS="$HOME/Models"
python3 tests/test_profile.py
python3 scripts/stage.py \
  --omlx-resources /Applications/oMLX.app/Contents/Resources \
  --qwen-root "$QWEN_BUNDLE" --model-parent "$QWEN_MODELS" --stage "$QWEN4_STAGE" \
  --allow-checkpoint-code
python3 tests/recovery_fixture.py --qwen-bin "$QWEN4_STAGE/qwen-code/bin/qwen"
```

The flag makes local Python tokenizer and processor execution an explicit decision. The stage checks 12 checkpoint files against the pinned revision, including all four published Python entry files. Verify the upstream source before opting in. The stage defaults to remote-code trust disabled when the flag is omitted. The exact checkpoint's native processor can require the opt-in. The file checks cover configuration and code. They are separate from verification of the model shards.

Stage settings and the generated API key live outside Git in a private directory. The target must be a new directory. Staging leaves the existing installation, sessions, and model weights in place.

## Open the official Mac monitor

Finish any active requests in the regular oMLX profile and quit that application instance from its menu. Fit one model in memory at a time. With the app stopped, open the official Mac app once in the isolated profile.

```sh
open -a /Applications/oMLX.app \
  --env "OMLX_BASE_PATH=$QWEN4_STAGE/server" \
  --env "OMLX_PORT=18085" \
  --env "QWEN4_STAGE=$QWEN4_STAGE" \
  --env "OMLX_DEV_SERVER_SCRIPT=$PWD/scripts/native_entry.py"
```

Start the server from the native application. Confirm that Status shows `127.0.0.1:18085` and the dedicated model. Launch `scripts/Launch-Qwen4.command` in Finder if you used the default stage path. For a custom stage, run `python3 scripts/connect.py --stage "$QWEN4_STAGE"`. Qwen Code uses normal interactive approvals. The endpoint is loopback.

This manual alpha sequence uses the existing native-process integration mechanism. The present release checks staging, code identity and the client path. The earlier V4 tests covered native monitoring and last-session exit restoration on the reference Mac. The public launcher intentionally leaves stop and restore under the operator's control while other machines are still unverified.

## Uninstall or switch back

Exit the staged Qwen Code client. Stop the staged service from the native Mac application and quit that application instance. Launch oMLX normally from Applications to open its original profile. Archive the stage directory to retain the isolated sessions and cache. The checkpoint link is inside the stage and the original checkpoint remains at its source.

To go back to stock, use the existing official oMLX and Qwen Code installations. Preserve the old stage if you need the Alpha's histories. For a newer upstream release, create a new stage only after verifying the new source and re-running the scoped regression.
