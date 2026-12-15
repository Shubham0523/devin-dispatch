# Graphiti bug hunt (Claude Code), Zep, YC W24

**Bug:** `validate_group_id` and `validate_node_labels` (`graphiti_core/helpers.py`) use `re.match` with a `$`
anchor, and `$` also matches before a trailing newline. `"group_1\n"` (from a file or env var) passes and becomes a
separate group; a label with `\n` is interpolated into Cypher.
**Fix:** `re.fullmatch` (2 lines).

- Harness: **verified** and **proven**: 3 new cases in `tests/test_group_id_validation.py` fail on the base and pass.
- Human review: correct, but **already known**: issue
  [getzep/graphiti#2301](https://github.com/getzep/graphiti/issues/2301) (Dec 6) with open fix PR
  [getzep/graphiti#2302](https://github.com/getzep/graphiti/pull/2302). **Do not submit.**
- Harness fix from this run: `dupes` found the issue but not the PR (its text doesn't name the functions). It now also
  searches open PRs that reference each issue it finds, and flagged #2302 as a likely duplicate.
- Cost $0.44. Self-report correct. Graphiti's own unit suite hangs without Neo4j; the task uses a 10 s DB-free subset.
