# Superserve, Claude Code

**Bug:** the Python SDK cut streamed command output at rare line characters (such as U+2028), and the whole piece of output was lost without an error.
**Fix:** split the stream only where the event format says a line ends.

- Harness: **verified**.
- Checked again before sending: 668 tests pass on Python 3.12 and on Python 3.9 with the oldest supported httpx.
- PR opened: [superserve-ai/superserve#767](https://github.com/superserve-ai/superserve/pull/767).
- Cost $1.18.
