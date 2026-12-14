"""Summarise a results log into the numbers a customer cares about, one table per agent."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable

# What counts as a usable result for each agent: Devin opens PRs itself; local agents leave a reviewed-ready branch.
# In scored replay logs, `resolved` (the project's own tests pass) replaces the agent's self-assessment.
# `verified` (the task's verify commands passed, run by the harness) also counts.
SUCCESS = {"devin": {"pr_opened", "resolved"}, "claude-code": {"changes_ready", "resolved", "verified"},
           "gemini": {"changes_ready", "resolved", "verified"}}
UNITS = {"devin": "ACU", "claude-code": "USD", "gemini": "USD"}


def load_results(log_path: str | Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in Path(log_path).read_text().splitlines() if line.strip()]


def _agent(r: dict[str, Any]) -> str:
    return r.get("agent", "devin")  # logs written before backends existed are Devin runs


def _cost(r: dict[str, Any]) -> float:
    return r.get("cost", r.get("acus_consumed")) or 0


def claim_of(r: dict[str, Any]) -> str | None:
    """correct / overclaim / underclaim: the agent's tests_passed against harness verification or replay scoring."""
    if r.get("claim"):
        return r["claim"]
    said = (r.get("self_report") or {}).get("tests_passed") if isinstance(r.get("self_report"), dict) else None
    if said is None or r.get("outcome") not in {"resolved", "unresolved"}:
        return None
    saw = r["outcome"] == "resolved"
    return "correct" if bool(said) == saw else ("overclaim" if said else "underclaim")


