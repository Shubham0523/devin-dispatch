# Inngest inngest-py bug hunt (Claude Code)

**Bug:** when the Inngest API rejected an out-of-band sync (`/fn/register` 4xx/5xx), `_parse_out_of_band_response`
built the error response but never returned it, so the app's `PUT /api/inngest` answered 200. A deploy script that
syncs with a bad key or invalid function config sees success although nothing registered.
**Fix:** one line, `return comm_res` in `comm_lib/handler.py`.

- Harness: **verified**, and **proven**: `Test_out_of_band_sync::test_rejected_registration` (+ `_sync`) fail on the original code and pass with the fix.
