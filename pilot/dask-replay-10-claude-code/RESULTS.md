# Replay pilot: Claude Code on 10 real dask/distributed bugs

**Agent:** Claude Code (headless, Sonnet), run with `patch-and-prove run --agent claude-code`. This is not a Devin run; the same task file runs on Devin with `--agent devin`.
**Date:** 2026-12-08.
**Settings:** 50-minute limit and a $3 cap per bug, one bug at a time.
**Result: 3 of 10 bugs resolved,** meaning every test dask's maintainers wrote for the fix passed. The whole run cost $5.34 API-equivalent: $1.78 per resolved bug, or about $0.53 per attempt. It took 3.2 hours.

This run replaces the [first 4-bug run](../dask-replay-claude-code/RESULTS.md). It uses a fixed test setup and a longer time limit.

## Method

Each task is a bug that dask/distributed has already fixed. The agent gets three things:

- the code as it was **before** the fix, in a snapshot with no git history
- the issue text
- no network or GitHub access

Scoring uses the maintainers' tests from the real fix:

- **FAIL_TO_PASS:** tests that failed before the fix. All of them must pass.
- **PASS_TO_PASS:** tests that already passed. All of them must still pass.

The agent's own report is not used to decide the result.

## Results

| Fix PR | Issue | Fix merged | Verdict | FAIL_TO_PASS | PASS_TO_PASS | Cost (USD) | Time | Why it failed (maintainers' test) |
|---|---|---|---|---|---|---|---|---|
| #9391 | [#9390](https://github.com/dask/distributed/issues/9390) `Client.cancel` drops the client | 2026-11-30 | **resolved** | 4/4 | 7/7 | 0.70 | 27 min | |
| #9393 | [#9392](https://github.com/dask/distributed/issues/9392) `InvalidTransition fetch->waiting` crash | 2026-11-30 | **resolved** | 2/2 | 1/1 | 0.59 | 27 min | |
| #9351 | [#9350](https://github.com/dask/distributed/issues/9350) Bokeh 3.10 breaks `LocalCluster` shutdown | 2026-08-20 | timeout | 0/2 | 0/0 | 0.41 | 50 min | Dashboard tests hang on the unfixed code, so the agent ran out of time waiting for them |
| #9282 | [#9253](https://github.com/dask/distributed/issues/9253) `get_task_stream()` misses tasks | 2026-06-09 | unresolved | 0/1 | 1/1 | 0.60 | 20 min | Test calls a new `start_index` argument the agent didn't add |
| #9281 | [#9094](https://github.com/dask/distributed/issues/9094) misleading worker CLI error | 2026-06-04 | unresolved | 0/1 | 2/2 | 0.35 | 10 min | Error message doesn't mention `--preload`, which the test expects |
| #9197 | [#8529](https://github.com/dask/distributed/issues/8529) `retry` produces huge logs | 2026-05-19 | unresolved | 0/2 | 2/2 | 0.32 | 2 min | Truncation format differs from the one the test expects |
| #9195 | [#8490](https://github.com/dask/distributed/issues/8490) Total CPU % on /workers tab | 2026-03-02 | unresolved | 0/1 | 6/6 | 0.30 | 9 min | Test reads an internal field (`_is_total`) the agent didn't create |
| #9174 | [#5069](https://github.com/dask/distributed/issues/5069) `popen` ignores PATH binaries | 2026-01-22 | unresolved | 0/1 | 1/1 | 0.84 | 19 min | Test expects an exact error message |
| #9120 | [#9112](https://github.com/dask/distributed/issues/9112) rename worker thread prefix | 2025-10-02 | unresolved | 0/1 | 1/1 | 0.57 | 5 min | Thread name built in a different order (`Dask-...-WorkerName` vs `WorkerName-Dask-...`) |
| #9057 | [#9054](https://github.com/dask/distributed/issues/9054) `client.submit` serializes inputs repeatedly | 2025-04-30 | **resolved** | 1/1 | 2/2 | 0.66 | 23 min | |

Agent diffs: [`diffs/`](diffs/). Raw logs: [`results.jsonl`](results.jsonl) (agent run) and [`scored.jsonl`](scored.jsonl) (verdicts).

## What we learned

1. **Strict scoring hides "near misses."** In 6 of the 7 failures, the maintainers' test checked a choice the issue never specified: an exact message, a new argument name, an internal field, or a name format. Clean crashes were rare. This is a known limit of SWE-bench-style scoring. These failures do not prove the agent's fix was right; each one needs a human to judge it. For a customer pilot this suggests two levers:
   - write the expected interface into the ticket
   - have a reviewer triage near misses rather than count them as plain failures
2. **The agent's self-report is unreliable both ways.** It said "tests not confirmed" on 2 of the 3 fixes that passed. It said "tests pass" on #9197, which failed. Score with the project's tests, not with the agent's confidence.
3. **Environment beats intelligence on some bugs.** #9351 failed because the unfixed code makes the dashboard tests hang. Better tooling around the agent would help it more than a better model: per-test timeouts and choosing which tests it runs.
4. **Results vary between runs.** #9391 and #9393 were resolved in both the 4-bug run and this one. #9282 hit the 40-minute limit before, but finished this time, though its fix didn't pass. A real pilot should repeat each task more than once.

## Limits

- 10 bugs from one repository. Treat this as a demonstration of the method, not a benchmark.
- These are the newest 10 dask bugs that passed validation. Five candidates were skipped because their tests didn't fail before the fix, so they give no signal. The older fixes (2025 to mid-2026) may overlap with the model's training data.
- Costs are the API-equivalent figures Claude Code reports. The run itself used a Claude Pro subscription.
