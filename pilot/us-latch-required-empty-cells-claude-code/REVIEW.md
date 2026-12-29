# LatchBio: empty cells in required columns

Verdict "verified", and it was right. The fix is one line: the fallback to `None` no longer overwrites the `InvalidValue("")` set just before it.

Checked again by hand: 106 tests pass, and 2 of the 4 new tests fail on the old code. The agent also warned that this is a visible change for anyone checking for `None`, which went into the pull request text.

Not tried against a real Latch workspace.
