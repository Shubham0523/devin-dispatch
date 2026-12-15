# Traceloop OpenLLMetry (traceloop-sdk) bug hunt (Claude Code)

**Bug:** with `traceloop_sync_enabled=True`, one `requests` ConnectionError (DNS failure, reset) during background
polling killed the polling thread (`thread_func` caught only `RetryError`). Prompts and the content-tracing allow
list then stayed stale until restart. **Fix:** 2 lines in `traceloop/sdk/fetcher.py`: log a warning, retry next poll.

- Harness: **verified, proven automatically**: `tests/test_fetcher.py::test_polling_survives_connection_error` fails on the original code and passes with the fix. $0.64.
- Rechecked 2026-12-15 on upstream main (47ea007): the bug is still there. With the fix, all 503 traceloop-sdk tests pass;
  without it, the new test fails. No issue or PR found. **Good PR candidate.**
