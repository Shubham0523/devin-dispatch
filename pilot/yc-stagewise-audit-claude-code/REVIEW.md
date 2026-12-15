# stagewise bug hunt (Claude Code), stagewise, YC S2025

**Bug:** the agent's `multiEdit` tool (`packages/agent-core/src/services/toolbox/universal-tools.ts`) accepts an empty
`old_string`. With `replace_all: true` it runs `content.split('').join(new_string)`, so `abc` becomes `aXbXc`, saves
that to disk and reports "Successfully applied 2 edits"; without `replace_all` it silently prepends. A model trying
to append or fill an empty file corrupts the user's file.
**Fix:** throw before reading or writing when `old_string` is empty, pointing the model to the write tool.

- Harness: **verified** (634 agent-core tests pass) and **proven**: "rejects an empty old_string instead of
  corrupting the file" fails on the base and passes with the fix. Mutation check: 1 of 1 caught.
- Human review: real, new and user-facing (`dupes`: only #1637, a different CRLF bug; main unchanged). Good PR
  candidate. A maintainer may also want `.min(1)` on the zod schema.
- Harness fix from this run: the mutation check mutated `or` inside the error message string. String literals are
  now blanked out before matching; the score went from 1/2 to 1/1.
- Cost $0.54. Self-report correct.
