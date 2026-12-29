# Stochastic (xTuring): label mask

- Verdict: no fix from the tool. It stopped and said so: PyTorch can't load inside the agent's sandbox on this Mac, so no test could run.
- The fix in the pull request was written by Claude Code outside devin-dispatch.
- 15 of its 16 new tests fail on the old code. All 16 pass on the new code.
- Tool gap: a repo that needs PyTorch can't be tested in the macOS sandbox.
- PR: https://github.com/stochasticai/xTuring/pull/386
