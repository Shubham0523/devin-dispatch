# Laminar lmnr-python bug hunt (Claude Code)

**Bug:** `datasets.push(points, id=<UUID>)` put the raw UUID into the JSON body, so httpx raised
`TypeError: Object of type UUID is not JSON serializable` before sending anything. That breaks pushing by ID from the
sync and async clients, `LaminarDataset(id=...).push()` and `lmnr datasets push --id`.
**Fix:** `str(id)` in both clients, as `pull()` already does.

- Harness: **verified (no new failures)**. 13 pre-existing failures in this environment, unchanged.
- Human regression check: both new tests **fail on the original code** and pass with the fix.
- No CONTRIBUTING file in the repo, so the agent followed AGENTS.md.
