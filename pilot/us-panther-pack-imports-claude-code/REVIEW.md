# Review

One change made by hand: the file is read as bytes, so a file that starts with a byte order mark still parses. A test was added for it.

Checked against the company's public rules: 95 of 873 rule files import a helper that the old code did not see.
