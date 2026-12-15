# Morphik bug hunt (Claude Code), Morphik, YC X25

**Bug:** `_coerce_number` (`core/utils/typed_metadata.py`) rejects NaN/infinity only for float inputs, so number
metadata sent as a string (`"nan"`, `"inf"`, `"1e999"`) or a `Decimal` is stored as a non-finite number.
**Fix:** a `_require_finite` check on the string and Decimal paths.

- Harness: **verified** and **proven**: 6 cases of the new test fail on the base and pass with the fix.
- Human review: correct, but **duplicate**: open PR
  [morphik-org/morphik-core#405](https://github.com/morphik-org/morphik-core/pull/405) fixes exactly this. Flagged
  by `dupes`. **Do not submit.**
- That made 3 duplicates in 7 bug hunts (Skyvern, Graphiti, Morphik). Harness change from this run: `run` now puts
  the repo's open PR and issue titles in an audit prompt so the agent skips known bugs (`--no-known` turns it off).
- Cost $0.63. Self-report said tests failed (underclaim): it never got a clean full-suite run in the sandbox.
