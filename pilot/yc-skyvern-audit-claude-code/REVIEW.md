# Skyvern bug hunt (Claude Code), Skyvern, YC S23

**Bug:** `encode_url` (`skyvern/utils/url_validators.py`) percent-encodes a literal `+` in the query string as
`%2B`. Every file download goes through it, so `?name=my+file.pdf` is requested as `my%2Bfile.pdf`: the server reads
a plus sign where the user meant a space.
**Fix:** add `+` to the query's safe characters (1 line).

- Harness: **verified** and **proven**. `tests/unit/test_url_validators.py::test_encode_url_preserves_plus_in_query`
  fails on the base and passes with the fix. Mutation check: no mutable operator in the changed line (0 mutants).
- Human review: the bug is real. **Duplicate:** open PR
  [Skyvern-AI/skyvern#8651](https://github.com/Skyvern-AI/skyvern/pull/8651) (opened 2026-09-25) fixes this and other
  reserved characters. Found with the new `patch-and-prove dupes` check. **Do not submit.**
- Cost $0.58. The agent's self-report said tests failed (an underclaim): its full-suite run hit sandbox-blocked network
  tests that fail on the base too.
