# Review

Fix changed by hand after the run. The agent's pattern caught the missed phrases ("You have pneumonia") but would have stopped catching some that were already caught, so it was tightened and more tests were added. The agent had also put another contributor's name in a licence header; that was corrected. With the final version, 1136 tests pass and 12 of the 32 new ones fail on the old code.

The repo lets only collaborators open pull requests, which was found out after the run. The bug was reported as [issue 149](https://github.com/wandb/rai-toolkit/issues/149) with a link to the ready fix. The tool could already spot such a repo, but only when asked. `run` now checks first and skips a repo that is closed to outsiders.
