# Traccia Python SDK bug hunt

**Result:** real bug, fix proven. Claude Code, $0.73, under 4 minutes. PR opened: https://github.com/traccia-ai/traccia-py/pull/111

**Bug:** Traccia's Spend Cap checks a call before it runs, using an estimate of the prompt size. When an OpenAI Responses
call passes `input=` as a list (the usual form), the estimate was missing, so the call was checked with no prompt size.

**Check:** 3 new test cases fail on their code and pass with the fix. Full suite: 956 passed, 1 skipped.

**Review changed it:** the first patch still counted tool calls and tool results as nothing, and gave a meaningless
number for lists of token IDs. Both fixed before commit.

**Not checked:** their hosted policy server, so how much a missing estimate lets through in practice is unknown.
No matching open issue or PR found on 15 Dec 2026.
