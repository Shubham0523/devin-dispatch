# Elementary bug hunt (Claude Code), Elementary, YC W2022

**Bug:** `edr send-report --select model:orders` also includes `customer_orders` in the report summary. The filter only
checks that a model's full name *ends* with the text you typed.
**Fix:** match the whole model name (`elementary/monitor/api/tests/tests.py`).

- **verified** and **proven**: the new test fails on the old code and passes with the fix. Mutation check 2 of 2. All 606
  existing unit and integration tests still pass.
- Regression check in review: ten filters on old and new code. `orders` no longer matches `customer_orders`, and a partial
  name (`ders`) no longer matches anything. Full names, `project.model`, versioned models, tags and owners are unchanged.
- `--select model:...` is shown in their own docs for this command.
- New: main still has the bug; no issue or PR found.
- Risk: someone may rely on partial names by accident. Mention it in the issue.
- **Good PR candidate.** Small and easy to explain. Their guide asks for an issue first. 13 of the last 19 closed outside
  PRs were merged.
- Cost $0.56. Self-report correct.
- Harness note: first reported as "not proven, no source files changed", because Elementary keeps product code in a folder
  called `tests`. Fixed in devin-dispatch, with a test.
