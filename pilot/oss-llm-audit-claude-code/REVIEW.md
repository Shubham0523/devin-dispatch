# simonw/llm: bug hunt

**Result:** nothing to submit. Claude Code, $2.23, about 5 minutes.

The agent found one real bug: `llm embed COLLECTION ID --format json` prints `null`. It is already fixed in open PR #1851,
so the agent dropped it and changed nothing. I did not re-check its search by hand.
