"""Command line: `devin-dispatch run`, `devin-dispatch report`, `devin-dispatch mock-server`."""
from __future__ import annotations

import os
from pathlib import Path

import typer

from .client import DEFAULT_BASE_URL, DevinClient
from .report import load_results, summarise, to_markdown
from .runner import run_all
from .tasks import load_tasks

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.command()
def run(
    tasks_file: Path = typer.Argument(..., help="YAML file with a `tasks:` list"),
    log: Path = typer.Option(Path("results/results.jsonl"), help="JSONL results log (re-runs skip finished tasks)"),
    only: list[str] = typer.Option([], help="Run only these task ids"),
    concurrency: int = typer.Option(3),
    poll_seconds: float = typer.Option(30.0),
    timeout_minutes: float = typer.Option(180.0),
    base_url: str = typer.Option(os.environ.get("DEVIN_BASE_URL", DEFAULT_BASE_URL)),
    dry_run: bool = typer.Option(False, help="Print the prompts and exit without calling the API"),
) -> None:
    tasks = load_tasks(tasks_file)
    if only:
        tasks = [t for t in tasks if t.id in set(only)]
    if dry_run:
        for t in tasks:
            typer.echo(f"===== {t.id} =====\n{t.to_prompt()}\n")
        return
    api_key = os.environ.get("DEVIN_API_KEY")
    org_id = os.environ.get("DEVIN_ORG_ID")
    if not api_key or not org_id:
        raise typer.BadParameter("set DEVIN_API_KEY and DEVIN_ORG_ID in the environment")
    client = DevinClient(api_key, org_id, base_url=base_url)
    try:
        run_all(
            client, tasks, log,
            concurrency=concurrency, poll_seconds=poll_seconds, timeout_seconds=timeout_minutes * 60,
            on_result=lambda r: typer.echo(f"{r['task_id']}: {r['outcome']} ({r.get('acus_consumed', 0)} ACUs)"),
        )
    finally:
        client.close()


@app.command()
def report(log: Path = typer.Option(Path("results/results.jsonl")), out: Path | None = typer.Option(None)) -> None:
    md = to_markdown(summarise(load_results(log)))
    if out:
        out.write_text(md)
        typer.echo(f"wrote {out}")
    else:
        typer.echo(md)


@app.command("mock-server")
def mock_server(port: int = 8765) -> None:
    """Serve the fake Devin API locally. Point runs at it with --base-url http://127.0.0.1:8765."""
    from .mock_server import serve

    serve(port)


if __name__ == "__main__":
    app()
