# Review

Fix used as written. An earlier attempt stopped at setup because the task file did not quote a path with a space, so no agent ran ($0). That led to a new hint in the tool. The proof step could not name a failing test, because of how this suite prints its results, so the failing tests were checked by hand.
