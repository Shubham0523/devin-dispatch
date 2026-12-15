# supabase-js bug hunt (Claude Code), Supabase, YC S2020

**Bug:** if an app sets `Prefer: return=minimal` on its Supabase client, then `insert(...).select()` (also upsert, update
and delete) asks the server for "minimal" and "representation" at once. The server uses the first one, so the rows the
caller asked for do not come back, and there is no error.
**Fix:** one line in `PostgrestTransformBuilder.select()`: replace the old value using their own `applyPreferences` helper.

- **verified** and **proven**: the new test fails on the old code and passes with the fix.
- The "first value wins" rule is documented in their `prefer.ts`. Not tested here against a live server (no Docker).
- Regression check in review: the header was compared for 35 combinations of client setting and query. Only requests that
  sent `return=` twice changed.
- Upstream: main still has the bug and no issue or PR found covers it. They merged the same kind of fix for `rpc()` on
  2026-12-15 (supabase/supabase-js#2851), so this follows a pattern they accept.
- Same pattern left alone: `count=`, `missing=` and `resolution=` in `PostgrestQueryBuilder` are also appended.
- Impact: medium when hit, but uncommon. It needs that header set on the client.
- **Good PR candidate.** Open an issue first, as #2851 did. Disclose AI help.
- Mutation check: nothing to mutate. Cost $1.50. Self-report correct.
- Harness note: the first verification said "not proven" because the task's test filter skipped the new test. Filter fixed.
