# Reactotron: the "copy as cURL" command

Verdict "verify_failed", and that was fair. The fix was right, but an existing test expected the old, unquoted command, and the task had told the agent to change only two files. It said exactly that instead of editing the test.

Changed by hand before sending: that one test, and `--globoff` for URLs with brackets such as `ids[]=1`, which curl refuses even when quoted.

Checked by pasting the commands into bash and zsh against a local server, and with the project's full check (`build-and-test:local`). 12 tests fail without the fix. The desktop app was not started.
