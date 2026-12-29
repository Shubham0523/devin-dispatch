"""Run tasks through a backend and append one result line per task to a JSONL log."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .backends import Backend, DevinBackend, base_result, classify_devin as classify  # noqa: F401  (re-export)
from .client import DevinClient
from .tasks import Task


def already_done(log_path: Path) -> set[str]:
    """Tasks that have a result. One that only ran into a usage or billing limit does not, so it can run again."""
    if not log_path.exists():
        return set()
    rows = [json.loads(line) for line in log_path.read_text().splitlines() if line.strip()]
    return {r["task_id"] for r in rows if r.get("outcome") != "billing_limit"}


def run_all(
    backend: Backend | DevinClient,
    tasks: list[Task],
    log_path: str | Path,
    *,
    concurrency: int = 3,
    poll_seconds: float = 30,
    timeout_seconds: float = 3 * 3600,
    on_result: Callable[[dict[str, Any]], None] | None = None,
) -> list[dict[str, Any]]:
    """Run every task not already in the log. Safe to re-run after a crash: finished tasks are skipped."""
    if isinstance(backend, DevinClient):
        backend = DevinBackend(backend, poll_seconds=poll_seconds, timeout_seconds=timeout_seconds)
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    pending = [t for t in tasks if t.id not in already_done(log_path)]
    results: list[dict[str, Any]] = []

    def work(task: Task) -> dict[str, Any]:
        try:
            return backend.run(task)
        except Exception as exc:  # one failed task must not stop the batch
            return {**base_result(task, backend.name), "outcome": "dispatch_failed", "error": str(exc),
                    "cost": 0, "pull_requests": [], "finished_at": datetime.now(timezone.utc).isoformat()}

    with ThreadPoolExecutor(max_workers=concurrency) as pool, log_path.open("a") as log:
        for result in pool.map(work, pending):
            log.write(json.dumps(result) + "\n")
            log.flush()
            results.append(result)
            if on_result:
                on_result(result)
    return results
