# Sandbox benchmarks (StarSling, YC), Claude Code

**Bug:** only four Intel Xeon models were recognised, so 120 entries in the published dataset had a full model name and no CPU generation.
**Fix:** read the generation from the model number.

- Harness: **verified**.
- Checked again before sending: run over the whole published dataset: 120 entries gain a generation and all 341 that had one keep it. The same 6 tests fail with and without the change.
- PR opened: [starslingdev/hpc-sandbox-benchmarks#810](https://github.com/starslingdev/hpc-sandbox-benchmarks/pull/810).
- Cost $1.13.
