# Qwen4 Ultimate · Splash R3

**English** · [简体中文](README.zh-CN.md)　|　[Download R3](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/tag/splash-r3) · [Install](#installation) · [Dashboard](#dashboard) · [Legacy oMLX](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/tag/v0.1.0-alpha)

Run **Qwen4-35B-A3B-oQ8e-MTP** locally in OpenCode Desktop on Apple Silicon. The R3 production release pairs Splash 1.9.1 with Inco DFlash2 for image input, tool calls and long conversations. It keeps BF16 activations and KV, FP32 recurrent state and native XHigh reasoning.

![R3 production sample of 47 requests. Median decode 97.32 tok/s, median time to first token 142 ms, input reuse 82.12%.](splash-r3/screens/r3-en.svg)

## oMLX vs Splash

Measured on the same **M5 Max · 40-core GPU · 64 GB**. Decode speed is in tok/s. The arrows show oMLX → Splash in seconds. Each row is one paired observation.

| Workload | oMLX | Splash | Decode gain | First token (s) | End to end (s) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Short math | 156.97 | **285.00** | **+81.56%** | 4.085 → 0.080 | 16.877 → 9.244 |
| 32K cold | 139.25 | **184.50** | **+32.50%** | 7.529 → 6.277 | 8.800 → 6.972 |
| 32K warm | 151.93 | **195.90** | **+28.94%** | 0.310 → 0.040 | 1.475 → 0.720 |
| 128K cold | 111.72 | **209.63** | **+87.64%** | 29.212 → 27.110 | 30.716 → 27.788 |
| 128K warm | 122.42 | **227.83** | **+86.11%** | 1.820 → 0.043 | 3.187 → 0.785 |
| 189,433 cold | 100.34 | **191.64** | **+90.99%** | 47.670 → 41.652 | 50.165 → 42.905 |

**Cache reuse changes the wait.** On a cold 128K request, decoding improved 87.64% while total time fell 9.53%. On a warm 128K request, Splash reused 127,968 of 127,993 input tokens and finished in 0.785 s.

The table uses R1–R2 measurements. oMLX 0.8.6rc1 used RadixArk, Splash used Inco. The short oMLX sample includes startup overhead. The banner shows a separate R3 production window with 45 normal completions and two output-limit stops.

[**Scorecard ↗**](splash-r3/reports/Scorecard.zh-CN.pdf) · [Excel](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Performance.xlsx) · [28-page whitepaper (Chinese)](splash-r3/reports/Whitepaper.zh-CN.pdf)

### Concurrent throughput

| Streams · tok/s | 1 | 2 | 4 | 6 | 8 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Short checks | 291.75 | 403.08 | 500.61 | 736.71 | 985.22 |
| Shared 32K prefix | 230.41 | 384.50 | 554.84 | 719.12 | 838.61 |
| 128K + short tasks | — | 321.89 | 594.29 | 515.00 | 825.73 |

Throughput includes the wait from first submission to last completion. With eight streams sharing a 32K prefix, total throughput reached **838.61 tok/s**, or 3.64× the single-stream result. Per-stream decode averaged 121.77 tok/s. Independent cold 128K and 32K requests decoded one at a time.

## Dashboard

The Chinese dashboard tracks active requests, queue time, generation speed, draft acceptance, Metal memory and SSD cache use. Click either R2 capture for the full-resolution image.

| Two active requests | Request history |
| :---: | :---: |
| [![Concurrent requests](splash-r3/screens/01.png)](splash-r3/screens/01.png) | [![Service controls and logs](splash-r3/screens/05.png)](splash-r3/screens/03.png) |

[Cold prefill](splash-r3/screens/02.png) · [Service controls and logs](splash-r3/screens/05.png) · [Memory and precision](splash-r3/screens/04.png) · [Narrow view](splash-r3/screens/06.png)

## Installation

### 1. Prepare the inputs

Use an Apple Silicon Mac with macOS 26 or later, Xcode Command Line Tools, Python 3.12 and OpenCode Desktop installed in Applications. The reference machine ran macOS 27.3. Keep space for the **62.05 GB** model and up to **40 GiB** of persistent cache.

Download the four inputs below or reuse matching local copies. Check [the file manifest](splash-r3/configs/inputs.json) before downloading. The setup script makes local links to the model files, so keep them in place.

| Input | Required files |
| --- | --- |
| [Splash 1.9.1](https://github.com/incoai/splash/releases/tag/1.9.1) | `splash-1.9.1-arm64-macos26.tar.gz` |
| [Qwen4 oQ8e-MTP](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ8e-mtp) | 13 weight shards, index, configuration and processors |
| [Qwen tokenizer-compat](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/c93e56b88723044caa5fb44d752795e41f7a0cc8/tokenizer-compat) | All five files in the pinned folder |
| [Inco DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe) | `config.json` + `model.safetensors` |

### 2. Build the two launchers

Use the local paths for your files. The pinned setup verifies the engine archive, tokenizer, configuration and draft hashes. For the main weight shards it checks filenames and sizes only.

```sh
git clone --branch splash-r3 --depth 1 \
  https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent.git
cd Qwen4-M5Max-Local-Agent/splash-r3
python3.12 -B tests/check_release.py
python3.12 prepare.py \
  --archive "$HOME/Downloads/splash-1.9.1-arm64-macos26.tar.gz" \
  --model "$HOME/Models/Qwen4-35B-A3B-oQ8e-mtp" \
  --compat "$HOME/Models/Qwen4-35B-A3B/tokenizer-compat" \
  --draft "$HOME/Models/Qwen4-35B-A3B-DFlash2"
```

The installer creates a separate directory and refuses to overwrite an existing public runtime. It leaves your current project and oMLX launcher in place. No service starts during setup.

### 3. Launch and verify

Quit OpenCode and stop other inference services. Ports 18193, 18194 and 8000 must be free. Start OpenCode with the first command. The second command opens the dashboard independently.

```sh
RUNTIME="$HOME/Library/Application Support/Qwen4 Splash R3 Public"
open "$RUNTIME/Qwen4 R3 OpenCode.app"
```

```sh
open "$HOME/Library/Application Support/Qwen4 Splash R3 Public/Qwen4 R3 Monitor.app"
```

1. In the **Agent-R3** project, check that XHigh is selected and review inherited tool permissions. Send a short message, then check the dashboard for a new request.
2. Keep the inference service on loopback port `18193` and the dashboard on `18194`. The inference endpoint has no separate API key. Do not forward either port.
3. Wait for tasks to finish and press **Command + Q**. If you started the engine from the dashboard, stop it there. To return to oMLX, wait until the Splash service has released its port, then open your original launcher.

## Known limits

- **Context** — 205,824 total tokens, with 189,440 for input and 16,384 shared between reasoning and output. Only automatic compaction turns off thinking. For long documents, use `/longform` in batches and `/proofread` to check the result.
- **Reliability** — The R2 one-hour run produced 721 samples. Peak Metal use was 48.81 GiB. Swap never rose above its initial reading. Splash reported 18 memory warnings.
- **Scope** — The original machine passed desktop switch and rollback checks. The public installer was built in isolation and passed offline checks. A second machine has not been tested. R3 supports images. Native video is outside its scope.

## Source and evidence

[Runtime](splash-r3/runtime/) · [Configuration](splash-r3/configs/) · [Benchmarks](splash-r3/bench/) · [Verification guide](splash-r3/REPRODUCE.md) · [Report source](splash-r3/report/)

[PDF](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Whitepaper.zh-CN.pdf) · [Word](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Report.zh-CN.docx) · [Scorecard](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Scorecard.zh-CN.pdf) · [Excel](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Performance.xlsx) · [Redacted evidence](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Evidence.zip) · [SHA-256](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/SHA256SUMS.txt)

## Legacy oMLX release

The original **oMLX 0.8.5 + Qwen Code 0.29.4** preview and its installation instructions remain available. The performance table above used the later oMLX 0.8.6rc1 baseline.

[v0.1.0-alpha](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/tag/v0.1.0-alpha) · [Original README](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/blob/v0.1.0-alpha/README.md) · [Install and roll back](docs/INSTALL.md) · [Original report](docs/TECHNICAL_REPORT.md)

---

[Apache-2.0](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)
