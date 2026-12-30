# Luminal (YC), Claude Code

**Bug:** `conv_nd` accepted a 2-D or 3-D input with no batch dimension, then crashed while putting the output back together.
**Fix:** start the output dimensions at the right place when there is no batch.

- Harness: **verified**.
- Checked again before sending: results match a plain hand-written convolution, and batched inputs behave as before. The full `luminal` tests pass; one unrelated progress test failed in 1 of 5 full runs and passes alone.
- PR opened: [luminal-ai/luminal#750](https://github.com/luminal-ai/luminal/pull/750).
- Cost $0.89.
