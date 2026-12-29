"""Task backlog: loading tasks and turning them into well-scoped Devin prompts."""
from __future__ import annotations

import re
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

import yaml

AGENT_NAMES = {"devin": "Devin", "claude-code": "Claude Code", "gemini": "Gemini (Antigravity CLI)"}

# How the agent hands work back: Devin opens a PR itself; local agents only commit, and a human pushes after review.
DELIVERY_RULES = {
    "devin": "- Open one pull request against the default branch with a clear description.",
    "claude-code": "- Commit your work on the current branch with clear messages. Do not push and do not open a pull request.",
    "gemini": "- Commit your work on the current branch with clear messages. Do not push and do not open a pull request.",
}

TASK_TYPES = {"migration", "tests", "security", "bugfix", "feature", "refactor", "docs", "lint", "audit"}

# Devin fills this in at the end of each session, so every run gets the same self-report.
REPORT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "What you changed and why, in 2-3 sentences."},
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
        "tests_passed": {"type": "boolean"},
        "blockers": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["summary", "confidence", "tests_passed", "blockers"],
}

# `NAME=value` in front of a command, as long as the value is plain text (nothing for a shell to expand)
_INLINE_VAR = re.compile(r"""\s*([A-Za-z_]\w*)=(?:"([^"$`\\]*)"|'([^']*)'|([^\s"'$`\\;|&<>()*?]*))(?=\s)""")


@dataclass
class Task:
    id: str
    repo: str
    type: str
    title: str
    description: str
    acceptance: list[str] = field(default_factory=list)
    issue_url: str | None = None
    # branch to start from, for projects that take fixes somewhere else than their default branch (e.g. `dev`)
    branch: str | None = None
    max_acu_limit: int | None = None
    max_budget_usd: float | None = None
    # historical replay metadata (base_sha, fix_sha, tests); the agent gets a history-free snapshot at base_sha
    replay: dict[str, Any] | None = None
    # repo-specific rules (e.g. the project's AI contribution policy), set from the file's top-level `rules:`
    extra_rules: list[str] = field(default_factory=list)
    # commands the harness itself runs in the worktree after the agent finishes; their exit codes, not the agent's
    # report, decide `verified` / `verify_failed`. Set per task or from the file's top-level `verify:`.
    verify: list[str] = field(default_factory=list)
    # environment variables for setup, the agent's shell and verify (top-level `env:`); `$VENV` is filled in
    env: dict[str, str] = field(default_factory=dict)

    def env_for(self, venv: str | Path) -> dict[str, str]:
        return {k: v.replace("$VENV", str(venv)) for k, v in self.env.items()}

    def inline_vars(self) -> dict[str, str]:
        """Variables the verify commands set for themselves, e.g. `PYTHONPATH=src pytest`.

        Claude Code asks for approval when some of these are typed in front of a command, and an unattended run has
        nobody to ask, so the agent gets them already set. Left out: names the commands give different values.
        """
        seen: dict[str, set[str]] = {}
        for cmd in self.verify:
            pos = 0
            while m := _INLINE_VAR.match(cmd, pos):
                seen.setdefault(m[1], set()).add(m[2] or m[3] or m[4] or "")
                pos = m.end()
        return {k: next(iter(v)) for k, v in seen.items() if len(v) == 1}

    def agent_env(self, venv: str | Path) -> dict[str, str]:
        return {**self.inline_vars(), **self.env_for(venv)}

    def __post_init__(self) -> None:
        if self.type not in TASK_TYPES:
            raise ValueError(f"task {self.id}: type must be one of {sorted(TASK_TYPES)}, got {self.type!r}")
        if "/" not in self.repo:
            raise ValueError(f"task {self.id}: repo must look like owner/name, got {self.repo!r}")

    def to_prompt(self, agent: str = "devin") -> str:
        agent_name = AGENT_NAMES[agent]
        lines = [
            f"Repository: https://github.com/{self.repo}",
            f"Task type: {self.type}",
            f"Task: {self.title}",
        ]
        if self.issue_url:
            lines.append(f"Issue: {self.issue_url}")
        if self.branch:
            lines.append(f"Base branch: {self.branch} (fixes go there, not to the default branch)")
        lines += ["", self.description.strip(), ""]
        if self.acceptance:
            lines.append("Done means:")
            lines += [f"- {item}" for item in self.acceptance]
            lines.append("")
        lines += [
            "Working rules:",
            "- Read CONTRIBUTING and follow the repo's existing style and tooling.",
            "- Run the existing test suite before and after your change and say what you ran.",
            "- If the repo's own guide says which tests not to write (for example, no mocked vendor APIs), follow it even "
            "where this task asks otherwise, and say so.",
            "- Keep the diff to what the task needs. No drive-by refactors.",
            "- Write invisible characters, such as a byte order mark, as escapes like \\ufeff, never as the raw character.",
            "- If you change how something is parsed, converted or calculated, run the old and new code over a few hundred "
            "varied inputs and read every difference. List any result that got worse, even if all tests pass.",
            DELIVERY_RULES[agent],
            "- If you are blocked or the task is ambiguous, stop and explain instead of guessing.",
        ]
        preset = sorted({**self.inline_vars(), **self.env})
        if preset and agent != "devin":  # Devin runs on its own machine
            lines.append(f"- These variables are already set in your shell: {', '.join(preset)}. Don't put them in front "
                         "of a command; that form can be refused.")
        lines += [f"- {rule.replace('{agent_name}', agent_name)}" for rule in self.extra_rules]
        if self.verify and not self.replay:  # in a replay these name the hidden tests
            lines += ["", "Verify commands, run on your commit when you finish. A new test counts only if one of them runs it:"]
            lines += [f"- `{cmd}`" for cmd in self.verify]
        return "\n".join(lines)


def load_tasks(path: str | Path) -> list[Task]:
    data = yaml.safe_load(Path(path).read_text())
    items = data.get("tasks", []) if isinstance(data, dict) else data
    rules = data.get("rules", []) if isinstance(data, dict) else []
    bad = [r for r in rules if not isinstance(r, str)]
    if bad:
        raise ValueError(f"rules must be strings; quote any rule containing ': ' (got {bad[0]!r})")
    verify = data.get("verify", []) if isinstance(data, dict) else []
    for cmds in [verify, *(i.get("verify", []) for i in items)]:
        if not isinstance(cmds, list) or not all(isinstance(c, str) for c in cmds):
            raise ValueError("verify must be a list of shell commands (strings)")
    env = data.get("env", {}) if isinstance(data, dict) else {}
    if not isinstance(env, dict) or not all(isinstance(v, str) for v in env.values()):
        raise ValueError("env must map names to strings; quote numbers")
    known = {f.name for f in fields(Task)}
    for i in items:
        unknown = sorted(set(i) - known)
        if unknown:
            raise ValueError(f"task {i.get('id', '?')}: unknown field {unknown[0]!r}; known fields: {', '.join(sorted(known))}")
    tasks = [Task(**{"extra_rules": rules, "verify": verify, "env": env, **item}) for item in items]
    ids = [t.id for t in tasks]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"duplicate task ids: {sorted(dupes)}")
    return tasks
