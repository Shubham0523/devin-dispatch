# What changed after the agent's fix

- Code that starts mid-line with three backticks and closes on a later line had lost its protection. Restored, with a test.
- After a review comment on the pull request: a list marker, a quote marker or a deep indent before the backticks could close a code block early. Fixed, with tests.

The saved diff is the agent's version, before both changes.
