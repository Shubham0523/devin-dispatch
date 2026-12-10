# Langfuse langfuse-python bug hunt (Claude Code)

**Bug:** score uploads ignored `Retry-After` on HTTP 429, so all 3 attempts ran inside the rate-limit window and the
batch was lost (bulk eval runs hit this). **Fix:** the score consumer uses the same `call_with_retries` helper as
`get_prompt` and media uploads.

- Harness: **verified (no new failures)**. 28 pre-existing failures/errors in `tests/unit/test_prompt.py` (CI env vars not set here), unchanged.
- Human regression check: `test_waits_for_retry_after_when_rate_limited` **fails on the original code** and passes with the fix.
- Tradeoff (agent-flagged): `flush()` and `shutdown()` can block longer under rate limiting, up to the 60 s cap.
