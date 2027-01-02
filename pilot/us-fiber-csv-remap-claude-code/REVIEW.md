# Fiber AI (YC), Claude Code

**Bug:** correcting a column after validating a CSV still imported the old column.

**Fix:** changing a column clears the old result, so it has to be validated again.

- Harness: verified, but not proven: the agent could not start a browser for its own test.
- Checked again: the browser test was run separately. 2 of 3 tests fail on the old code, all 3 pass on the new one.
- Not checked: the specs that need a real Fiber API key.
- PR opened: https://github.com/fiber-ai/open-fiber/pull/27
- Cost: 0.84 USD
