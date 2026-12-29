# Platformatic: conditions inside where.or

- Verdict: right, but the tool said "not proven". It could not read test names from this repo's Node test output, so the proof was redone by hand: all 3 new tests fail on the old code.
- SQLite: 80 tests pass. PostgreSQL (PGlite): 11 pass, and a real array column went from a 500 to the right rows.
- Changed before the PR: the new error moved to the file that holds the other errors.
- PR: https://github.com/platformatic/platformatic/pull/5476
