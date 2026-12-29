# Review: VOYGR, waiting for a job

Correct. The tool said verified, and a separate check agreed.

- Against a real local server with a 2-second limit, a busy server made the old code wait 12 seconds and raise the wrong error. Now it stops at 2.0 seconds with `TimeoutError`.
- All 660 tests pass, and 4 of the new ones fail on the old code. The live API was not used.
- Pull request: voygr-tech/dev-tools 17.
