# Emdash bug hunt (Claude Code), Emdash, YC W2026

**Claim:** file mentions lose characters such as `\`, `<`, `>` and `&name;` when the chat reads them back.
**Verdict: do not send.** The fix passes the fail-then-pass proof, but real use barely reaches the bug, and it has a cost.

- The app always builds mentions from relative paths with `/` (it converts `\` first), so the Windows paths in the new test
  never occur. Only file names that contain `<`, `>`, `&name;` or a backslash are affected.
- The same text is sent to the coding agent as the prompt. The fix adds backslashes there, so the agent would read a wrong
  file name in exactly those cases. A safer fix would be in the chat's reader.
- **verified** (no new failures; one existing timing test is flaky) and **proven**. Cost $0.70. Medium confidence.
- The agent did not say how common the trigger is, although the task asked.
