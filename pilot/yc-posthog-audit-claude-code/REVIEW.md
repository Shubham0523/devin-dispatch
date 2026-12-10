# PostHog posthog-python bug hunt (Claude Code)

**Bug:** `clean()` passed any `numbers.Number` through, but `json` only serialises `int` and `float`. An event with a
`numpy.int64`, `numpy.float32` or `Fraction` property (for example a pandas column sum) is silently lost.
**Fix:** `posthog/utils.py` converts other real numbers to `int` or `float`.

- Harness: **verified (no new failures)**. The suite has 42 pre-existing failures in this environment, the same with and without the fix.
- Human regression check: the 3 new `test_capture_keeps_event_with_non_builtin_number` cases **fail on the original code** and pass with the fix.
- Before submitting: PostHog's AI_POLICY.md requires disclosure, a stated test strategy and an author who can explain the fix. `main` requires signed commits.
