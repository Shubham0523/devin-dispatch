# Weave (YC W25), Claude Code

**Bug:** Weave Checks posts suggested code changes on pull requests. When the suggestion itself contained a code block (any README change), GitHub ended it early, so accepting it saved a cut-off file.

**Fix:** the wrapper around a suggestion is now always longer than any run of backticks inside it, in the pull request comments and in the command line output.

- Harness: verified. The new tests fail on the old code and pass on the new.
- Checked again: 447 tests pass; 20,000 random suggestions read back with a separate Markdown parser, none broken with the fix, 9,695 broken without it.
- Not checked: a live pull request on GitHub.
- PR opened: https://github.com/weave-os/checks/pull/25
- Cost: 0.91 USD
