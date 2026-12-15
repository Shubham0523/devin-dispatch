# Ragas bug hunt (Claude Code), YC W24

**Bug:** the legacy `context_entity_recall` metric divides by the length of the reference entity *list*, while the documented
formula uses sets. If the LLM extractor repeats an entity, the score is too low: reference `[Paris, Paris, France]`, fully
covered by the context, scores 0.667 instead of 1.0.
**Fix:** divide by the size of the set (`src/ragas/metrics/_context_entities_recall.py`), as the newer collections version does.

- Harness: **verified**, no new failures (1 failure and 5 errors in `tests/unit`, all also on base). **Proven**: the new test
  fails on base, passes with the fix.
- Claude Code review: correct; scores without repeated entities do not change. The legacy metric is deprecated (removal
  planned for v1.0), and how often an extractor repeats an entity was not measured.
- Dupe check (2026-12-15): none. Closed PR #2919 changed the epsilon in the collections version, not this.
- Chance of merge is low: `open-to-prs` says 4 of the last 94 closed outside PRs merged.
- Cost $0.40. Not submitted.
