# assistant-ui bug hunt (Claude Code), assistant-ui, YC W2025

**Claim:** a finished tool call whose output is `undefined` keeps its spinner forever (`packages/ai-sdk`).
**Verdict: do not send.** The test passes the fail-then-pass proof, but ordinary use does not reach the bug.

- Real AI SDK 7.1.1 over a local server, six return values, with and without a final text: a server tool that returns
  nothing arrives as `null`, and old and new code show the same result.
- An in-process agent also gives `null`.
- assistant-ui's own `ToolResponse` turns `undefined` into `"<no result>"`.
- The one trigger found: an app calls the AI SDK's `addToolOutput` itself with `output: undefined`. There the old code stays
  at `requires-action` and the fix finishes the call.
- The agent was honest: medium confidence, and it said it had built the input by hand.
- Cost $1.23.
- Harness note: a passing proof shows that a fix changes behaviour, not that users hit the bug. Bug hunts now have to show
  the real trigger too.
