"""Summarise a results log into the numbers a customer cares about, one table per agent."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

# What counts as a usable result for each agent: Devin opens PRs itself; local agents leave a reviewed-ready branch.
# In scored replay logs, `resolved` (the project's own tests pass) replaces the agent's self-assessment.
SUCCESS = {"devin": {"pr_opened", "resolved"}, "claude-code": {"changes_ready", "resolved"}, "gemini": {"changes_ready", "resolved"}}
UNITS = {"devin": "ACU", "claude-code": "USD", "gemini": "USD"}


def load_results(log_path: str | Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in Path(log_path).read_text().splitlines() if line.strip()]


def _agent(r: dict[str, Any]) -> str:
    return r.get("agent", "devin")  # logs written before backends existed are Devin runs


def _cost(r: dict[str, Any]) -> float:
    return r.get("cost", r.get("acus_consumed")) or 0


def _stats(rows: list[dict[str, Any]], agent: str) -> dict[str, Any]:
    ok = sum(1 for r in rows if r["outcome"] in SUCCESS.get(agent, set()))
    merged = sum(1 for r in rows for pr in r.get("pull_requests", []) if pr.get("pr_state") == "merged")
    cost = sum(_cost(r) for r in rows)
    unknown = sum(1 for r in rows if r.get("cost", 0) is None)
    return {
        "cost_unknown": unknown,
        "tasks": len(rows),
        "success": ok,
        "success_rate": round(ok / len(rows), 2) if rows else 0.0,
        "merged": merged,
        "cost": round(cost, 4),
        "cost_per_success": round(cost / ok, 4) if ok else None,
    }


def summarise(results: list[dict[str, Any]]) -> dict[str, Any]:
    by_agent: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in results:
        by_agent[_agent(r)].append(r)
    out = {}
    for agent, rows in sorted(by_agent.items()):
        by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in rows:
            by_type[r["task_type"]].append(r)
        out[agent] = {
            "unit": UNITS.get(agent, "?"),
            "overall": _stats(rows, agent),
            "by_type": {t: _stats(v, agent) for t, v in sorted(by_type.items())},
            "outcomes": dict(Counter(r["outcome"] for r in rows)),
        }
    return out


def to_markdown(summary: dict[str, Any]) -> str:
    lines = ["# Agent pilot results", ""]
    for agent, s in summary.items():
        o, unit = s["overall"], s["unit"]
        success_def = " / ".join(sorted(SUCCESS.get(agent, {"?"})))
        lines += [
            f"## {agent}",
            "",
            f"**{o['tasks']} tasks, {o['success']} successful ({o['success_rate']:.0%}), {o['merged']} merged, "
            f"{o['cost']} {unit} total" + (f", {o['cost_per_success']} {unit} per success**" if o["cost_per_success"] else "**")
            + (f" ({o['cost_unknown']} runs killed at the time limit have unknown cost, not counted)" if o["cost_unknown"] else ""),
            "",
            f"Success means `{success_def}`.",
            "",
            f"| Task type | Tasks | Success | Rate | Merged | Cost ({unit}) | Cost per success |",
            "|---|---|---|---|---|---|---|",
        ]
        for t, st in s["by_type"].items():
            per = st["cost_per_success"] if st["cost_per_success"] is not None else "-"
            lines.append(f"| {t} | {st['tasks']} | {st['success']} | {st['success_rate']:.0%} | {st['merged']} | {st['cost']} | {per} |")
        lines += ["", "Outcomes: " + ", ".join(f"{k} {v}" for k, v in sorted(s["outcomes"].items())), ""]
    return "\n".join(lines)
