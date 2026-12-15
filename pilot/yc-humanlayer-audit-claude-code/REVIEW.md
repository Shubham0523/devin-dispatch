# HumanLayer bug hunt (Claude Code), HumanLayer, YC F24

**Bug:** `SESSION_TRAILER_LINE_RE` (`packages/git-attribution/src/evidence/trailer/session-trailer.ts`) ends in
`(.+)$`, and `.` does not match `\r`. A commit message with CRLF line endings (written on Windows, or passed with
`git commit -F` from a CRLF file) has its `HumanLayer-Session` trailer ignored, so an agent's commit is classed as
`human` and its metadata redacted instead of booked as `confirmed`.
**Fix:** `(.+?)\s*$`, trimming trailing whitespace including `\r` (1 line).

- Harness: **verified** (no new failures; the `githooks(5)` canary test fails on the base too: local git documents a
  `rebase` hook) and **proven**: both new CRLF tests in `session-trailer.test.ts` fail on the base and pass with the
  fix. The agent had only seen one of them fail; the harness checked the other. Mutation check: a regex change has
  no operator to mutate (0 mutants).
- Human review: correct and new (`dupes`: nothing open mentions it; main unchanged). Good PR candidate; their
  CONTRIBUTING asks for one change per PR with tests.
- Cost $0.53. Self-report said tests failed (underclaim): the canary fails on the base too.
- Harness fix from this run: `dupes` read TypeScript `export const X` as a function named `export`. Fixed and tested.
