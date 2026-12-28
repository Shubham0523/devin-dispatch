# Review

Fix used with changes: the arithmetic code was shortened and two guards were added by hand. A review bot then found four more cases (a zero divisor, an invalid decimal, fractional maths on whole numbers, and logging a BigInt). All four were real and are fixed. 13 of the 14 new tests fail on the old code. Not tested in a running app.
