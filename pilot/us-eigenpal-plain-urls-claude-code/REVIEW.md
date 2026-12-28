# Review

The project needs a newer Bun than this machine had, so the tool's own checks failed before and after the change, and its "verified" label only means "no worse than before". With the right Bun the typecheck, lint and format checks pass, and 9 of the 11 new tests fail on the old code. One rule was loosened by hand (addresses that touch a word) and a timing test was removed.
