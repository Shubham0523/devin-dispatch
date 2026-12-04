"""Dispatch tasks to Devin, wait for each, and append one result line per task to a JSONL log."""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .client import DevinClient
from .tasks import REPORT_SCHEMA, Task

BILLING_DETAILS = {
    "usage_limit_exceeded", "out_of_credits", "out_of_quota", "no_quota_allocation", "payment_declined",
    "org_usage_limit_exceeded", "user_usage_limit_exceeded", "total_session_limit_exceeded", "contract_expired",
}


def classify(session: dict[str, Any]) -> str:
    """Turn a final session state into one outcome label for reporting."""
    detail = session.get("status_detail")
    if detail in BILLING_DETAILS:
        return "billing_limit"
    if session.get("status") == "error" or detail == "error":
        return "error"
    if session.get("pull_requests"):
        return "pr_opened"
    if detail in {"waiting_for_user", "waiting_for_approval"}:
        return "needs_human"
    if detail == "finished":
        return "finished_no_pr"
    return "stalled"


def already_done(log_path: Path) -> set[str]:
    if not log_path.exists():
        return set()
    return {json.loads(line)["task_id"] for line in log_path.read_text().splitlines() if line.strip()}


def run_task(client: DevinClient, task: Task, poll_seconds: float, timeout_seconds: float) -> dict[str, Any]:
    started = time.monotonic()
    created = client.create_session(
        task.to_prompt(),
        title=f"[{task.type}] {task.title}",
        tags=["devin-dispatch", f"type:{task.type}", f"task:{task.id}"],
        repos=[task.repo],
        max_acu_limit=task.max_acu_limit,
        structured_output_schema=REPORT_SCHEMA,
    )
    final = client.wait(created["session_id"], poll_seconds=poll_seconds, timeout_seconds=timeout_seconds)
    return {
        "task_id": task.id,
        "task_type": task.type,
        "repo": task.repo,
        "title": task.title,
        "session_id": created["session_id"],
        "session_url": created.get("url"),
        "outcome": classify(final),
        "status": final.get("status"),
        "status_detail": final.get("status_detail"),
        "acus_consumed": final.get("acus_consumed", 0),
        "pull_requests": final.get("pull_requests", []),
        "self_report": final.get("structured_output"),
        "wall_seconds": round(time.monotonic() - started, 1),
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }


def run_all(
    client: DevinClient,
    tasks: list[Task],
    log_path: str | Path,
    *,
    concurrency: int = 3,
    poll_seconds: float = 30,
    timeout_seconds: float = 3 * 3600,
    on_result: Callable[[dict[str, Any]], None] | None = None,
) -> list[dict[str, Any]]:
    """Run every task not already in the log. Safe to re-run after a crash: finished tasks are skipped."""
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    pending = [t for t in tasks if t.id not in already_done(log_path)]
    results: list[dict[str, Any]] = []

    def work(task: Task) -> dict[str, Any]:
        try:
            return run_task(client, task, poll_seconds, timeout_seconds)
        except Exception as exc:  # one failed task must not stop the batch
            return {"task_id": task.id, "task_type": task.type, "repo": task.repo, "title": task.title,
                    "outcome": "dispatch_failed", "error": str(exc), "acus_consumed": 0, "pull_requests": [],
                    "finished_at": datetime.now(timezone.utc).isoformat()}

    with ThreadPoolExecutor(max_workers=concurrency) as pool, log_path.open("a") as log:
        for result in pool.map(work, pending):
            log.write(json.dumps(result) + "\n")
            log.flush()
            results.append(result)
            if on_result:
                on_result(result)
    return results
