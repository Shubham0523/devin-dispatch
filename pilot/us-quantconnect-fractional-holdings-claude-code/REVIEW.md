# Review

Fix used as written. 12 new tests fail on the old code.

The first check said "not proven". The new tests went into a file the check commands did not run, and the agent was never shown those commands. patch-and-prove now puts them in the agent's prompt. With that file added to the check, the fix is proven.
