# Review

Fix kept, with one guard added by hand: an update through a changing key, such as state[key]++, is left alone, because the generated setter would be wrong for it. 4 new tests fail on the old code. 32 snapshot tests fail with and without the change. The end-to-end tests were not run.
