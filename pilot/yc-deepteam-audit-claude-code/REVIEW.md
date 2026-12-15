# DeepTeam bug hunt (Claude Code), Confident AI, YC W2025

**Bug:** run `red_team()` again with `reuse_simulated_test_cases=True` while the target is failing, and a case that passed the
first time is printed as `PASS`, although the overview and the export both call it errored.
**Fix:** check the error before the score when printing the table (`deepteam/red_teamer/red_teamer.py`).

- **verified** and **proven**. Mutation 0 of 2, but both mutants give the same result for real scores.
- Checked in review through the real `red_team()` with a fake model, sync and async, four orders of pass and fail. Only
  "pass then fail" changes. Their getting-started guide shows this re-run.
- Low severity: only the printed table was wrong. They merged the same fix for exports (confident-ai/deepteam#298).
- Seen, not changed: a case that errored once is never retried on a re-run.
- **PR opened:** confident-ai/deepteam#319. Cost $1.17.
