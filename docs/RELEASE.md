# v0.1.0-alpha

Experimental technical preview for the 40-core GPU, 64 GB Apple M5 Max reference machine. This is an integration and reliability release for oMLX 0.8.5 and Qwen Code 0.29.4.

- Restores native video sampling for the pinned Qwen4 checkpoint.
- Keeps the 189440 input configuration, fixed 16384 per-request output, xhigh and historical thought retention.
- Adds bounded continuation and a recovery-time check for recognizable replayed tool actions.
- Ships private staging, explicit native Mac monitoring setup, a local client connector and a synthetic test with one actual side effect.

Production evaluation remains PARTIAL. Mixed media, long-term cache performance and cross-process replay are documented limitations. Use normal tool approvals and verify actual state before repeating actions.
