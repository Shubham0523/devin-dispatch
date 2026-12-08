# Live pilot: Claude Code on cohere-ai/cohere-python #844 (sandboxed)

**Agent:** Claude Code (headless, Sonnet), `--sandbox`. This is not a Devin run.
**Date:** 2026-12-08. **Cost:** $0.47. **Diff:** 2 files, +119 / -8. Not pushed.

**Why:** Cohere is hiring Forward Deployed Engineers in the UK, Europe and the **Middle East**. Its subagent scout found #844, which was open with no comments, PR or assignee. An outside user filed it on 2026-12-08.

## The bug and the fix

**Bug:** `wait` / `async_wait` could sleep a full `interval` past the deadline, poll again, and return success instead of raising `TimeoutError`.

**Fix:**
- uses a monotonic deadline
- caps each sleep at the time left
- raises before starting another poll

`utils.py` is in `.fernignore`, so Fern regeneration won't overwrite the change.

## Reviewer checks

- I re-ran outside the sandbox: 5/5 new fake-clock tests pass, and 4 of them fail on the old code.
- I read the diff. It's minimal and matches the code around it.

## For the PR text

- No final poll happens at the deadline, so a job that finished during the last sleep now raises. That matches the issue's expected behaviour, but say so in the PR.
- The client tests weren't run: they need `CO_API_KEY`.

## Verdict

**Worth submitting.** Do it soon: the reporter, or another contributor, may send their own PR.
