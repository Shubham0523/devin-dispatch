# Nessie (YC), Claude Code

**Bug:** if the server stopped while an agent was running, the run stayed "running" in the database and that agent never ran again.
**Fix:** at the next start, once the port is taken, unfinished runs are marked as failed.

- Harness: **verified**.
- Checked again before sending: all 20 tests pass, and the test that starts the real server fails on the old code. Tested with a newer better-sqlite3 than the locked one, which doesn't build on Node 26.
- Not solved: an agent process that outlives the server is not stopped.
- PR opened: [nessielabs/boring-orchestrator#23](https://github.com/nessielabs/boring-orchestrator/pull/23).
- Cost $1.09.
