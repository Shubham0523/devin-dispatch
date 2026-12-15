# DeepEval bug hunt (Claude Code), Confident AI, YC W25

**Bug:** `EvaluationDataset.save_as()` (`deepeval/dataset/dataset.py`) rebuilds each `Golden` without `token_cost`,
`input_token_count` and `output_token_count`, so every JSON/JSONL/CSV export writes them as null.
**Fix:** pass the three fields through (3 lines).

- Harness: **verified** and **proven**: `test_save_as_preserves_token_cost_and_counts[json|jsonl]` fail on the base
  and pass with the fix.
- Human review: correct, but **duplicate**: open PRs
  [confident-ai/deepeval#3463](https://github.com/confident-ai/deepeval/pull/3463) (Oct 15) and
  [#3566](https://github.com/confident-ai/deepeval/pull/3566) (Nov 1) fix the same thing. **Do not submit.**
- Why the harness missed it, both fixed in this commit:
  - The prompt listed only the 60 newest open PRs; DeepEval has 500+. Now: up to 400 PRs that look like fixes plus
    open issues, capped at 30k characters.
  - `dupes` searched only the enclosing class (`EvaluationDataset`, shared by dozens of PRs). It now also searches
    identifiers on the added lines (`token_cost`), which found both PRs.
- Cost $0.61. Self-report said tests failed (underclaim): pandas is missing, so 12 CSV tests fail on the base too.
