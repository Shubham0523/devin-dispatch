# UXDuck (YC), Claude Code

The agent's fix was kept: flight logs from ArduPilot 4.7 now show the vehicle's own id instead of 1.

- Checked again outside the tool: 705 tests in the `uxduck-mavlink` crate pass (2 ignored), and format and lint checks are clean.
- Without the fix, the new test gives 1 instead of 7.
- Not checked: a real 4.7 flight log, and the rest of the workspace, where only a comment changed.

PR opened: https://github.com/uxduckhq/uxduck-core/pull/9

Harness: **verified**. Cost $0.91.
