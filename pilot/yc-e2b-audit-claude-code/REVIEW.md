# E2B Python SDK bug hunt (Claude Code)

**Bug:** `request_timeout=0` (meaning "disabled") became the 60 s default on sandbox instance methods (`kill`,
`pause`, `connect`, `set_timeout`...), so `sandbox.pause(request_timeout=0)` still timed out after 60 s.
**Fix:** `get_api_params()` passes 0 on instead of `None` (`packages/python-sdk/e2b/connection_config.py`).

- Harness: **verified**. Offline suite green: 1054 passed, 32 skipped.
- Human regression check: the 4 new tests in `tests/test_sandbox_request_timeout.py` **fail on the original code** and pass with the fix.
