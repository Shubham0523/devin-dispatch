# Review

Submitted as https://github.com/protomaps/PMTiles/pull/714

- The tool said "verified" and that was right. The run cost $0.68 and the fix was used as written.
- The bug was found by converting small files of each type and comparing the result with the project's own Go converter.
- Checked by hand: all 30 tests pass, and four of the five new ones fail on the old code. The fifth covers damaged input.
