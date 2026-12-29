# Review

Submitted as https://github.com/elmohq/elmo/pull/1473

- The tool said "verified" and that was right. The run cost $1.46.
- Checked by hand: 7 of the new tests fail on the old code and pass on the new. 943 unit tests, the type check and the linter pass.
- Changed by hand before sending: the agent also raised a version number that makes saved answers get processed again. That would have left saved mention positions pointing into the old text, so that commit was dropped and the maintainer was asked instead. The changelog line was reworded.
- An earlier start was stopped after a few seconds to correct the check command, which would have run tests that need a database.
