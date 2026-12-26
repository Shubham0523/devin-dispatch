# devin-dispatch

AI coding agents often say "done, tests pass" when that isn't true. devin-dispatch gives an agent a real task in a real codebase, then checks the work itself.

## Results so far

**16 pull requests merged by other companies' maintainers:**

| Project | What was fixed |
|---|---|
| [PostHog Python #1386](https://github.com/PostHog/posthog-python/pull/1386) | An event was lost if it contained a NumPy number, such as a pandas total |
| [PostHog JS #6214](https://github.com/PostHog/posthog-js/pull/6214) | Streamed AI calls were recorded under the wrong model name |
| [LanceDB #5860](https://github.com/lancedb/lancedb/pull/5860) | Adding a second search filter silently changed how the first one was applied |
| [Hamilton #1860](https://github.com/apache/hamilton/pull/1860) | Building a result matrix crashed on a NumPy number, such as `arr.sum()` |
| [oh-my-openagent #16698](https://github.com/code-yeongyu/oh-my-openagent/pull/16698) | A text added after a line landed in the wrong place when that line was also replaced |
| [oh-my-openagent #16699](https://github.com/code-yeongyu/oh-my-openagent/pull/16699) | A folder inside the project named like `..cache` was wrongly treated as outside it |
| [Emdash #3777](https://github.com/generalaction/emdash/pull/3777) | Discarding changes to a file like `[id].tsx` could also wipe unsaved work in another file |
| [Lucebox #1178](https://github.com/Luce-Org/lucebox/pull/1178) | A CI check skipped undocumented settings when a path like `models/*.gguf` came before them |
| [Reflex #8175](https://github.com/reflex-dev/reflex/pull/8175) | Faster compile: components share one color-mode provider instead of each building its own |
| [Joggernaut #79](https://github.com/usejog/joggernaut/pull/79) | The leak check missed a leak that came after an allowed address on the same line |
| [Traccia #111](https://github.com/traccia-ai/traccia-py/pull/111) | The token check before an AI call missed input given as a list of messages, images included |
| [Taskdesk #2203](https://github.com/taskdeskdev/taskdesk/pull/2203) | Two files with the same name arriving together: one overwrote the other |
| [Taskdesk #2221](https://github.com/taskdeskdev/taskdesk/pull/2221) | The nightly memory job read teammates' messages as if they were the person's own |
| [Taskdesk #6398](https://github.com/dreamshiftdev/dreamshift/pull/6398) | Moving a chat to a new server could cut a message in half an emoji, which strict AI APIs then refuse |
| [Tinfoil #985](https://github.com/tinfoilsh/tinfoil-webapp/pull/985) | Dollar signs were doubled inside some code blocks |
| [HarnessRouter #991](https://github.com/HarnessRouter/harnessrouter/pull/991) | Links in an agent's reply opened the wrong file, or one that doesn't exist |

More are open, including the newest three: [PropelAuth #95](https://github.com/PropelAuth/rust/pull/95), [SingleStore #186](https://github.com/singlestore-labs/singlestoredb-python/pull/186) and [Datalab #83](https://github.com/datalab-to/omni_extract_bench/pull/83). Claude Code wrote the fixes. For the newest ones it also did the review and opened the pull requests, with my go-ahead.

**What the runs showed:**
- The agent's own word on whether the tests pass was right in 67 of 93 checked runs. It said "pass" wrongly 2 times and was too cautious 24 times. That is why the tool runs the tests itself.
- "Tests pass" is not the whole story either. The Browserless fix passed every check and still broke one case, which the agent had mentioned in its notes. The tool now prints those notes next to the result ([details](pilot/us-browserless-claude-code/REVIEW.md)).
- On 10 bugs that dask had already fixed, the agent solved 3, scored by dask's own tests ([details](pilot/dask-replay-10-claude-code/RESULTS.md)).
- Finding work that is free to take is harder than writing the fix: only 66 of 2,753 recent issues were ([details](pilot/scout-2026-12-08/RESULTS.md)).

Every run is on the [dashboard](dashboard/index.html) (download it and open it in a browser). Each folder in [`pilot/`](pilot) holds one run's code change and results, most with a written review.

## How it works

1. **Describe the task** in a small file: which repo, what to do, and how to run its tests.
2. **The agent works on a private copy.** It can edit and test, but it is blocked from pushing code or opening pull requests.
3. **The tool runs the project's tests itself** and ignores failures that were there before.
4. **It asks for proof.** A new test must fail on the old code and pass on the new code.
5. **It looks for duplicates**, in case someone already has a fix open.
6. **A person reviews the change** and decides whether to submit it.

## Try it

You need [uv](https://docs.astral.sh/uv/) and a logged-in [Claude Code](https://claude.com/claude-code).

```bash
uv sync
uv run pytest    # 140 tests, no network needed

# Preview the instructions the agent would get
uv run devin-dispatch run tasks/dask-distributed.yaml --agent claude-code --dry-run

# Run it, with the agent's internet access turned off
uv run devin-dispatch run tasks/dask-distributed.yaml --agent claude-code --sandbox \
  --workdir ../pilot-work --log results/dask.jsonl --budget-usd 2

# Build the dashboard
uv run devin-dispatch dashboard
```

`uv run devin-dispatch --help` lists every command.

**Check any pull request, whoever wrote it:** `devin-dispatch prove-pr` passes only if the change comes with a test that fails without it. It also runs as a [GitHub Action](examples/proof-check.yml).

## Which agents it supports

- **Claude Code:** used for almost every run here.
- **Gemini:** works, with one run so far.
- **Devin:** built and tested against a fake Devin server, not yet run live.

## More

- [Pilot playbook](docs/pilot-playbook.md): how I'd run an AI-engineer trial at a company
- [Onboarding a Gulf enterprise](docs/enterprise-onboarding-gulf.md): a 90-day plan
