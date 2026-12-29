# Copper: Hesai XT32 driver

- Verdict: the tool said "not proven" for one step (it could not name the failing test) but verified the rest. The fix is right.
- Real capture in the repo: 0 of 1,000 packets parsed before, 1,000 after.
- With the old code, 5 of the 9 tests fail.
- Not tested with a sensor. The repo's `just` command was not run; its cargo parts were.
- PR: https://github.com/copper-project/copper-rs/pull/1937
