# Emdash bug hunt 2 (Claude Code), Emdash, YC W2026

**Bug:** discarding changes to a file such as `app/[id]/page.tsx` can also discard unsaved work in `app/i/page.tsx`. File names go
to Git as patterns, and `[id]` matches `i` or `d`. Stage and unstage have the same problem.
**Fix:** pass `--literal-pathspecs` to the Git commands in `stage`, `unstage` and `revert`.

- **verified** and **proven**. Confirmed in review with plain Git. All 84 checkout tests pass.
- The agent traced it from the app's discard button. That was the new rule after the first hunt, which wasn't worth sending.
- Uncommon, but the lost work can't be recovered. Not tried in the desktop app.
- **Merged, Dec 15:** generalaction/emdash#3777. Cost $1.69.
- After opening, a review bot noted that only untracked files were tested. Right, so four more cases were added. The harness's
  mutation check should have caught this: run `--mutate` before every PR.
