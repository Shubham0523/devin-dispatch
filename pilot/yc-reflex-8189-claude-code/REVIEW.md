# Reflex #8189 (Claude Code)

**Issue:** workers started by `uvicorn`/`granian --workers` each compile into the shared `.web`. **Fix:** starting
the ASGI app directly is backend-only; the frontend compiles only when `reflex run` or `AppHarness` sets a flag.

- Harness: **verified (no new failures)**. 22 pre-existing failures in this environment, unchanged.
- Human regression check: 5 new tests **fail on the original code** and pass with the fix.
- Review: a real behaviour change across 15 files, including docs, news fragments and a `reflex-base` floor bump. A
  hand-started server (even `uvicorn --reload`) no longer builds the frontend. Discuss with maintainers on the issue
  before opening a PR, and consider typing the news fragment `breaking`.
