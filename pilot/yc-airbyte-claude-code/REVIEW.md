# Live pilot: Claude Code on Airbyte Python CDK #1256 (Airbyte, YC W20)

**Agent:** Claude Code (headless, Sonnet). This is not a Devin run.
**Date:** 2026-12-08.
**Cost:** $1.45 API-equivalent, 14 minutes.
**Diff:** +324 / -18 across 8 files. Nothing was pushed or posted.

## How the issue was chosen

This is a second pass over YC repos: supabase-py, posthog-python, langfuse-python, Onyx, OpenPipe ART, Hatchet and LiteLLM.

| Repo | Why it was skipped |
|---|---|
| supabase-py, langfuse-python | No free issues |
| posthog-python #146 | Two volunteers already |
| ART #961 | Maintainer's own draft (#973) exists |
| ART, other issues | Need GPUs |
| LiteLLM #50761 | A contributor is already root-causing it |

**Kept: [#1256](https://github.com/airbytehq/airbyte-python-cdk/issues/1256).** A CDK team member filed it with a written design and acceptance criteria. It had 0 comments and no PR.

## What the agent built

- `ConnectorStateManager` tracks streams whose full refresh is in progress. Their state messages carry `__ab_full_refresh_in_progress: true`.
- A `successful_read_callback` on `DefaultStream` clears the marker only when the stream finishes without errors.
- `create_state_delegating_stream` picks `full_refresh_stream` when the marker is present. Unmarked (old) states behave as before.
- **Tests:** 5 new end-to-end tests. Each fails mid-sync, resumes, then completes, covering:
  - non-partitioned cursors
  - per-partition cursors
  - global cursors with `parent_state`
  - streams with no cursor
  - an in-progress state past the retention period

## Reviewer checks

- **658 tests pass** across the touched modules, re-run independently.
- **ruff check:** clean.
- **ruff format:** 1 file needs reformatting (trivial).
- **mypy:** not run.

## Review concerns, which a maintainer has to decide

1. **A resumed full refresh has no lookback window.** Before the change, a resume used `incremental_stream`, whose lookback re-reads late-arriving records. Now a resume from an in-progress checkpoint uses `full_refresh_stream` from that checkpoint, which has no lookback.
   - The CDK's own standard check (`_cursor_state_checks`) flags this: the agent added a test asserting it reports `CHECKPOINTS`.
   - The agent then changed four existing checks to strip the marker, so they still pass. Connectors that run these standard tests on a `StateDelegatingStream` could start failing.
   - This trade-off is the main thing to raise with maintainers.
2. **Scope creep.** `FinalStateCursor` now shares the source-level state manager for every stream built by the factory, not only for `StateDelegatingStream`. It looks harmless, but it's a wider change than the issue needs.
3. **The behaviour trade-off from the issue's open questions.** A stream with a partition that always fails now stays on `full_refresh_stream` forever, instead of eventually switching to incremental.
4. **Gaps the agent flagged from reading the code, untested:**
   - a `StateDelegatingStream` used as a parent with `incremental_dependency`
   - global-cursor resumes missing updates to parents read in the first attempt

## Verdict

The implementation is competent and well tested. It is **not ready to submit as a finished PR**, because concern 1 is a design decision for the Airbyte team.

The right next step is a comment on the issue, or a **draft** PR, that shows the approach and asks about the lookback trade-off. Whoever submits it must be able to defend 324 lines of state-management code. That is a much higher bar than the 95-line Reflex change.
