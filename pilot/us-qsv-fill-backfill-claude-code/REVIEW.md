# qsv: filling leading blanks in several columns

- Verdict: verified, and right.
- 1,800 random tables against a simple reference: 78 wrong before, 0 after.
- Three of the new tests fail on the old code. 2,736 tests pass; 9 fail with and without the change.
- The full feature set of qsv was not tested, only the lite one.
- PR: https://github.com/dathere/qsv/pull/5277
