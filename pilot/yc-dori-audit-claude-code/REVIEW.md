# dori-superagent bug hunt (Claude Code), Sisyphus Labs, YC W27

**Bug:** `inboxFile` names every non-herdr inbox `hc--<id>.jsonl`, and `refOfFile` reads it back as an hc terminal, so a
queued omo-host session is flushed by `dori duty` through the hc runtime with the session UUID as a terminal id.
**Fix:** an `omo-host--` prefix, read back as omo-host (`src/inbox-files.ts`).

- Harness: **verified** (633 pass, 8 skip, 0 fail). **Proven**: new test fails on base, passes with fix.
- Human review: correct.
- **Duplicate:** open upstream PR #297 ("support omo-host as a lane runtime") already writes `omo-host--<uuid>.jsonl`.
  Not new; do not submit.
- Cost $0.36.
