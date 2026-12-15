# mcp-use Python bug hunt (Claude Code), Manufact, YC S2025

**Bug:** when streamable HTTP fails and `HttpConnector.connect()` falls back to SSE
(`libraries/python/mcp_use/client/connectors/http.py`), it cleans up the failed manager with
`connection_manager.close()`. `ConnectionManager` has no `close()`, only `stop()`, and the `AttributeError` is
swallowed by `except Exception: pass`. So every connect to an SSE-only server leaks a background task and an open
httpx client. The existing test mocked a `close()` that doesn't exist, which hid it.
**Fix:** `close()` → `stop()` (1 word).

- Harness: **verified** (305 → 306 passed) and **proven**:
  `test_sse_fallback_stops_failed_streamable_manager` (with a spec'd mock) fails on the base and passes with the fix.
- Human review: correct and new (`ConnectionManager` defines only `stop()`; main still calls `close()`; `dupes`
  found only unrelated TypeScript client PRs). Good PR candidate. Their AI_POLICY.md allows AI help if disclosed.
- Cost $0.39. Self-report correct.
