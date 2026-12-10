# Pullfrog bug hunt (Claude Code)

**Bug:** in a repo with `package.json` but no lockfile, `await_dependency_installation` returned `status: completed`
plus "Node.js dependency installation failed via npm. Error: unknown error", telling the agent to diagnose a failure
that never happened (prep skipped the install on purpose). The agent then wastes turns chasing a phantom error.
**Fix:** `mcp/dependencies.ts` reports the skip.

- Harness: **verified (no new failures)**, 1 pre-existing failure unchanged, and **proven automatically**: the new test in `mcp/dependencies.test.ts` fails on the original code and passes with the fix.
