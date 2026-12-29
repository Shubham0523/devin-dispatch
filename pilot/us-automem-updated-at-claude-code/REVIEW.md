# AutoMem: updated_at never changed on an edit

Verdict "verified", and the fix is right: one line, so that `PATCH /memory/{id}` sets `updated_at` to the current time.

Checked again by hand outside the sandbox: 1,263 unit tests pass, and 2 of the 3 new tests fail on the old code. The agent said it was not sure, because its own test run never finished: the tests kept trying to reach a site the sandbox blocks.

One mistake here was not the agent's. The commit was edited by hand while the tool was still checking it, at a moment when the original files were back in place, so the first version of the pull request had the tests but not the fix. It was put right within minutes. The saved diff was damaged in the same way and has been replaced with the agent's real one. The tool now gives no verdict when a branch changes during the check, and says to leave the folder alone.