def _stats(rows: list[dict[str, Any]], agent: str) -> dict[str, Any]:
    ok = sum(1 for r in rows if r["outcome"] in SUCCESS.get(agent, set()))
    merged = sum(1 for r in rows for pr in r.get("pull_requests", []) if pr.get("pr_state") == "merged")
    cost = sum(_cost(r) for r in rows)
    unknown = sum(1 for r in rows if r.get("cost", 0) is None)
    claims = Counter(c for c in map(claim_of, rows) if c)
    proofs = [((r.get("verification") or {}).get("proof") or {}) for r in rows]
    muts = [m for r in rows if (m := (r.get("verification") or {}).get("mutation")) and m.get("mutants")]
    return {
        "submitted": sum(1 for r in rows if r.get("pull_requests")),
        "mutants": sum(m["mutants"] for m in muts),
        "mutants_killed": sum(m["killed"] for m in muts),
        "mutation_checked": len(muts),
        "proven": sum(1 for p in proofs if p.get("proven")),
        "proof_checked": sum(1 for p in proofs if p),
        "checked": sum(claims.values()),
        "claims": dict(claims),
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
            f"**{o['tasks']} tasks, {o['success']} successful ({o['success_rate']:.0%}), "
            f"{o['submitted']} PRs opened, {o['merged']} merged, "
            f"{o['cost']} {unit} total" + (f", {o['cost_per_success']} {unit} per success**" if o["cost_per_success"] else "**")
            + (f" ({o['cost_unknown']} runs have no USD cost: killed at the time limit, or billed by quota)" if o["cost_unknown"] else ""),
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
        if o["proof_checked"]:
            lines += [f"**Fail-then-pass proof:** {o['proven']} of {o['proof_checked']} verified changes have a new test "
                      "that fails on the original code and passes with the change.", ""]
        if o["mutation_checked"]:
            lines += [f"**Mutation check:** across {o['mutation_checked']} proven fixes, the tests caught "
                      f"{o['mutants_killed']} of {o['mutants']} small deliberate breaks of the fixed code.", ""]
        if o["checked"]:
            c = o["claims"]
            lines += [f"**Self-report accuracy:** in {o['checked']} runs checked against real tests, the agent's "
                      f"\"tests pass\" claim was right {c.get('correct', 0)} times, overclaimed {c.get('overclaim', 0)} "
                      f"and underclaimed {c.get('underclaim', 0)}.", ""]
    return "\n".join(lines)


def track_logs(root: str | Path) -> list[dict[str, Any]]:
    """Every run under root/*/: verified.jsonl, else scored.jsonl (replays), else results.jsonl. The track record.

    A pilot's prs.json ({task_id: {"url": ..., "pr_state": ...}}) records what happened after a human submitted the
    work, so `merged` counts real upstream merges, not just agent output.
    """
    rows = []
    for d in sorted(p for p in Path(root).iterdir() if p.is_dir()):
        log = next((d / n for n in ("verified.jsonl", "scored.jsonl", "results.jsonl") if (d / n).exists()), None)
        if log is None:
            continue
        prs = json.loads((d / "prs.json").read_text()) if (d / "prs.json").exists() else {}
        for r in load_results(log):
            pr = prs.get(r["task_id"])
            if pr and not r.get("pull_requests"):
                r = {**r, "pull_requests": [{"pr_url": pr["url"], "pr_state": pr.get("pr_state")}]}
            rows.append({**r, "pilot": d.name})
    return rows


def refresh_prs(root: str | Path, state_of: Callable[[str], str | None]) -> int:
    """Update pr_state in every prs.json via state_of(url) (open / merged / closed). Returns how many changed."""
    changed = 0
    for f in Path(root).glob("*/prs.json"):
        prs = json.loads(f.read_text())
        for pr in prs.values():
            state = state_of(pr["url"])
            if state and state != pr.get("pr_state"):
                pr["pr_state"], changed = state, changed + 1
        f.write_text(json.dumps(prs, indent=2) + "\n")
    return changed


def _proof_cell(r: dict[str, Any]) -> str:
    v = r.get("verification") or {}
    if not v.get("proof"):
        return "not run"  # run predates the proof step, or was checked by hand (see the pilot's REVIEW.md)
    if not v["proof"].get("proven"):
        return "no"
    m = v.get("mutation") or {}
    return f"yes, {m['killed']}/{m['mutants']} mutants caught" if m.get("mutants") else "yes"


def head_to_head(rows: list[dict[str, Any]]) -> str:
    """Scoreboard for tasks more than one agent ran: same task, same checks, side by side."""
    by_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_task[r["task_id"]].append(r)
    shared = {t: rs for t, rs in sorted(by_task.items()) if len({_agent(r) for r in rs}) > 1}
    if not shared:
        return ""
    lines = ["## Head to head", "", "Tasks run by more than one agent, checked by the same tests.", "",
             "| Task | Agent | Outcome | Proven | Cost |", "|---|---|---|---|---|"]
    for t, rs in shared.items():
        for r in sorted(rs, key=_agent):
            cost = r.get("cost")
            lines.append(f"| {t} | {_agent(r)} | {r['outcome']} | {_proof_cell(r)} | "
                         f"{'-' if cost is None else round(cost, 2)} |")
    return "\n".join(lines + [""])


def pr_table(rows: list[dict[str, Any]]) -> str:
    """Every PR a human opened from an agent's work, and where it stands upstream."""
    prs = [(r, pr) for r in rows for pr in r.get("pull_requests", []) if pr.get("pr_url")]
    if not prs:
        return ""
    order = {"merged": 0, "open": 1, "closed": 2}
    prs.sort(key=lambda x: (order.get(x[1].get("pr_state") or "", 3), x[1]["pr_url"]))
    lines = ["## Pull requests", "", "| PR | State | Agent | Proven |", "|---|---|---|---|"]
    for r, pr in prs:
        name = pr["pr_url"].removeprefix("https://github.com/").replace("/pull/", "#")
        lines.append(f"| [{name}]({pr['pr_url']}) | {pr.get('pr_state') or '?'} | {_agent(r)} | {_proof_cell(r)} |")
    return "\n".join(lines + [""])
