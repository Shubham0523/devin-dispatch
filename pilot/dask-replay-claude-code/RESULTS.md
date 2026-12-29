> **Superseded** by the [10-bug run](../dask-replay-10-claude-code/RESULTS.md), which fixed a test-setup bug that was skipping valid tasks.

# Replay pilot: Claude Code on 4 real dask/distributed bugs

**Agent:** Claude Code (headless, Sonnet), run with `patch-and-prove run --agent claude-code`. This is not a Devin run. The same task file runs on Devin with `--agent devin`.
**Date:** 2026-12-07.
**Result:** 2 of 4 bugs were resolved, meaning dask's own tests for the fix passed. Each resolved fix cost about $0.54 (API-equivalent).

## Method

Each task is a bug dask/distributed has already fixed. The agent gets the code as it was **before** the fix, in a snapshot with no git history, so it can't look up the answer. It also gets the issue text. It has no network access and no GitHub access.

Scoring uses the tests that dask's maintainers wrote with the real fix:

- **FAIL_TO_PASS:** tests that failed before the fix. All of them must pass.
- **PASS_TO_PASS:** tests that already passed. None of them may break.

The scorer does not trust the agent's own report.

## Results

| Bug | Issue | Fix merged | Verdict | FAIL_TO_PASS | PASS_TO_PASS | Cost (USD) | Time |
|---|---|---|---|---|---|---|---|
| `Client.cancel` drops the client on a task no client wants | [#9390](https://github.com/dask/distributed/issues/9390) | 2026-11-30 | **resolved** | 4/4 | 7/7 | 0.46 | 28 min |
| Worker crashes with `InvalidTransition fetch->waiting` | [#9392](https://github.com/dask/distributed/issues/9392) | 2026-11-30 | **resolved** | 2/2 | 1/1 | 0.63 | 26 min |
| Bokeh 3.10 breaks `LocalCluster` shutdown on a running loop | [#9350](https://github.com/dask/distributed/issues/9350) | 2026-08-20 | timeout (40 min) | 0/2 | 0/0 | n/a* | 40 min |
| High latency makes `get_task_stream()` miss tasks | [#9253](https://github.com/dask/distributed/issues/9253) | 2026-06-09 | timeout (40 min) | 0/1 | 1/1 | n/a* | 40 min |

\* When a run is killed at the time limit, its cost report is lost. The cost is unknown, not zero.

Agent diffs: [`diffs/`](diffs/). Raw logs: [`results.jsonl`](results.jsonl) (agent run) and [`scored.jsonl`](scored.jsonl) (verdicts).

## What we learned

1. **The agent's self-report isn't the verdict.** On #9390 the agent said its change was untested, yet dask's tests show it fully resolved. Customers need the independent test-based score, not the agent's confidence.
2. **Time limits matter more than token budgets.** Both failures came from the 40-minute wall clock, not the $3 cap. Most of that time went to dask's slow distributed test suite. For a customer pilot, the next lever is test selection (run only the relevant tests) and a longer limit for hard bugs.
3. **Training data doesn't explain the two wins.** Both resolved fixes were merged on 2026-11-30, one week before this run.

## Limits

- 4 bugs is a small sample. Treat the numbers as a demonstration of the method, not a benchmark.
- The tasks were the first 4 that passed validation. Many recent candidates were skipped because validation produced no test results; that is still being investigated.
- Costs are the API-equivalent figures Claude Code reports. The run itself used a Claude Pro subscription.
