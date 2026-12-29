# ClawRouter: flattened code indentation

- Verdict: verified. The fix was kept as written.
- Measured on 500 files of Python's standard library: 460 no longer parsed after the old step, 0 after the new one. The step saves 1.9% now, not 16.4%, and the pull request says so.
- 5 new tests fail on the old code. One other test fails with and without the change.
- PR: https://github.com/BlockRunAI/ClawRouter/pull/811
