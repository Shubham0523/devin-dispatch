"""Command line: run, report, check, mock-server."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import typer
import yaml

from .backends import ClaudeCodeBackend, DevinBackend, GeminiBackend
from .client import DEFAULT_BASE_URL, DevinClient
from .report import load_results, summarise, to_markdown
from .runner import run_all
from .tasks import AGENT_NAMES, load_tasks

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.command()
def run(
    tasks_file: Path = typer.Argument(..., help="YAML file with a `tasks:` list"),
    agent: str = typer.Option("devin", help="devin | claude-code | gemini"),
    log: Path = typer.Option(Path("results/results.jsonl"), help="JSONL results log (re-runs skip finished tasks)"),
    only: list[str] = typer.Option([], help="Run only these task ids"),
    concurrency: int = typer.Option(None, help="Default: 3 for devin, 1 for local agents"),
    poll_seconds: float = typer.Option(30.0, help="devin only"),
    timeout_minutes: float = typer.Option(None, help="Default: 180 for devin, 45 for local agents"),
    base_url: str = typer.Option(os.environ.get("DEVIN_BASE_URL", DEFAULT_BASE_URL), help="devin only"),
    workdir: Path = typer.Option(None, help="local agents: where repos and worktrees live"),
    budget_usd: float = typer.Option(2.0, help="claude-code only: spend cap per task"),
    model: str = typer.Option(None, help="claude-code only"),
    sandbox: bool = typer.Option(False, help="claude-code: Bash in an OS sandbox, no network. gemini: agy --sandbox (terminal limits, network not cut)"),
    allow_domain: list[str] = typer.Option([], help="claude-code only, with --sandbox: a domain the agent may reach"),
    dry_run: bool = typer.Option(False, help="Print the prompts and exit without running anything"),
) -> None:
    if agent not in AGENT_NAMES:
        raise typer.BadParameter(f"--agent must be one of {sorted(AGENT_NAMES)}")
    tasks = load_tasks(tasks_file)
    if only:
        tasks = [t for t in tasks if t.id in set(only)]
    if dry_run:
        for t in tasks:
            typer.echo(f"===== {t.id} =====\n{t.to_prompt(agent=agent)}\n")
        return

    if agent == "devin":
        api_key, org_id = os.environ.get("DEVIN_API_KEY"), os.environ.get("DEVIN_ORG_ID")
        if not api_key or not org_id:
            raise typer.BadParameter("set DEVIN_API_KEY and DEVIN_ORG_ID in the environment")
        client = DevinClient(api_key, org_id, base_url=base_url)
        backend = DevinBackend(client, poll_seconds=poll_seconds, timeout_seconds=(timeout_minutes or 180) * 60)
        concurrency = concurrency or 3
    else:
        if not workdir:
            raise typer.BadParameter(f"--workdir is required for {agent}")
        setup = (yaml.safe_load(tasks_file.read_text()) or {}).get("setup", [])
        common = dict(budget_usd=budget_usd, timeout_seconds=(timeout_minutes or 45) * 60, setup=setup, model=model)
        if agent == "gemini":
            backend = GeminiBackend(workdir, log.parent / "diffs", sandbox=sandbox, **common)
        else:
            backend = ClaudeCodeBackend(workdir, log.parent / "diffs", **common,
                                        sandbox_domains=list(allow_domain) if sandbox else None)
        concurrency = concurrency or 1

    def show(r: dict) -> None:
        typer.echo(f"{r['task_id']}: {r['outcome']} ({r.get('cost', 0)} {r.get('cost_unit', '')})")

    run_all(backend, tasks, log, concurrency=concurrency, on_result=show)


@app.command()
def report(log: Path = typer.Option(Path("results/results.jsonl")), out: Path | None = typer.Option(None)) -> None:
    md = to_markdown(summarise(load_results(log)))
    if out:
        out.write_text(md)
        typer.echo(f"wrote {out}")
    else:
        typer.echo(md)


@app.command()
def check(tasks_file: Path) -> None:
    """Show which task issues are still open and have no linked PR. Read-only; needs `gh`."""
    typer.echo("task\tissue\tstate\tassignees\tlinked PRs\tverdict")
    for t in load_tasks(tasks_file):
        if not t.issue_url:
            typer.echo(f"{t.id}\t-\t-\t-\t-\tno issue")
            continue
        r = subprocess.run(["gh", "issue", "view", t.issue_url, "--json", "state,assignees,closedByPullRequestsReferences"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            typer.echo(f"{t.id}\t{t.issue_url}\t?\t?\t?\tgh error: {r.stderr.strip()[:80]}")
            continue
        d = json.loads(r.stdout)
        prs, assignees = len(d.get("closedByPullRequestsReferences") or []), len(d.get("assignees") or [])
        free = d["state"] == "OPEN" and not prs and not assignees
        typer.echo(f"{t.id}\t{t.issue_url}\t{d['state']}\t{assignees}\t{prs}\t{'FREE' if free else 'taken'}")


@app.command()
def scout(
    repos: list[str] = typer.Argument(..., help="owner/name repos to search"),
    since: str = typer.Option("2026-01-01", help="Only issues created on or after this date"),
    max_comments: int = typer.Option(3, help="Skip issues with longer threads"),
    team_only: bool = typer.Option(True, help="Only issues filed by members/collaborators"),
) -> None:
    """Find open issues worth dispatching: team-filed, no PR, unassigned, not claimed. Read-only; needs `gh`."""
    from .scout import scout_repo

    for repo in repos:
        try:
            found, rejected = scout_repo(repo, since, max_comments, team_only)
        except (subprocess.CalledProcessError, KeyError, TypeError) as e:
            typer.echo(f"# {repo}: error {str(e)[:80]}")
            continue
        typer.echo(f"# {repo}: {len(found)} candidates; skipped {dict(sorted(rejected.items()))}")
        for c in found:
            typer.echo(f"{c.url}\t{c.created}\t{c.author}\t{c.comments}\t{','.join(c.labels)}\t{c.title[:80]}")


replay_app = typer.Typer(no_args_is_help=True, help="Historical replay: score agents on issues the project already fixed.")
app.add_typer(replay_app, name="replay")

DEFAULT_SETUP = ['uv venv --quiet --python 3.12 "$VENV"',
                 'uv pip install --quiet --python "$VENV/bin/python" -e . pytest pytest-cov pytest-timeout pytest-rerunfailures bokeh']


@replay_app.command("build")
def replay_build(
    repo: str = typer.Option(..., help="owner/name"),
    since: str = typer.Option(..., help="Only PRs merged on/after this date (YYYY-MM-DD); later = less training-data overlap"),
    want: int = typer.Option(10, help="Stop after this many validated tasks"),
    max_candidates: int = typer.Option(25),
    workdir: Path = typer.Option(..., help="Where the base clone and temporary validation worktrees live"),
    out: Path = typer.Option(..., help="Task file to write"),
) -> None:
    from .replay import build

    tasks = build(repo, since, want, workdir, DEFAULT_SETUP, out, max_candidates=max_candidates)
    typer.echo(f"wrote {len(tasks)} validated tasks to {out}")


@replay_app.command("score")
def replay_score(
    tasks_file: Path = typer.Argument(...),
    log: Path = typer.Option(..., help="results.jsonl from `run`"),
    workdir: Path = typer.Option(..., help="Same --workdir the run used"),
    out: Path = typer.Option(None, help="Default: <log dir>/scored.jsonl"),
) -> None:
    from .replay import score

    out = out or log.parent / "scored.jsonl"
    score(tasks_file, log, workdir, out)
    typer.echo(f"wrote {out}; run `devin-dispatch report --log {out}`")


@app.command("mock-server")
def mock_server(port: int = 8765) -> None:
    """Serve the fake Devin API locally. Point runs at it with --base-url http://127.0.0.1:8765."""
    from .mock_server import serve

    serve(port)


if __name__ == "__main__":
    app()
