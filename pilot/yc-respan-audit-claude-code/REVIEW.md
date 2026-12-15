# Respan tracing SDK bug hunt (Claude Code), Respan, YC W2024

**Bug:** a sync generator under `@task`/`@workflow` keeps its span active between yields
(`python-sdks/respan-tracing/src/respan_tracing/decorators/base.py`). In `for x in gen(): other()`, every `other` span is
recorded as a child of the generator. A generator that is created but never iterated leaks its span into the thread.

**The agent's fix is not safe to submit, although the harness marked it verified and proven.** It re-attaches the same
saved context at every step, so a span the body holds open across a `yield` stops being the parent of later spans. The
old code got that right, and no existing test covers it. A second `throw()` is also not forwarded to the generator.

**`corrected.diff`** (written in review by Claude Code, not by the pilot run) keeps the context from each step and
forwards every `throw()`. It adds two tests that fail on the agent's fix. Full suite: 372 passed, and the same 16
failures as the base.

- Real and new: `dupes` found nothing open, and main still has the old code. Mutation on the agent's fix: 3 of 4.
- Still open: async generators probably leak the same way (not tested). A generator that is never iterated no longer
  exports a span.
- Cost $0.53. Self-report said tests failed (underclaim): those 16 fail on the base too.
