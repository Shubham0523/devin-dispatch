# Review

Fix used as written. The first check says "not proven" because the setup installed newer packages than the project pins, so its tests could not load. With the pinned versions, the three new tests fail on the old code and pass with the fix. The full suite: 433 passed.

This led to a change in the tool: it now runs the verify command once before the agent starts, and stops if the test runner cannot start.
