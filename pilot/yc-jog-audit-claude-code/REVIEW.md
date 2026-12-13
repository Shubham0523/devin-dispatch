# joggernaut bug hunt (Claude Code), Jog, YC W27

**Bug:** `tools/check.py` leak scan used `rx.search` (first match only). If a line has the allow-listed
`noreply@anthropic.com` first, a real email later on the same line is never flagged.
**Fix:** flag if any `finditer` match is not allow-listed (1 line).

- Harness: **verify_failed**, not caused by the change: `check.py` flags `.git:1` (a worktree's `.git` file holds an
  absolute path); base fails the same way. `&&` then skipped selftest.
- **Proven by hand:** `tests/test_check_leaks.py::test_leak_after_allowed_email_on_same_line_is_flagged` fails on base,
  passes with fix; `tools/selftest.py` 0 problems.
- Human review: correct, new (main unchanged, no matching issue/PR). Low impact: it guards the repo's own commits.
- Cost $0.28. PR opened 2026-12-13: https://github.com/usejog/joggernaut/pull/79 (test moved into tools/selftest.py).
