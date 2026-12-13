# oh-my-openagent bug hunt (Claude Code), Sisyphus Labs, YC W27

**Bug:** Hashline edits on the same line were applied replace → append → prepend. When a replace turns a line into
several lines (or deletes it) and an append targets the same line, the append lands in the wrong place:
replace line 2 with `[2a, 2b]` + append after line 2 gave `2a, after, 2b`. With a deleting replace, it lands after line 3.
**Fix:** precedence `append, replace, prepend` (one line, `packages/hashline-core/src/edit-operations.ts`).

- Harness: **verified**, scoped suite 1231 pass / 0 fail. **Proven**: new test fails on base, passes with fix.
- Human review: traced the apply loop (edits sorted bottom-up, same-line ties by precedence); the fix is correct and
  keeps the existing "replace before prepend" test green. Diff `diffs/yc-omo-audit.diff` is the fix commit only (the harness diff also held
  ~46 bundle files the repo's setup hook regenerated; dropped).
- Dupe check (2026-12-13): `dev` still has the old order; no matching issue/PR. Related but different: #7495/#7496.
- Cost $0.57. PR opened 2026-12-13: https://github.com/code-yeongyu/oh-my-openagent/pull/16698 (CLA pending).
