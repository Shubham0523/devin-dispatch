# devin-dispatch

Run a backlog of real engineering tasks through an AI software engineer, track every session, and report what worked: success rate and cost per result, by task type.

It's built for the question a customer asks after an AI-engineer pilot: *which kinds of work should we hand to the agent, what does it cost, and can it work inside our rules?*

Two backends, one backlog and one report:

| Agent | How it runs | Cost unit |
|---|---|---|
| `devin` | Devin cloud sessions through the v3 API | ACU |
| `claude-code` | Claude Code headless (`claude -p`) in an isolated local git worktree | USD |
| `gemini` | Gemini via Google's Antigravity CLI (`agy -p`), same worktree flow | tokens (no per-run USD) |

## Docs

- **[Pilot playbook](docs/pilot-playbook.md):** how I'd run an AI-engineer pilot at a customer, and why each part of this tool exists.
- **[Onboarding a Gulf enterprise](docs/enterprise-onboarding-gulf.md):** a 90-day plan covering stakeholders, security and data residency questions, rollout and ROI.

## How it works

```
tasks/*.yaml ─> check (issue still free?) ─> prompt builder ─> backend ─> results.jsonl ─> report.md
                                             scope, done-means,  devin: v3 session, ACU cap
                                             customer rules      claude-code: worktree + venv,
                                             (task file rules:)   USD cap, no push, diff saved
```

