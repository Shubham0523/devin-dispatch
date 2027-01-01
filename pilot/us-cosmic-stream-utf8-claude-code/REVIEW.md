# Cosmic (YC), Claude Code

**Bug:** streamed AI text showed a broken symbol in place of an accent or emoji when it was split between two network chunks.

**Fix:** unfinished bytes wait for the next chunk.

- Harness: verified.
- Checked again: the same text was split at each of 68 positions. Before, 8 gave broken text; now none do. The built package also gives whole text from a local server that sends one byte at a time.
- Not checked: the real Cosmic API. The SDK has no test setup, so no test was added.
- PR opened: https://github.com/cosmicjs/cosmic-sdk-js/pull/100
- Cost: 0.34 USD
