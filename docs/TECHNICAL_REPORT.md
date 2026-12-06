# Qwen4 on M5 Max · Technical report

Experimental v0.1.0-alpha · December 2026 · Evaluation PARTIAL

## 1. System and scope

The reference machine is a Mac with an Apple M5 Max, 40 GPU cores and 64 GB of unified memory. The stack uses oMLX 0.8.5, Qwen Code 0.29.4 and the pinned Qwen4-35B-A3B-oQ8e-mtp checkpoint. The 13 model shards matched public LFS SHA-256 values in the original experiment. The loaded vision tower contained 333 BF16 tensors. Quantization and model implementation come from upstream. The release publishes local deployment and reliability work.

Public evidence includes numerical aggregates and synthetic reproduction scripts. Session transcripts, operational logs, complete benchmark bundles, user files and model shards stay outside this release.

## 2. Throughput and comparison boundaries

The archived API baseline recorded 121.6 tok/s mean generation and 2,780.7 tok/s mean prefill before the local changes. An earlier operator record reported 103.5 tok/s generation at 128K and 2,991 tok/s prefill at 256K. They are retained as historical figures because the input recipe is not fully reproduced by the public fixture. The 256K run was a separate benchmark. The production API retains its 189,440 input limit. The cited 4,659.6 tok/s peak has insufficient traceable evidence for a measured result.

A prior same-machine engine comparison reused weight files and compared oMLX 0.8.5 and upstream 8b153658 with the same video patch. At 32K sample throughput was 3979.9/117.7 against 4118.3/128.5 tok/s prefill/decode. At 128K it was 4035.8/75.8 against 4194.3/79.6. Results were mixed at shorter lengths. The release uses 0.8.5. The 27B profile has different context, output budget, reasoning mode and weights, so earlier work does not constitute a controlled speed or accuracy ranking.

## 3. Native media

Stock oMLX rejected two historical original MP4 requests with HTTP 400. The released integration registers Qwen4 for its native video processor and preserves reference frame indices and positions. It charges decoded and processed frames to the memory estimate. Normal visual computation and BF16 weights use the upstream implementation.

On the V4 deployment, one single-image query, one multi-image comparison and three native video queries passed independent semantic checks. The clips tested temporal order and transition timing. Mixed image and video in one API request returned HTTP 400. Mixed inputs remain unsupported by this Alpha.

## 4. Context and cache

The isolated profile sends xhigh and preserve_thinking. The declared input limit is 189440 and the output configuration is 16384 per request. The original live test found all three embedded markers in a 185000-token input. The client may compact before the server limit. In earlier checks an actual 189440-token request produced 106 tokens and one extra input token was rejected.

The strict cache denominator is the longest common prefix of actual serialized token IDs, accounting for media identity. Immediate 170K replay reached 170359/170363 (99.9977%). The first unseen branch reached 163840/170338 (96.1852%), a safe boundary on the hybrid architecture. A prefabricated near-tail checkpoint did not ship after a next-branch regression.

## 5. Mixed-workload stability

The release baseline delivered 60.12 minutes of real Agent CLI work during 73.61 minutes elapsed, with 158 registered tasks and probes. The workload included image and video reading, long-prefix tests, paired Agent cases and 126 file work orders. Business results were correct on all 126. Strict file contracts passed on 119. Seven correctly selected and sorted results omitted an outer dispatch field. Files were independently reread and graded.

The same long request had two zero hits after intervening work. The combined result over eight reusable observations was 1,022,154/1,362,904 tokens (74.9982%). The cache approached its quota. Eviction is consistent with the evidence, but the exact missing index or state was not identified. Peak process footprint was 49.89 GiB, with no critical-pressure samples and a 1.18 GiB increase in system Swap during the run.

## 6. Agent recovery

The provider reported finish_reason=length after consuming 16384 tokens. Some capped responses used almost all generation for thought. The upstream client couples escalation and continuation, so declaring a fixed budget skipped its automatic recovery. The patch reuses continuation without changing the fixed budget. It derives the budget flag in its owning scope and passes it to stream processing after an earlier scope error was isolated and corrected.

V4 also compares recognized action fingerprints during the same recovery interaction. A new tool ID with matching arguments produced two actual writes on the earlier build and one on the candidate. The client issues an explicit state-verification response. Legitimate repeated requests outside that recovery path worked in the targeted comparison. A public loopback fixture repeats the failure with one authorized append and no model inference. Changed arguments and cross-process new IDs can still have repeated effects.

## 7. Native deployment and rollback

The reference deployment launched one privately configured server under the official oMLX Mac app. Qwen Code used that same loopback backend. The native monitor showed loaded and generating states, prefill and decode counters, tokens, cache efficiency, RAM and GPU memory. The verified device retained Lightning MTP and automatic PLE SSD mmap under its memory ceiling.

The public package stages two patched upstream components and isolated settings from independently installed official software. It ships an explicit native entry point and an interactive client connector. Operators control when the native app switches profiles. The release does not automate stopping other processes or taking over existing server state. The public profile uses loopback, normal approvals, a private generated key and explicit opt-in for pinned checkpoint Python.

## 8. Release gate

The V4 production gate is PARTIAL. The Alpha scope covers verified patch application, local configuration, the reproduced failure path and sanitized evidence. Long-term cache reuse, mixed media, changed-action semantics and cross-process exactly-once execution are unresolved. Workloads can exceed bounded continuation attempts or need an independent check of state. There is no community rank claim.

See the [installation guide](INSTALL.md), [security policy](../SECURITY.md), [aggregate evidence](../benchmarks/summary.json) and [third-party notices](../THIRD_PARTY_NOTICES).
