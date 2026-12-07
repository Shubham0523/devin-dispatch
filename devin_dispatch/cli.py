"""Command line: run, report, check, mock-server."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import typer
import yaml

from .backends import ClaudeCodeBackend, DevinBackend
from .client import DEFAULT_BASE_URL, DevinClient
from .report import load_results, summarise, to_markdown
from .runner import run_all
from .tasks import AGENT_NAMES, load_tasks

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.command()
def run(
    tasks_file: Path = typer.Argument(..., help="YAML file with a `tasks:` list"),
    agent: str = typer.Option("devin", help="devin | claude-code"),
    log: Path = typer.Option(Path("results/results.jsonl"), help="JSONL results log (re-runs skip finished tasks)"),
    only: list[str] = typer.Option([], help="Run only these task ids"),
    concurrency: int = typer.Option(None, help="Default: 3 for devin, 1 for claude-code"),
    poll_seconds: float = typer.Option(30.0, help="devin only"),
    timeout_minutes: float = typer.Option(None, help="Default: 180 for devin, 45 for claude-code"),
    base_url: str = typer.Option(os.environ.get("DEVIN_BASE_URL", DEFAULT_BASE_URL), help="devin only"),
    workdir: Path = typer.Option(None, help="claude-code only: where repos and worktrees live"),
    budget_usd: float = typer.Option(2.0, help="claude-code only: spend cap per task"),
    model: str = typer.Option(None, help="claude-code only"),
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
            raise typer.BadParameter("--workdir is required for claude-code")
        setup = (yaml.safe_load(tasks_file.read_text()) or {}).get("setup", [])
        backend = ClaudeCodeBackend(workdir, log.parent / "diffs", budget_usd=budget_usd,
                                    timeout_seconds=(timeout_minutes or 45) * 60, setup=setup, model=model)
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


@app.command("mock-server")
def mock_server(port: int = 8765) -> None:
    """Serve the fake Devin API locally. Point runs at it with --base-url http://127.0.0.1:8765."""
    from .mock_server import serve

    serve(port)


if __name__ == "__main__":
    app()
