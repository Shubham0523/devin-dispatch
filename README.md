# Patch & Prove

AI coding agents often say "done, tests pass" when that isn't true. Patch & Prove gives an agent a real task in a real codebase, then checks the work itself.

**Live proof board:** [shubham0523.github.io/patch-and-prove](https://shubham0523.github.io/patch-and-prove/), every merged fix and the numbers behind it, updated every 15 minutes.

This project was called devin-dispatch until 29 December 2026.

## Results so far

<!-- merged-prs:start -->
**45 pull requests merged by other companies' maintainers** (as of 29 December 2026; [see the live list on GitHub](https://github.com/pulls?q=is%3Apr+author%3AShubham0523+is%3Amerged+merged%3A%3E%3D2026-12-01)):

| Project | What was fixed |
|---|---|
| [reactotron #1634](https://github.com/infinitered/reactotron/pull/1634) | fix(reactotron-core-ui): make "Copy as cURL" send the logged request |
| [relay #2591](https://github.com/AgentWorkforce/relay/pull/2591) | fix(sdk): tell action.failed listeners when input or output is invalid |
| [0security #1723](https://github.com/0sec-labs/0security/pull/1723) | fix(sentinel): fire just-after-midnight schedules on the day after the clocks go forward |
| [alpaca-trade-api-js #408](https://github.com/alpacahq/alpaca-trade-api-js/pull/408) | fix(rate-limit): keep the process alive while requests are queued |
| [influxdb3_plugins #215](https://github.com/influxdata/influxdb3_plugins/pull/215) | fix(threshold_deadman_checks): query the right window when the server isn't on UTC |
| [docx-editor #3260](https://github.com/eigenpal/docx-editor/pull/3260) | fix(docx-to-markdown): keep plain-text web addresses working as links |
| [elmo #1473](https://github.com/elmohq/elmo/pull/1473) | Join the cited pieces of Claude and Mistral answers without line breaks |
| [astronomer-cosmos #3285](https://github.com/astronomer/astronomer-cosmos/pull/3285) | Support ClickHouse connections without a password |
| [growthbook-python #194](https://github.com/growthbook/growthbook-python/pull/194) | fix: save sticky buckets found through the fallback attribute |
| [lucebox #1277](https://github.com/Luce-Org/lucebox/pull/1277) | fix(server): keep strings matched by a JSON schema pattern valid JSON |
| [Superlinked SIE #1442](https://github.com/superlinked/sie/pull/1442) | In the LlamaIndex integration, search queries were encoded as if they were documents, which weakens search results |
| [CopilotKit aimock #803](https://github.com/CopilotKit/aimock/pull/803) | Ollama tool calls lost their ids, so tool results could not be matched to the call that asked for them |
| [HarnessRouter #991](https://github.com/HarnessRouter/harnessrouter/pull/991) | Links in an agent's reply opened the wrong file, or one that doesn't exist |
| [Tinfoil #985](https://github.com/tinfoilsh/tinfoil-webapp/pull/985) | Dollar signs were doubled inside some code blocks |
| [Extend react-xlsx #96](https://github.com/extend-hq/react-xlsx/pull/96) | Gradient cell fills were drawn in a different direction from Excel |
| [WorkOS emulate #257](https://github.com/workos/emulate/pull/257) | List calls ignored the search, domain and organization filters |
| [LaunchDarkly js-core #2324](https://github.com/launchdarkly/js-core/pull/2324) | Token usage was not reported for structured output in the LangChain provider |
| [SerpApi MCP #94](https://github.com/serpapi/serpapi-mcp/pull/94) | Bing reverse image searches rejected the image_id they need |
| [Reflex #8470](https://github.com/reflex-dev/reflex/pull/8470) | Decimal formats rounded differently in the browser than in Python |
| [Pipecat client #321](https://github.com/pipecat-ai/pipecat-client-web/pull/321) | The start request could send its Content-Type header twice or reuse a stale one |
| [Traccia #127](https://github.com/traccia-ai/traccia-py/pull/127) | Redaction missed US phone numbers written with brackets, spaces or +1 |
| [Modelence #594](https://github.com/modelence/modelence/pull/594) | Sign-in links broke in the plain-text part of sign-in emails |
| [assistant-ui #11557](https://github.com/assistant-ui/assistant-ui/pull/11557) | State saved under a key that isn't text could no longer be read back |
| [OpenWork #8595](https://github.com/different-ai/openwork/pull/8595) | Importing Claude Code history skipped everything from before a compaction |
| [Emdash #3828](https://github.com/generalaction/emdash/pull/3828) | Skill descriptions that run over several lines were not read |
| [FastMCP #714](https://github.com/punkpeye/fastmcp/pull/714) | Tools whose output schema has a Zod registry id were left out of the tool list |
| [dbt-duckdb #1053](https://github.com/duckdb/dbt-duckdb/pull/1053) | datediff gave wrong SQL when its arguments were expressions |
| [Alpaca #970](https://github.com/alpacahq/alpaca-py/pull/970) | Crypto symbols like BTC/USD broke position, asset and watchlist requests |
| [turbopuffer #316](https://github.com/turbopuffer/turbopuffer-python/pull/316) | A row attribute with the same name as a model method could not be read |
| [Modelence #575](https://github.com/modelence/modelence/pull/575) | Removing a collation option did not rebuild the index |
| [SigNoz agent-skills #141](https://github.com/SigNoz/agent-skills/pull/141) | Datadog monitor import misread number thresholds, anomaly groups and notification handles |
| [Taskdesk #6398](https://github.com/dreamshiftdev/dreamshift/pull/6398) | Moving a chat to a new server could cut a message in half an emoji, which strict AI APIs then refuse |
| [Traccia #111](https://github.com/traccia-ai/traccia-py/pull/111) | The token check before an AI call missed input given as a list of messages, images included |
| [oh-my-openagent #16698](https://github.com/code-yeongyu/oh-my-openagent/pull/16698) | A text added after a line landed in the wrong place when that line was also replaced |
| [oh-my-openagent #16699](https://github.com/code-yeongyu/oh-my-openagent/pull/16699) | A folder inside the project named like `..cache` was wrongly treated as outside it |
| [Hamilton #1860](https://github.com/apache/hamilton/pull/1860) | Building a result matrix crashed on a NumPy number, such as `arr.sum()` |
| [LanceDB #5860](https://github.com/lancedb/lancedb/pull/5860) | Adding a second search filter silently changed how the first one was applied |
| [PostHog JS #6214](https://github.com/PostHog/posthog-js/pull/6214) | Streamed AI calls were recorded under the wrong model name |
| [PostHog Python #1386](https://github.com/PostHog/posthog-python/pull/1386) | An event was lost if it contained a NumPy number, such as a pandas total |
| [Emdash #3777](https://github.com/generalaction/emdash/pull/3777) | Discarding changes to a file like `[id].tsx` could also wipe unsaved work in another file |
| [Lucebox #1178](https://github.com/Luce-Org/lucebox/pull/1178) | A CI check skipped undocumented settings when a path like `models/*.gguf` came before them |
| [Joggernaut #79](https://github.com/usejog/joggernaut/pull/79) | The leak check missed a leak that came after an allowed address on the same line |
| [Taskdesk #2221](https://github.com/dreamshiftdev/dreamshift/pull/2221) | The nightly memory job read teammates' messages as if they were the person's own |
| [Reflex #8175](https://github.com/reflex-dev/reflex/pull/8175) | Faster compile: components share one color-mode provider instead of each building its own |
| [Taskdesk #2203](https://github.com/dreamshiftdev/dreamshift/pull/2203) | Two files with the same name arriving together: one overwrote the other |
<!-- merged-prs:end -->

The list updates itself every 15 minutes from GitHub ([how](devin_dispatch/prs.py)). More are waiting for review: [open pull requests](https://github.com/pulls?q=is%3Apr+author%3AShubham0523+is%3Aopen+created%3A%3E%3D2026-12-01). Claude Code wrote the fixes. For the newest ones it also did the review and opened the pull requests, with my go-ahead.

**What the runs showed:**
- The agent's own word on whether the tests pass was right in 139 of 176 checked runs. It said "pass" wrongly 3 times and was too cautious 34 times. That is why the tool runs the tests itself.
- "Tests pass" is not the whole story either. The Browserless fix passed every check and still broke one case, which the agent had mentioned in its notes. The tool now prints those notes next to the result ([details](pilot/us-browserless-claude-code/REVIEW.md)).
- The same happened on Theta Health: the fix passed every test but misread some new values. Comparing old and new results over 17,424 inputs showed it, and it was corrected by hand. The agent is now told to make that comparison itself ([details](pilot/us-mirobody-leading-point-claude-code/REVIEW.md)).
- On 10 bugs that dask had already fixed, the agent solved 3, scored by dask's own tests ([details](pilot/dask-replay-10-claude-code/RESULTS.md)).
- Finding work that is free to take is harder than writing the fix: only 66 of 2,753 recent issues were ([details](pilot/scout-2026-12-08/RESULTS.md)).

Every run is on the [dashboard](dashboard/index.html) (download it and open it in a browser). Each folder in [`pilot/`](pilot) holds one run's code change and results, most with a written review.

## How it works

1. **Describe the task** in a small file: which repo, what to do, and how to run its tests. The tool first checks that the repo accepts outside pull requests and that its tests can start.
2. **The agent works on a private copy.** It is told which lint, format, type and spelling checks the project has. It can edit and test, but it is blocked from pushing code or opening pull requests.
3. **The tool runs the project's tests itself** and ignores failures that were there before.
4. **It asks for proof.** A new test must fail on the old code and pass on the new code.
5. **It looks for duplicates**, in case someone already has a fix open.
6. **A person reviews the change** and decides whether to submit it.

## Try it

You need [uv](https://docs.astral.sh/uv/) and a logged-in [Claude Code](https://claude.com/claude-code).

```bash
uv sync
uv run pytest    # 169 tests, no network needed

# Preview the instructions the agent would get
uv run patch-and-prove run tasks/dask-distributed.yaml --agent claude-code --dry-run

# Run it, with the agent's internet access turned off
uv run patch-and-prove run tasks/dask-distributed.yaml --agent claude-code --sandbox \
  --workdir ../pilot-work --log results/dask.jsonl --budget-usd 2

# Build the dashboard
uv run patch-and-prove dashboard
```

`uv run patch-and-prove --help` lists every command. The old `devin-dispatch` command still works.

**Check any pull request, whoever wrote it:** `patch-and-prove prove-pr` passes only if the change comes with a test that fails without it. It also runs as a [GitHub Action](examples/proof-check.yml).

## Which agents it supports

- **Claude Code:** used for almost every run here.
- **Gemini:** works, with one run so far.
- **Devin:** built and tested against a fake Devin server, not yet run live.

## More

- [Pilot playbook](docs/pilot-playbook.md): how I'd run an AI-engineer trial at a company
- [Onboarding a Gulf enterprise](docs/enterprise-onboarding-gulf.md): a 90-day plan
