# Medplum core bug hunt (Claude Code), Medplum, YC S2022

**Bug:** FHIRPath `replace()` (`packages/core/src/fhirpath/functions.ts`) passes the replacement to JavaScript's
`replaceAll`, which treats `$$`, `$&`, `` $` `` and `$'` as special. `'a,b'.replace(',', '$$')` returns `a$b`, not `a$$b`.
FHIRPath defines the replacement as plain text.
**Fix:** one line, pass the replacement through a function so it is inserted as is.

- **verified** and **proven**. The mutation check found nothing to mutate in a one-line change (0 mutants).
- New: main still has the bug. The two open PRs flagged for editing the same file (#11714, #10186) don't touch this line.
- **Impact: correct but uncommon.** Ordinary text such as `$5` already works; only those four sequences go wrong.
- Good small PR: clear spec, one line, outside contributors get merged. Commits need a DCO sign-off; disclose AI help.
- Cost $0.59, plus $0.12 for an earlier run stopped by a usage limit. Self-report correct.
