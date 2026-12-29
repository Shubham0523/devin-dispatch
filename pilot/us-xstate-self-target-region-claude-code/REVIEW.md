# Review

Submitted as https://github.com/statelyai/xstate/pull/6125

- The tool said "verified" and that was right. The run cost $1.16 and the fix was used as written.
- Checked by hand: the comparison with the JavaScript version needs a network install, so it could not run in the sandbox. Run afterwards, 405 tests pass with the fix and 3 fail without it.
- A random test of 48,000 events ended in an impossible pair of states 256 times on the old code and never on the new.
