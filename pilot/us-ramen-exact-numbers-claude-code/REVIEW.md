# Ramen: exact numbers from Postgres

- Verdict: verified. The fix is one dependency feature and was kept as written; the rest is tests.
- 2 of 4 new tests fail without it. The other two guard code that reads numbers in other ways.
- The first build takes most of the time: over 1,100 packages. The task can start from a folder that is already built (`SEED_TARGET`).
- PR: https://github.com/reyzai/ramen/pull/64
