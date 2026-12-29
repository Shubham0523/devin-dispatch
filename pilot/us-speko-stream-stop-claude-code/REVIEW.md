# Speko: stopping a stream early

- Verdict: verified.
- Tried against a local server, not the live Speko API: after a stop, the server sent 1 chunk instead of about 60.
- 20 new tests; the 16 that stop a stream early fail on the old code. All 94 tests pass.
- PR: https://github.com/SpekoAI/typescript-sdk/pull/14
