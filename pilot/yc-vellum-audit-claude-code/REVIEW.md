# Vellum workflows SDK bug hunt (Claude Code), Vellum, YC W23

**Bug:** `NodePorts.__call__` (`src/vellum/workflows/ports/node_ports.py`) supports several if/else groups on one node
but decides `else` by whether *any* port on the node fired. With groups `a_if/a_else` and `b_if/b_else`, a=True and
b=False invokes only `a_if` (never `b_else`); a=False invokes `a_else` and skips group b. That branch silently never runs.
**Fix:** track whether the current group fired; stop at an `else` only when the node has one group.

- Harness: **verified** and **proven** (3 of the 4 new cases fail on the base and pass with the fix). Mutation: 3 of 5.
- Human review: real, new (`dupes`: nothing open; main unchanged). Multi-group nodes are supported: the repo has a
  workflow test for them. The task's verify command missed `tests/workflows`, so I ran it by hand: same 4 failures on
  base and fix.
- **Incomplete, finish before a PR:** in a multi-group node, if `if` and `elif` in one group are both true, both fire
  (before and after this fix). `elif` should also be skipped when `group_invoked` is true. A mutant on the `elif` line
  survived because no new test covers `elif`.
- Cost $0.97. Self-report said tests failed (underclaim): those 4 fail on the base too.
