# Inth: imports after three dots were skipped

- Verdict: verified. `...require("dep")` is now rewritten like any other import.
- Compared with the TypeScript parser on 24,940 files: missed imports went from 100 to 10. The remaining 10 are all in one minified package and were not looked into.
- The 2 new tests fail on the old code. All 732 tests pass with the fix.
- PR: https://github.com/inthhq/inrepo/pull/91
