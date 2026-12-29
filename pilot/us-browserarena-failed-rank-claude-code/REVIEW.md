# Notte: failed providers ranked first

- Verdict: verified. The code was kept as written.
- Compared old and new rankings on 320 lists made from the project's real results: 248 were identical, and in the other 72 only the failed providers moved.
- 2 of the 3 new tests fail on the old code; the third checks that normal rankings do not change. All 201 tests pass, and the built site gives the right order.
- The browser layout tests were not run.
- PR: https://github.com/nottelabs/browserarena/pull/265
