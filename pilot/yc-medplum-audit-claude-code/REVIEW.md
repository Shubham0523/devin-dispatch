# Medplum core bug hunt (Claude Code), Medplum, YC S2022

**Bug:** FHIRPath `replace()` (`packages/core/src/fhirpath/functions.ts`) passes the replacement to JavaScript's
`replaceAll`, which treats `$$`, `$&`, `` $` `` and `$'` as special. `'a,b'.replace(',', '$$')` returns `a$b`, not `a$$b`.
FHIRPath defines the replacement as plain text.
**Fix:** one line, pass the replacement through a function so it is inserted as is.

- **verified** and **proven**. The mutation check found nothing to mutate in a one-line change (0 mutants).
- New: main still has the bug. Open PR #11714 (a maintainer's, adds size limits) rewrites this same function but keeps
  the bug, so a fix now would conflict. #10186 edits the same file but not this line.
- **Impact: correct but uncommon.** Ordinary text such as `$5` already works; only those four sequences go wrong.
- **Wait for #11714 to merge, then rebase the one-line fix onto it.** Commits need a DCO sign-off; disclose AI help.
- Cost $0.59, plus $0.12 for an earlier run stopped by a usage limit. Self-report correct.
