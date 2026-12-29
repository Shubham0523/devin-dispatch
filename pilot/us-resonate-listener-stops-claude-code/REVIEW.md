# Resonate: a Python worker stopped listening after 5 minutes

Verdict "verified", and it is right.

Also checked without any shortcuts, against a local server: the old listener died at 301 seconds, the new one was still receiving at 320 seconds on its first connection.

The first run was on an old repo. The SDK had moved into the company's main repo in November, so that run was stopped and repeated there. `open-to-prs` then refused the main repo, because its owner lands outside fixes through their own pull requests. That rule is fixed.

Not done: a run with the real Resonate server.
