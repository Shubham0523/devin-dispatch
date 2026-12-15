# DeepEval bug hunt, second pass (Claude Code), Confident AI, YC W25

**Bug:** `MMLU.load_benchmark_dataset` (`deepeval/benchmarks/mmlu/mmlu.py`) caches the first task's few-shot examples
and never rebuilds them, so every later subject is prompted with the first subject's examples.
**Fix:** rebuild `shots_dataset` from each task's own dev split.

- Harness: **verified** and **proven** (`test_mmlu_few_shots_come_from_the_task_being_evaluated` fails on the base).
- Human review: correct, but **duplicate** again: open PR
  [confident-ai/deepeval#3236](https://github.com/confident-ai/deepeval/pull/3236) (Sep 2). `dupes` flagged it.
- Why the prompt list missed it: DeepEval has 500+ open PRs and #3236 is older than the 400 newest. Now every open
  PR is fetched (only fix-like titles kept), then the oldest issues are dropped to fit 30k characters; #3236 and
  #3463 are both in the list.
- Takeaway: DeepEval has about 300 open bug-fix PRs, so most easy bugs there are already claimed. Moving on rather
  than spending more here. Cost $1.63 (higher: the agent read a lot).