- **Scoped prompts.** Each prompt has the repo, the issue, acceptance criteria, standard working rules, and the customer's or project's own rules written once in the task file (`{agent_name}` is filled in per agent).
- **Scouting.** `devin-dispatch scout owner/repo ...` lists open issues filed by the project's own team that have no PR, no assignee and no claim in the issue or its comments ("I'd like to work on this", "happy to send a PR"), and skips issues marked as not open for contribution. It also prints why every other issue was skipped.
- **Backlog check.** `devin-dispatch check` confirms each issue is open, unassigned and has no linked PR before anything is dispatched.
- **Least privilege for local agents.** The agent may read, edit, run tests and commit, and is denied `git push`, `gh`, `curl` and web access. Work stays on a local `agent/<task-id>` branch. The diff is saved for human review, and a human decides whether to open a PR.
- **Network sandbox (opt-in).** With `--sandbox`, the agent's shell runs in Claude Code's OS sandbox with no network, apart from any `--allow-domain` entries. `--allow-local` also lets test suites bind localhost ports (confirmed live: local bind works, example.com stays blocked). The sandbox can't fall back to running unsandboxed. Without it, denying `curl` doesn't stop code the agent runs from reaching the internet: a pilot run reached ElevenLabs that way. A live probe with `--sandbox` was blocked (`deny network-outbound example.com:443`).
- **Environments outside the diff.** Per-task setup (for example a venv) lives outside the worktree. Files that setup creates or rewrites inside it (egg-info, a lockfile) are kept out of the agent's diff and listed under `setup_modified`.
- **Structured self-report.** Every session ends with the same JSON: summary, confidence, tests passed, blockers.
- **Harness verification.** A task file can list `verify:` commands (the project's own tests). The harness runs them itself after the agent finishes, so the outcome is `verified` or `verify_failed` from exit codes, not the agent's report. `devin-dispatch verify` re-checks a finished run. Many real suites are already red (missing secrets, flaky or platform tests), so when verify fails the harness re-runs it on the original code and passes the change only if it adds no new failing test; a test that fails once but passes on a re-run is recorded as flaky, not new (pytest, vitest/jest, `node --test`, `cargo test`, `go test` and `FAIL:` scripts are parsed). Review test changes in the diff: an agent can weaken a test.
- **Fail-then-pass proof.** After a change verifies, the harness puts the original source back but keeps the agent's new tests, and records which tests now fail. A change counts as proven only if a test it added fails on the original code and passes with it. A green suite alone proves nothing.
- **Mutation check (opt-in).** `verify --mutate N` makes up to N small breaks to the lines a proven fix added: it flips a comparison, a boolean, `and`/`or`, or an off-by-one. Then it re-runs the tests. A break the tests don't catch means that part of the fix isn't pinned down. Test files, generated or minified code and lockfiles are never mutated. On the real OmO fix, the tests caught 2 of 2.
- **Proof check for any PR.** `devin-dispatch prove-pr --base origin/main --cmd "pytest -q"` checks the current branch, whoever or whatever wrote it. It passes only if the tests pass and at least one test fails on the base but passes on the branch. `--mutate N` adds the mutation check. [`action.yml`](action.yml) runs the same check as a GitHub Action, so maintainers can require proof on AI-written PRs. See [`examples/proof-check.yml`](examples/proof-check.yml).
- **Task files from CI.** `devin-dispatch init-task <clone> --repo owner/name --id yc-x-audit` writes an audit task file. It takes setup and verify commands from the repo's GitHub workflows, keeping the simplest few, and skips steps that need secrets, publish anything or need a display. With no usable workflow, it falls back to `pyproject.toml`, `package.json`, `Cargo.toml` or `go.mod`. Check the commands before you run it.
- **Self-report accuracy.** Each verified or replay-scored run records whether the agent's "tests pass" claim was correct, an overclaim or an underclaim. Across the pilots so far, Claude Code's claim was right 7 of 11 times (1 overclaim, 3 underclaims).
- **Track record.** `devin-dispatch track` rolls every pilot into one table: success, cost, claim accuracy and real upstream merges. `devin-dispatch submitted` records the PR a human opened, and `track --refresh` follows it to merged or closed. The output also lists every PR with its state and proof, plus a head-to-head table for tasks that more than one agent ran.
- **Duplicate check.** The agent works offline, so it can't know a bug is already fixed upstream. `devin-dispatch dupes --log <run> --workdir <dir>` takes the files and functions the change edits, then searches the repo's open PRs and issues for them. A PR that edits the same file is flagged as a likely duplicate. On its first live run it found that Skyvern's `encode_url` fix already had an open PR. It also follows each matching issue to the PRs that reference it. And because 3 of the first 7 YC bug hunts found a bug that already had an open PR, `run` now gives an audit agent the repo's open PR and issue titles up front so it skips known bugs (`--no-known` turns this off).
- **Dashboard.** `devin-dispatch dashboard` writes [`dashboard/index.html`](dashboard/index.html), a single web page of the whole track record with no server or build step. It shows totals, every PR with its state, and every run with its proof, mutation score, self-report and cost, plus search and filters. `--serve` opens it on localhost.
- **Outcome labels.** `changes_ready`, `changes_untested`, `needs_human`, `no_changes`, `budget_exceeded`, `timeout`, `setup_failed` (Claude Code); `pr_opened`, `needs_human`, `finished_no_pr`, `billing_limit`, `stalled` (Devin); `error` and `dispatch_failed` (both).
- **Safe to re-run.** Results go to an append-only JSONL log, and finished tasks are skipped. Reports never add ACUs and dollars together.
- **Gemini guardrails.** The `gemini` backend runs Antigravity (`agy`), the Gemini CLI's replacement for personal Google accounts. Its tool approval is all-or-nothing, so the backend adds its own: a `gh` that always fails, `GH_TOKEN` removed, and a dead push URL on the clone. It has no dollar cap, so the timeout is the cap. `agy --sandbox` does not cut network: a `curl` probe got through.
- **Tests.** 103 tests, with no network: a fake Devin API, a fake `claude` binary, a fake `agy` binary, and local git repos.

## Usage

```bash
uv sync && uv run pytest

# Which issues are worth dispatching? (team-filed, no PR, unclaimed)
uv run devin-dispatch scout dask/distributed sunpy/sunpy --since 2026-09-01

# Is the backlog still free?
uv run devin-dispatch check tasks/dask-distributed.yaml

# Preview prompts for either agent
uv run devin-dispatch run tasks/dask-distributed.yaml --agent claude-code --dry-run

# Claude Code, local (needs `claude` logged in); --sandbox cuts the agent's network off
uv run devin-dispatch run tasks/dask-distributed.yaml --agent claude-code --sandbox \
  --workdir ../pilot-work --log pilot/dask-claude-code/results.jsonl --budget-usd 2

# Gemini via Antigravity, local (needs `agy` signed in)
uv run devin-dispatch run tasks/dask-distributed.yaml --agent gemini \
  --workdir ../pilot-work --log pilot/dask-gemini/results.jsonl

# Devin, cloud (needs a Devin service user key)
export DEVIN_API_KEY=cog_...  DEVIN_ORG_ID=org-...
uv run devin-dispatch run tasks/dask-distributed.yaml --agent devin --log pilot/dask-devin/results.jsonl

uv run devin-dispatch report --log pilot/dask-claude-code/results.jsonl

# Track record across every pilot (add --refresh to update PR states from GitHub)
uv run devin-dispatch track

# Test the Devin path without credits
uv run devin-dispatch mock-server &
DEVIN_API_KEY=mock DEVIN_ORG_ID=org-demo uv run devin-dispatch run examples/tasks.example.yaml \
  --base-url http://127.0.0.1:8765 --poll-seconds 0.2
```

## Historical replay (SWE-bench style)

Before an agent touches a customer's open backlog, replay bugs the customer **already fixed**. The agent gets the pre-fix code with no git history, plus the issue text. It is then scored with the tests that shipped with the real fix. You get pass/fail evidence on the customer's own code, and nothing goes upstream.

```bash
# Find merged bug-fix PRs with tests, and keep the ones whose tests fail before the fix and pass after
uv run devin-dispatch replay build --repo dask/distributed --since 2024-06-01 --want 10 \
  --workdir ../pilot-work --out tasks/dask-replay.yaml

# Run any agent on them, then score with the project's own tests
uv run devin-dispatch run tasks/dask-replay.yaml --agent claude-code --workdir ../pilot-work \
  --log pilot/dask-replay-claude-code/results.jsonl --timeout-minutes 50
uv run devin-dispatch replay score tasks/dask-replay.yaml --log pilot/dask-replay-claude-code/results.jsonl --workdir ../pilot-work
uv run devin-dispatch report --log pilot/dask-replay-claude-code/scored.jsonl
```

## Pilot target: dask/distributed

[`tasks/dask-distributed.yaml`](tasks/dask-distributed.yaml) holds 6 open issues with no assignee and no linked PR: 4 bugfixes and 2 features in a production distributed-computing library.

The backlog was re-scoped once. The first list of 9 "good first issue" tickets turned out to be 8/9 already claimed when re-checked, so it was replaced rather than duplicating other contributors' work.

dask's AI policy allows agents to open draft PRs only, labelled as AI-written, and requires a human to review and rewrite them. Those rules are in the task file, and no PR is opened without that human review.

## Task and pilot naming

Task files are named `<campaign>-<project>-<kind>.yaml`. For example, `funded-luminal-audit.yaml` is an audit of Luminal, run as part of the funded-startups campaign. Each pilot folder adds the agent's name: `pilot/funded-luminal-audit-claude-code/`.

The project's name is always in the file name. The prefix records **why** that repo was picked, so you can compare results by campaign as well as by company:

| Prefix | Why the repo was picked |
|---|---|
| `yc-` | Open-source repos of Y Combinator companies |
| `funded-` | Startups that announced a new funding round shortly before the run |
| `fde-` | Companies with forward-deployed / applied-AI roles: SDK fixes and customer-style demos |
| `deriv-` | Deriv's own repos (internal tools and the Forge agent) |
| `gsoc-` | Google Summer of Code organisations |
| `dask-` | The first pilot and the historical-replay benchmark |

The last part says what kind of run it was:
- `-audit` means no open issue was picked. The agent searched for a bug it could prove with a failing test.
- A number, as in `yc-reflex-8189`, is the GitHub issue that was fixed.
- `-demo` is a greenfield build.
- `-replay` re-runs bugs that were already fixed, and scores the agent against the project's real tests.

The same company can show up under two prefixes. Exa is one example. `fde-exa` was an SDK fix made while preparing for FDE roles. `funded-exa-js-audit` came later, after Exa's December 2026 funding round.

## Status

- Devin backend: built, tested against the mock API. Live runs need credits.
- Claude Code backend: built and tested. The dask environment setup is verified (dask installs and its cluster-dump tests pass).
- Historical replay: built and run. **Latest result: Claude Code resolved 3 of 10 real dask/distributed bugs, scored by dask's own tests.** That's $5.34 API-equivalent in total: $1.78 per resolved bug, or $0.53 per attempt. In 6 of the 7 failures, the hidden test checked a detail the issue never stated, such as an exact message or an argument name. See [`pilot/dask-replay-10-claude-code/RESULTS.md`](pilot/dask-replay-10-claude-code/RESULTS.md).
- Live runs on open issues, all by Claude Code (each has a human review in `pilot/`):
  - [Reflex #7013](pilot/yc-reflex-claude-code/REVIEW.md): became [reflex-dev/reflex#8175](https://github.com/reflex-dev/reflex/pull/8175), **merged Dec 14, 2026**.
  - [Prior Labs #54](pilot/fde-prior-labs-claude-code/REVIEW.md): became [PriorLabs/tabpfn-extensions#428](https://github.com/PriorLabs/tabpfn-extensions/pull/428).
  - [AssemblyAI SDK #331](pilot/fde-assemblyai-claude-code/REVIEW.md), [TARDIS #3747](pilot/gsoc-tardis-claude-code/REVIEW.md) and [Airbyte CDK #1256](pilot/yc-airbyte-claude-code/REVIEW.md): reviewed, not submitted.
  - [Deriv shared-actions #223](pilot/deriv-shared-actions-claude-code/REVIEW.md), a bug in Deriv's own Forge agent: **first head-to-head.** Claude Code and Gemini wrote the same one-line fix; both verified by Deriv's tests, and both agents' "tests pass" claims held. Gemini's tests were stronger. Not submitted yet.
  - **Deriv bug hunt (audit mode):** no open issues, so agents hunted for bugs they could prove with a failing test. 4 of 4 hunts found one, each verified by the repo's own suite and checked by a human against the original code: [Forge review replies in non-Latin scripts ignored](pilot/deriv-forge-bare-ack-claude-code/REVIEW.md), [Trading CLI rejects BOM-encoded config, blocking real-account trades](pilot/deriv-trading-cli-audit-claude-code/REVIEW.md), [Organelle false "restructure" rows after a nested rename](pilot/deriv-organelle-audit-claude-code/REVIEW.md), [ako `.env` quoted value + comment misread](pilot/deriv-ako-audit-claude-code/REVIEW.md). About $1.10 each. Not submitted.
  - Plus one greenfield customer demo: a [bilingual LiveKit clinic agent](https://github.com/Shubham0523/livekit-clinic-agent) ([review](pilot/fde-livekit-demo-claude-code/REVIEW.md)).
- Scouting: across 56 YC and GSoC repos, only 66 of 2,753 issues filed since September (2.4%) were team-filed, free and unclaimed. See [`pilot/scout-2026-12-08/RESULTS.md`](pilot/scout-2026-12-08/RESULTS.md). Finding real, wanted work is the bottleneck, not writing the fix.
