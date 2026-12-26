# Review

Fix used as written. The new test over all of Unicode added about 3 seconds, so it was narrowed to the characters the Unicode step changes. Ten unrelated tests failed here on both the old and the new code, because they can't run from a folder with a space in its name. From a folder without one, all 179 pass.
