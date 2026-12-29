# Dodo Payments: uses left on discount codes

- Verdict: verified. The code was kept as written.
- 5 new tests, one per provider; all 5 fail on the old code. All 292 tests pass and the type check is clean.
- Tested with the repo's mocked providers, not live accounts.
- PR: https://github.com/dodopayments/dodo-migrate/pull/67
