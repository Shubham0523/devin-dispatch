"""Summarise a results log into the numbers a customer cares about."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def load_results(log_path: str | Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in Path(log_path).read_text().splitlines() if line.strip()]


def summarise(results: list[dict[str, Any]]) -> dict[str, Any]:
    by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in results:
        by_type[r["task_type"]].append(r)

    def stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
        prs = sum(1 for r in rows if r["outcome"] == "pr_opened")
        merged = sum(1 for r in rows for pr in r.get("pull_requests", []) if pr.get("pr_state") == "merged")
        acus = sum(r.get("acus_consumed") or 0 for r in rows)
        return {
            "tasks": len(rows),
            "pr_opened": prs,
            "pr_rate": round(prs / len(rows), 2) if rows else 0.0,
            "merged": merged,
            "acus": round(acus, 2),
            "acus_per_pr": round(acus / prs, 2) if prs else None,
        }

    return {
        "overall": stats(results),
        "by_type": {t: stats(rows) for t, rows in sorted(by_type.items())},
        "outcomes": dict(Counter(r["outcome"] for r in results)),
    }


def to_markdown(summary: dict[str, Any]) -> str:
    o = summary["overall"]
    lines = [
        "# Devin pilot results",
        "",
        f"**{o['tasks']} tasks, {o['pr_opened']} PRs opened ({o['pr_rate']:.0%}), {o['merged']} merged, "
        f"{o['acus']} ACUs used" + (f", {o['acus_per_pr']} ACUs per PR**" if o["acus_per_pr"] else "**"),
        "",
        "| Task type | Tasks | PRs opened | PR rate | Merged | ACUs | ACUs per PR |",
        "|---|---|---|---|---|---|---|",
    ]
    for t, s in summary["by_type"].items():
        per_pr = s["acus_per_pr"] if s["acus_per_pr"] is not None else "-"
        lines.append(f"| {t} | {s['tasks']} | {s['pr_opened']} | {s['pr_rate']:.0%} | {s['merged']} | {s['acus']} | {per_pr} |")
    lines += ["", "## Outcomes", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(summary["outcomes"].items())]
    return "\n".join(lines) + "\n"
