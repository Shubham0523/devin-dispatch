# Traceloop OpenLLMetry (traceloop-sdk) bug hunt (Claude Code)

**Bug:** with `traceloop_sync_enabled=True`, one `requests` ConnectionError (DNS failure, reset) during background
polling killed the polling thread (`thread_func` caught only `RetryError`). Prompts and the content-tracing allow
list then stayed stale until restart. **Fix:** 2 lines in `traceloop/sdk/fetcher.py`: log a warning, retry next poll.

- Harness: **verified, proven automatically**: `tests/test_fetcher.py::test_polling_survives_connection_error` fails on the original code and passes with the fix. $0.64.
