# Qwen4 M5 Max Local Agent

## Splash R3 · OpenCode Desktop

[简体中文](README.zh-CN.md) · [R3 source and setup](splash-r3/) · [Release downloads](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/tag/splash-r3) · [Technical whitepaper](splash-r3/reports/Whitepaper.zh-CN.pdf) · [Excel](splash-r3/reports/Performance.xlsx)

The R3 release adds the Splash 1.9.1 integration, Chinese dashboard, macOS launcher sources, compaction profiles, migration and rollback logic, benchmark drivers and anonymized measurements. The tested M5 Max has 64 GB unified memory. The 47-request production window had a median decode rate of **97.32 tok/s**. The eight-stream **838.61 tok/s** figure is aggregate throughput for a shared 32K prefix.

The public installer stages an isolated project. Supply the upstream model, tokenizer, draft, Splash archive and OpenCode separately. See [verification and limitations](splash-r3/REPRODUCE.md). The earlier oMLX setup below is retained for historical use.

## Earlier oMLX release

**Experimental · v0.1.0-alpha · production evaluation PARTIAL**

A version-pinned Apple Silicon deployment preview for the full Qwen4-35B-A3B-oQ8e-mtp checkpoint. It uses the official oMLX 0.8.5 and Qwen Code 0.29.4 stack, with two narrow integrations for native MP4 handling and fixed-budget Agent recovery.

[简体中文](README.zh-CN.md) · [Installation and rollback](docs/INSTALL.md) · [Public technical report](docs/TECHNICAL_REPORT.md) · [Measurements](benchmarks/summary.json)

## What the preview covers

- Native text, image and video requests with the original oQ8e checkpoint and BF16 vision tower. oMLX performs native video sampling with source timing. The release includes a patch for its two affected Python files.
- A Qwen Code profile with 189,440 input tokens, a 16,384-token per-request output budget, `xhigh` and `preserve_thinking`. Qwen Code may compact earlier.
- Bounded continuation on `finish_reason=length`, including after tools or context compaction. The client can pause a matching action with a new tool ID during the same recovery interaction and return an explicit instruction to verify state.
- A private staging script, a loopback launcher and an opt-in native oMLX entry point. Native monitoring and cleanup of a production session are documented separately from the portable alpha launch sequence.

The only designated test machine is an Apple M5 Max with a 40-core GPU and 64 GB of unified memory. The older 27B setup was a fallback, with a different context and reasoning profile. There is no controlled Qwen3.8 versus Qwen4 throughput or quality claim.

## Quick start

Install the official versions and fetch the [pinned checkpoint](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ8e-mtp/tree/29cb24835d3c523ee1a1ebc70e29a33d450f61c0) separately. Run `python3 tests/test_profile.py` to check the public configuration. Follow the [setup guide](docs/INSTALL.md) to stage private copies, inspect the checkpoint code opt-in, start the official Mac application with the private profile, and open the client. The GitHub package contains no weights, official binaries or credentials.

## What the measurements establish

The archived production baseline averaged **121.6 tok/s generation** before the local changes. Historical 128K generation (**103.5 tok/s**) and a separate 256K prefill run (**2,991 tok/s**) are archival measurements, with different workloads. The production endpoint uses a 189,440-token input limit. The patch contribution is functional. Native MP4 requests that received HTTP 400 on stock oMLX worked after the video patch. Fixed-budget continuation and tool replay protection passed targeted V4 regression. One real mixed Agent run accumulated **60.12 minutes** of CLI work, with **119/126** strictly valid file deliverables and **126/126** correct business results.

## Known limits

- Identical 170K immediate replay reached **99.9977%**. A cross-workload sample of eight reusable-prefix observations was **74.9982%**. Long-term reuse remains below the 99% goal.
- A single request that combines images and video is rejected. The tested paths use each modality on its own.
- New tool IDs are screened against recognizable receipts during the same continuation interaction. Different commands with the same effect, missing receipts, and cross-process replay with new IDs have no exactly-once guarantee. The launcher uses normal interactive approvals. Verify actual state before authorizing repeated effects.
- The client has bounded recovery attempts. Arbitrarily complex Agent tasks can fail or require human intervention. The preview has no community rank claim.

[License](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)
