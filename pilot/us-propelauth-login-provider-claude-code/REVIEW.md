# Review

Fix used as written. The tool first said "not proven", because Rust keeps its tests in the same file as the code. The proof was done by hand: with the original code, five of the new tests crash. The tool now handles this case itself and finds the same five tests. Not tested against a real PropelAuth account.
