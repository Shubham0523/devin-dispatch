# Running an AI-engineer pilot on a customer's codebase

This is the method behind devin-dispatch, written the way I'd run it with a customer in their first two weeks. The tool is agent-neutral: today's runs use Claude Code because I don't have Devin credits, and the same backlog runs on Devin with `--agent devin`.

## The question a pilot has to answer

An engineering leader isn't asking "is the agent smart?" They're asking:

1. **Which of our tasks can we hand off**, and which still need an engineer?
2. **What does a useful result cost**, compared with an engineer's time?
3. **Can it work inside our rules**: our CI, our review process, our security boundaries?
4. **What has to be true for our team to actually use it** after the pilot ends?

Everything below exists to answer those four with numbers instead of a demo.

## 1. Build the backlog from real work, then triage it

- Pull candidates from the customer's real tracker, not invented tasks. A pilot on toy tasks proves nothing.
- Mix task types on purpose: migrations, test coverage, bugfixes, small features, docs, dependency and vulnerability upgrades. The output is a per-type answer, so each type needs a few samples.
- **Re-check the backlog right before dispatch.** In this pilot, the first backlog of 9 dask "good first issue" tickets was 8/9 already claimed by someone else's PR when re-checked two days later. Dispatching anyway would have wasted maintainer time and burned credits on duplicate work. `devin-dispatch check` now does this automatically: open, unassigned, no linked PR.
- Write each task with a **definition of done** ("a regression test fails before and passes after"). Agents and engineers both do better against explicit acceptance criteria, and it makes success measurable.

## 2. Encode the customer's rules once, not per prompt

Every organisation has rules: how PRs are opened, who may comment where, which tests to run, what must never leave the network. In devin-dispatch these live in the task file's `rules:` and are injected into every prompt.

dask is a good stand-in for an enterprise because it has a written AI policy: agents may open **draft** PRs only, labelled as AI-written, and a human must review and rewrite them before they're marked ready. That maps directly to enterprise controls: change approval, separation of duties, attribution.

With Devin, the durable home for these rules is **Knowledge** (repo conventions, recurring gotchas) and **Playbooks** (repeatable procedures such as "upgrade a dependency"). The pilot's job is to discover what belongs there.

## 3. Give the agent a working environment and the right permissions

- **Environment first.** Most "the agent failed" outcomes are really "the agent couldn't build the project". dask develops with pixi. The harness creates an equivalent per-task virtual environment *outside* the worktree, so environment files never leak into the diff. It was verified by installing dask and running its cluster-dump tests before any agent ran. Devin's equivalent is setting up the repo once in its machine snapshot so every session starts ready.
- **Least privilege.** The local agent may read, edit, run tests and commit. It's explicitly denied `git push`, `gh`, `curl`, and web access. Work stays on a local branch until a human reviews it. That's the same separation a bank's change-management process expects.
- **Spending caps per task** (`max_budget_usd` here, `max_acu_limit` on Devin), so a stuck session can't burn the budget.

## 4. Measure outcomes, not vibes

Every run is one line in an append-only JSONL log, and every session ends with the same structured self-report: summary, confidence, tests passed, blockers.

| Outcome | Meaning | What it tells the customer |
|---|---|---|
| `pr_opened` / `changes_ready` | Work done and tests pass | Hand this task type off |
| `changes_untested` | Diff exists, but tests weren't shown passing | Needs a better environment or tighter acceptance criteria |
| `needs_human` | Agent stopped and asked | Task under-specified; fix the ticket, not the agent |
| `no_changes` / `finished_no_pr` | Nothing produced | Wrong task type for the agent, or bad scoping |
| `budget_exceeded`, `timeout` | Ran out of money or time | Task too big; split it |
| `setup_failed` | Environment broken | Fix once, and every later session benefits |

The report gives **success rate and cost per success by task type**, kept separate per agent (ACUs and dollars are never added together). That table is the basis for the rollout decision.

## 5. A human reviews everything, and the review is data

For each `changes_ready` branch, an engineer reviews the diff, understands it, rewrites the PR text in their own words, and decides whether to submit. Track how many changes survive review unchanged, need edits, or get thrown away. That's the honest quality number, and in practice it predicts adoption better than the raw success rate.

## 6. From pilot to adoption

- **Start where the data says.** Roll out the task types with high success and low review effort first, usually tests, upgrades and migrations, and leave ambiguous features for later.
- **Meet engineers where they work.** For Devin, that's Slack, Linear or Jira and GitHub. The fastest adoption comes from tickets that go to the agent automatically by label or playbook, not from asking people to open a new tool.
- **Name champions** in each team, and review the metrics weekly with them.
- **Feed it back.** Failure patterns become Knowledge and Playbooks. Product gaps go back to the vendor's product team with concrete examples from the logs.

## What Devin adds over a local agent

A local agent proves the method on one laptop. Devin adds what makes it work across an organisation:
- cloud sessions in parallel, each with its own machine;
- persistent Knowledge and Playbooks;
- session history the team can watch and take over;
- Slack, Jira and Linear integrations;
- for enterprises, SSO, RBAC and dedicated deployment options.

The harness's `--agent devin` path uses the v3 API directly (sessions, tags, ACU caps, structured output), so the same backlog and report work unchanged once credits are available.
