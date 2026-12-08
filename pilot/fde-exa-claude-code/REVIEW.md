# Live pilot: Claude Code on exa-labs/exa-py #304 (sandboxed)

**Agent:** Claude Code (headless, Sonnet), `--sandbox`. This is not a Devin run.
**Date:** 2026-12-08. **Cost:** $0.53. **Diff:** 3 files, +109 / -40. Not pushed.

**Why:** Exa is hiring a Forward Deployed Engineer for EMEA, in London. #304 was open with no comments, PR or assignee; an outside user filed it on 2026-12-08.

## The bug and the fix

**Bug:** in auto mode, `wrap()` answered only the first of several `search` tool calls, so OpenAI-style APIs reject the next request.

**Fix:** sync and async now run every search, and every tool-call ID gets a result.

The agent chose this over setting `parallel_tool_calls: false`. Its reasons:
- some compatible servers reject that parameter
- it would override a caller who asked for parallel calls
- an existing test expects auto mode not to send it

## Reviewer checks

- Outside the sandbox, all 712 unit tests pass.
- Inside the sandbox, 203 tests errored because local port binding was blocked. That's a known limit of `--sandbox`; the fix is to allow localhost.
- The 6 new tests fail without the fix.

## For the PR text

- `exa_result` keeps only the first search's results when the model runs several searches. That's a maintainer decision.
- Follow AGENTS.md: a `fix:` commit title, and don't edit the version or changelog.

## Verdict

**Worth submitting.** Exa also publishes through an internal bot, so a maintainer may reimplement the fix themselves.
