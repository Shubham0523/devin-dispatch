# Artil (YC), Claude Code

**Bug:** mentioning an account in the forum did nothing when its name was in Hindi, Thai or a similar script, because the name was cut off.

**Fix:** the whole name is read.

- Harness: verified.
- Checked again: the new test fails on the old code, and all 216 tests pass on the new one. Their database check fails on this machine, on the original code too.
- Not checked: names saved in a different Unicode form from the one typed. That was already so, and is named in the PR.
- PR opened: https://github.com/artilai/connect/pull/100
- Cost: 0.33 USD
