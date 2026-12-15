# Burr bug hunt (Claude Code), started by DAGWorks, YC W2023, now Apache

**Bug:** build two apps from the same `ApplicationBuilder` with saved state turned on, and the second app crashes on its
first step (`IntegrityError: UNIQUE constraint failed` with SQLite). Each `build()` adds another "save" hook to the builder,
so every step is saved twice.
**Fix:** attach the save hook to the app being built, not to the shared builder.

- **verified** and **proven**: two new tests (normal and async) fail on the old code and pass with the fix. Mutation 1 of 1.
- Realistic case checked in review: one builder making an app for each of three requests. Old code crashes on the second
  request; with the fix all three work. Building once, resuming a saved app and user hooks behave as before.
- New: main still has the bug. No open PR fixes it. apache/burr#1056 (closed) was about a clearer error message when a step
  is saved twice; it did not remove this cause.
- Doubt: their docs don't mention reusing a builder, so they may call it unsupported. Worth an issue first.
- **Good PR candidate.** Many outside fixes of this size were merged in the last two months. Disclose AI help.
- Cost $1.30. Self-report correct. Not tested: Postgres and Redis. The optional Ray test is left out because Ray hung on
  this Mac during the re-check, unrelated to the fix.
