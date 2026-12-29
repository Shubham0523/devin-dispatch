# Skyvern (Rustwright): HAR replay

- Verdict: right. The tool said "verified" and the fix went out as written.
- Compared with Playwright's own matching code on 6,000 generated cases: 0 differences. The old code differed on 1,337.
- 8 of the 10 new tests fail on the old code. 26 targeted tests pass, `cargo check --locked` passes.
- Not run: browser tests, which the repo's AGENTS.md keeps off developer machines.
- PR: https://github.com/Skyvern-AI/rustwright/pull/364
