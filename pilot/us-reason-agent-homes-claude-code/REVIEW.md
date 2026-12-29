# Reason: setup folders

- Verdict: right, with one addition by hand. The tool said "verified".
- Added before the PR: four of the repo's end-to-end scripts would have written to the real OpenCode settings of whoever runs them once setup follows `XDG_CONFIG_HOME`. With decoy folders, three of them left 12 files before the addition and none after.
- The new end-to-end test fails on the old code. 1 other test fails, on the original code too.
- Not checked: a real Copilot CLI or OpenCode, Linux and Windows.
- PR: https://github.com/reason-machines/reason-network/pull/359
