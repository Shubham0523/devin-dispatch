# AnythingLLM bug hunt (Claude Code), Mintplex Labs, YC S2022

**Bug:** in agent flows, a variable such as `${users[1042].name}` is not filled in when `users` is an object keyed by
number, like `{"users":{"1042":{"name":"Ada"}}}`. `getValueFromPath` (`server/utils/agentFlows/executor.js`) treats every
number in brackets as a list position. The raw `${...}` text is then sent on to the next step.
**Fix:** only use list positions on lists; otherwise look the number up as a key.

- **verified** and **proven**. Main still has the bug; no open issue or PR found.
- Regression check in review: ten paths on old and new code, including text, numbers, null and lists. Only the broken
  case changed. `users.1042` (dot form) already worked, so there is a workaround.
- Mutation: 0 of 1 caught. Changing `&&` to `||` passes the tests, because a quoted key such as `['length']` on a list is
  not tested. Add that case before a PR.
- **Route:** CONTRIBUTING.md asks for a linked issue with each bug fix. Open the issue, then the PR.
- Cost $0.78, plus $0.92 for a first attempt that could not run tests (`attempt-1-blocked.jsonl`, our setup mistake). The
  harness first said `verify_failed` because it could not read Jest's file failures; that is now fixed.
