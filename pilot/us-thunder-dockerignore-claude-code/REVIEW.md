# Thunder Compute (YC), Claude Code

The agent's fix was kept: `.dockerignore` lines such as `./.env` now work, and a wildcard exception no longer loses nested files.

- One test was rewritten before the PR, because its `*` line would have hidden a mistake in the lines above it.
- Checked again outside the tool: the project's tests give the same result with and without the change, apart from the new tests.
- 12,000 random ignore files gave the same result with and without the shortcut that skips folders. 4,000 plain ones gave the same result as the old code.
- Not checked: a real build on Thunder, or a side-by-side run with Docker.

PR opened: https://github.com/Thunder-Compute/thunder-sandbox/pull/77

Harness: **verified**. Cost $1.22.
