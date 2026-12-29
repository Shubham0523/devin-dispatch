# Patch & Prove

An AI coding agent fixes real bugs in other people's open source projects, and this tool proves each fix before a person sends it in.

**Live proof board:** [shubham0523.github.io/patch-and-prove](https://shubham0523.github.io/patch-and-prove/), updated every 15 minutes.

![A real run: the agent fixes a login bug in better-fetch, and new tests fail on the old code and pass on the new code](docs/demo.gif)

A real run on [better-fetch](https://github.com/better-auth/better-fetch), a library for calling web APIs: 2 min 49 s, $0.96, waiting time shortened. It dropped the login when the password was empty ([task file](tasks/us-better-fetch-basic-auth.yaml)). The fix from an earlier run of the same task is [waiting for review](https://github.com/better-auth/better-fetch/pull/158).

This project was called devin-dispatch until 29 December 2026.

## Results

<!-- merged-prs:start -->
- **46 pull requests merged** by the maintainers of 38 projects (as of 29 December 2026)
- **87%** of 198 runs passed the project's own tests, run by the tool, not the agent
- **150 of 161** checked fixes came with a test that fails before the fix and passes after
- **$0.88** typical cost of one run, about 4 minutes
- The agent said "tests pass" when they didn't in 3 of 175 checked runs, and was too cautious in 34. That is why the tool checks for itself.

A few of the merged fixes:

| Project | What was fixed |
|---|---|
| [CopilotKit aimock #803](https://github.com/CopilotKit/aimock/pull/803) | Ollama tool calls lost their ids, so tool results could not be matched to the call that asked for them |
| [WorkOS emulate #257](https://github.com/workos/emulate/pull/257) | List calls ignored the search, domain and organization filters |
| [LaunchDarkly js-core #2324](https://github.com/launchdarkly/js-core/pull/2324) | Token usage was not reported for structured output in the LangChain provider |
| [LanceDB #5860](https://github.com/lancedb/lancedb/pull/5860) | Adding a second search filter silently changed how the first one was applied |
| [PostHog Python #1386](https://github.com/PostHog/posthog-python/pull/1386) | An event was lost if it contained a NumPy number, such as a pandas total |

[See all 46 merged pull requests](MERGED_PRS.md), or the [live list on GitHub](https://github.com/pulls?q=is%3Apr+author%3AShubham0523+is%3Amerged+merged%3A%3E%3D2026-12-01).
<!-- merged-prs:end -->

These numbers and the list update themselves every 15 minutes from GitHub and the run records in [`pilot/`](pilot). More fixes are [waiting for review](https://github.com/pulls?q=is%3Apr+author%3AShubham0523+is%3Aopen+created%3A%3E%3D2026-12-01).

## How it works

1. **Describe the task** in a small file: the repo, the bug, and how to run its tests.
2. **The agent works on a private copy** with no internet. It can edit and test, but it can't push code or open pull requests.
3. **The tool runs the project's tests itself** and ignores failures that were there before.
4. **It asks for proof:** a new test must fail on the old code and pass on the new code. Small sabotage edits to the fix must be caught too.
5. **A person reviews the change** and decides whether to send it.

## Quickstart

You need [uv](https://docs.astral.sh/uv/) and a logged-in [Claude Code](https://claude.com/claude-code).

```bash
uv sync
uv run patch-and-prove run tasks/dask-distributed.yaml --agent claude-code --dry-run   # see the agent's instructions
uv run patch-and-prove run tasks/dask-distributed.yaml --agent claude-code --sandbox \
  --workdir ../pilot-work --log results/dask.jsonl --budget-usd 2
```

`uv run patch-and-prove --help` lists every command, and the old `devin-dispatch` command still works. To check any pull request, whoever wrote it, use `patch-and-prove prove-pr` or the [GitHub Action](examples/proof-check.yml).

Claude Code ran almost every fix here. Gemini works too, and Devin is supported but not yet run live. For running a trial at a company, see the [pilot playbook](docs/pilot-playbook.md).
