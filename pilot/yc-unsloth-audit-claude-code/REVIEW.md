# Unsloth Studio bug hunt (Claude Code), YC S2024

**Result: no bug proven, no code changed.** Outcome `needs_human`, cost $1.78.

- The agent reports checking 4,000 random schedules across 10 time zones, `.gitignore` rules against real Git, and Word,
  OpenDocument, RTF, email, EPUB and Excel files. Nothing it could prove with a failing test.
- Not searched: research, dataset recipes and coding traces. It did not run the repo's test suite.
- Nothing to open upstream.

**Note, Dec 16:** this run was started without `--sandbox` by mistake, so many of the agent's commands were refused. Repeated later.
