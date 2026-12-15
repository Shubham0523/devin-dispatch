# Epicenter bug hunt (Claude Code), Epicenter, YC S2025

**Bug:** `replaceFile` (`packages/core/src/disk.ts`) writes atomically by renaming a temp file over the target. When
the target is a symlink, the rename replaces the link itself. A `patch`/`edit`/`create` on a record linked under
`data/` turns the link into a plain file and leaves the real file stale, breaking the README's promise that "a link
under `data/` is followed" for writes.
**Fix:** resolve the link with `realpathSync` first and write where it leads.

- Harness: **verified** (the 26 scheduled-action/e2e failures are on the base too: sandbox timing) and **proven**:
  `replaceFile writes through a link and leaves the link in place` and `a patch writes through a linked record and
  keeps the link` fail on the base and pass with the fix.
- Human review: real and new (`dupes`: nothing open; main unchanged). Worth a PR. Trade-off for the maintainer: the
  temp folder now sits next to the link's target, which keeps the rename on one disk.
- Harness fix from this run: `bun test` failure lines (`(fail) name [ms]`) are now parsed, so bun repos get
  baseline-aware verdicts and proofs.
- Cost $0.90. Self-report correct.
