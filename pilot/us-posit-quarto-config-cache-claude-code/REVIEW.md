# Review

Fix used as written. On the old code 3 of the 5 new tests fail, and with the fix all 42 pass. The VS Code extension that uses the code still type-checks. One case is left and named in the pull request: a settings file that `_quarto.yml` includes and that is broken for a moment. Not run in VS Code or with a real Quarto install.
