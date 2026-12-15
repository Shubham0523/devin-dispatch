# EDSL bug hunt (Claude Code), Expected Parrot, YC F2025

**Bug:** `MultipleChoiceResponseValidator.fix()` (`edsl/questions/question_multiple_choice.py`) repairs invalid model
answers by digit substring/prefix matching. On a 1-10 linear scale an out-of-range `12` becomes `1`, `99` becomes
`9`, and `2.5` on a 1-5 scale becomes `2`. A wrong answer is silently recorded as a valid one, which skews survey
results instead of being rejected.
**Fix:** leave a bare number that isn't itself an option unrepaired, so validation rejects it.

- Harness: **verified** (no new failures) and **proven**: 5 cases of
  `test_QuestionLinearScale_out_of_range_number_is_not_repaired` fail on the base and pass with the fix. Mutation
  check: 3 of 3 deliberate breaks caught.
- Human review: correct and new (`dupes`: the only same-file PRs are large feature PRs #2915/#3117 that don't touch
  `fix()`; main unchanged). Good PR candidate; only 9 open PRs, small team.
- Harness fix from this run: `dupes` searched `from` (from a `from __future__` hunk header); keywords are now skipped.
- Setup note: EDSL needs its own pinned `pytest<8` and `pytest-asyncio<0.24`, or every test errors.
- Cost $0.69. Self-report correct.
