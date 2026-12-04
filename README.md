# devin-dispatch

Run a backlog of real engineering tasks through [Devin](https://devin.ai), track every session, and report what worked: PR rate, ACU cost per PR, and where sessions got stuck, by task type.

It's built for the question a customer asks after a Devin pilot: *which kinds of work should we hand to Devin, and what does it cost?*

## How it works

```
tasks/*.yaml ──> prompt builder ──> Devin v3 API ──> poll until done ──> results.jsonl ──> report.md
                 (scope, "done means",              (create session,      (one line per task,
                  working rules, repo policy)        structured self-      re-runs skip finished
                                                     report schema)        tasks)
```

- **Scoped prompts.** Each task gets the repo, the issue, acceptance criteria, standard working rules, and any repo-specific policy (for example an open-source project's AI contribution rules).
- **Structured self-report.** Every session is asked for the same JSON at the end: summary, confidence, whether tests passed, blockers.
- **Outcome labels.** `pr_opened`, `needs_human`, `finished_no_pr`, `error`, `billing_limit`, `stalled`, `dispatch_failed`.
- **Safe to re-run.** Results go to an append-only JSONL log; finished tasks are skipped, and one failed task never stops the batch.
- **Retries** with backoff on 429 and 5xx.
- **Mock API** for testing the whole pipeline without credits. It never pretends to be Devin output: its URLs point at `example.invalid`.

## Usage

```bash
uv sync
uv run pytest                                   # 14 tests

# Preview the prompts Devin would get
uv run devin-dispatch run tasks/dask-distributed.yaml --dry-run

# Full pipeline against the local mock
uv run devin-dispatch mock-server &
DEVIN_API_KEY=mock DEVIN_ORG_ID=org-demo uv run devin-dispatch run examples/tasks.example.yaml \
  --base-url http://127.0.0.1:8765 --poll-seconds 0.2
uv run devin-dispatch report

# Live run (needs a Devin service user key with session permissions)
export DEVIN_API_KEY=cog_...  DEVIN_ORG_ID=org-...
uv run devin-dispatch run tasks/dask-distributed.yaml --concurrency 2
uv run devin-dispatch report --out results/report.md
```

## Pilot target: dask/distributed

[`tasks/dask-distributed.yaml`](tasks/dask-distributed.yaml) holds 9 open "good first issue" tickets: features, bugfixes and docs in a production distributed-systems codebase.

dask has an explicit AI contribution policy: agents may open **draft** PRs only, clearly marked as AI-written, and the human contributor must review, understand and rewrite everything before marking a PR ready. Those rules are injected into every prompt, and the human review step is part of the pilot. That is the same pattern as an enterprise rollout, where Devin works inside the customer's own governance rules.

## Status

- Pipeline built and tested against the mock API.
- Live Devin results: **not run yet.** This section will hold the real numbers once the pilot runs.
