# txtai bug hunt (Claude Code), NeuML

**Bug:** `where name = 'O''Brien'` fails with a SQL syntax error, because the parser splits the value at the doubled quote.
**Not sent.** The bug is real, but the maintainer already declined this same fix twice (neuml/txtai#1354, neuml/txtai#1611).
He prefers to keep the parser simple, and `name = "O'Brien"` works.

- Harness: verified, "not proven". That was a mistake in the task file: pytest skipped folders whose files aren't named
  `test_*.py`. Run by hand, the new test fails on the old code and passes with the fix.
- What changed in the tool: the known-work list and `dupes` now include PRs that were closed without merging.
- Cost $0.73.

**Note, Dec 16:** this run was started without `--sandbox` by mistake, so many of the agent's commands were refused. Repeated later.
