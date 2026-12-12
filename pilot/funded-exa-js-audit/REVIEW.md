# Bug hunt: exa-labs/exa-js (Claude Code, sandboxed)

**Agent:** Claude Code (headless), `--sandbox --allow-local`. Not a Devin run.
**Date:** 2026-12-11. **Cost:** $0.87. **Time:** 126 s. **Diff:** 2 files, +33. Not pushed.

## Bug
`streamAgentEvents` in `src/agent/client.ts` splits Server-Sent Events (SSE) only on `\n\n`. The SSE spec also allows CRLF and CR line endings. With a CRLF body, no event boundary is found until the stream closes. Then the whole body is parsed as one event and dropped or garbled. The answer/search stream parser already tolerates CRLF, so the agent parser is the odd one out.

**How a user hits it:** `exa.agent.runs.create({ stream: true })` behind a proxy or gateway that rewrites line endings.

## Fix
Normalise CRLF/CR to LF before splitting. A trailing CR is held until the next chunk, since its LF may arrive there.

## Checks
- Unit suite: 369/369 before, 370/370 after. Typecheck clean.
- **Fail-then-pass proof:** the new test `streams Agent run events from an SSE body with CRLF line endings` fails on base 1101cee and passes with the fix. It also covers a CRLF pair split across two chunks.
- No matching issue or PR on GitHub (searched "CRLF", 2026-12-11).

## Caveats for the PR
- The agent's confidence is **medium**: it could not confirm that Exa's server ever sends CRLF. Frame the PR as spec compliance, not a production outage.
- Delete the two-line code comment if the maintainers prefer no comments.
- The agent left one adjacent spec gap alone: `dataLinePayload` requires `data: ` with a space.
- Follow AGENTS.md: `fix:` title, and don't edit the version or changelog.

## Verdict
Real but minor. Good as a small, low-risk second PR after exa-py#305 gets a review, not before.
