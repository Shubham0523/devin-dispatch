"""Guess a repo's setup and test commands from its CI workflows, so a new task file needs less hand-writing.

CI is where a project already says how to install and test itself. Install-like steps become `setup`, test-like
steps become `verify`. With no usable workflow, fall back to the manifest (pyproject, package.json, Cargo, go.mod).
The output is a starting point: a human still checks it before a run.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

_TEST = re.compile(r"\b(pytest|tox|nox|vitest|jest|mocha|cargo (nextest run|test)|go test|"
                   r"(npm|pnpm|yarn|bun)( run)? test\b|bun test|make (test|check)\b|python -m unittest)")
_INSTALL = re.compile(r"\b(pip install|uv sync|uv pip install|poetry install|pdm install|"
                      r"(npm|pnpm) (ci|install|i)\b|yarn( install)?\s*(--\S+\s*)*$|bun install|"
                      r"cargo (fetch|build)|go mod download)")
# Steps that need secrets, publish, or reach outside: never part of a sandboxed run.
# Also skipped: shell plumbing, PowerShell, CI-only paths, display/namespace wrappers, global installs.
_SKIP = re.compile(r"\$\{\{|\$RUNNER_|\b(docker|codecov|coveralls|publish|deploy|release|upload|twine|gh |curl |wget |"
                   r"sudo |apt(-get)? |brew |xvfb-run|dbus-run-session|unshare|Write-Host|tee )|"
                   r"\\$|^(if|for|while|run=|&|\(|timeout )|--ignored|\s-g\s|--prefix|\.exe|>\s*\S")
_KEEP = 3  # the simplest few: CI often has dozens of special-case test lines; a task needs the main ones


def _run_lines(workflow: Path) -> list[str]:
    try:
        data = yaml.safe_load(workflow.read_text()) or {}
    except yaml.YAMLError:
        return []
    out = []
    for job in (data.get("jobs") or {}).values():
        for step in (job or {}).get("steps") or []:
            run = step.get("run") if isinstance(step, dict) else None
            if isinstance(run, str):
                out += [ln.strip() for ln in run.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    return out


def from_ci(repo: Path) -> dict[str, list[str]]:
    setup, verify = [], []
    for wf in sorted((repo / ".github" / "workflows").glob("*.y*ml")):
        for line in _run_lines(wf):
            if _SKIP.search(line):
                continue
            if _TEST.search(line) and line not in verify:
                verify.append(line)
            elif _INSTALL.search(line) and line not in setup:
                setup.append(line)
    return {"setup": _simplest(setup), "verify": _simplest(verify)}


def _simplest(lines: list[str]) -> list[str]:
    """The _KEEP shortest commands (fewest words), in their original order."""
    keep = set(sorted(lines, key=lambda ln: (len(ln.split()), lines.index(ln)))[:_KEEP])
    return [ln for ln in lines if ln in keep]


def from_manifest(repo: Path) -> dict[str, list[str]]:
    if (repo / "pyproject.toml").exists() or (repo / "setup.py").exists():
        return {"setup": ['uv venv --quiet "$VENV"',
                          'uv pip install --quiet --python "$VENV/bin/python" -e . pytest'],
                "verify": ['"$VENV/bin/python" -m pytest -q -p no:cacheprovider']}
    pkg = repo / "package.json"
    if pkg.exists():
        pm = "pnpm" if (repo / "pnpm-lock.yaml").exists() else "yarn" if (repo / "yarn.lock").exists() else \
            "bun" if (repo / "bun.lockb").exists() or (repo / "bun.lock").exists() else "npm"
        install = {"pnpm": "pnpm install --frozen-lockfile", "yarn": "yarn install --frozen-lockfile",
                   "bun": "bun install", "npm": "npm ci" if (repo / "package-lock.json").exists() else "npm install"}
        scripts = (json.loads(pkg.read_text()).get("scripts") or {})
        return {"setup": [install[pm]], "verify": [f"{pm} test 2>&1"] if "test" in scripts else []}
    if (repo / "Cargo.toml").exists():
        return {"setup": ["cargo fetch --quiet"], "verify": ["cargo test --offline -q 2>&1"]}
    if (repo / "go.mod").exists():
        return {"setup": ["go mod download"], "verify": ["go test ./... 2>&1"]}
    return {"setup": [], "verify": []}


def infer(repo: Path) -> dict[str, Any]:
    """{"setup": [...], "verify": [...], "source": "ci" | "manifest" | "none"}."""
    ci = from_ci(repo)
    if ci["verify"]:
        return {**ci, "source": "ci"}
    m = from_manifest(repo)
    return {**m, "source": "manifest" if m["verify"] else "none"}


AUDIT_RULES = [
    "Do not push, open a pull request, or comment anywhere. Commit your work locally; a human reviews and submits it.",
    "There is no outside network (localhost is allowed). Dependencies are already installed.",
    "Find ONE real bug a user or operator would hit. Not style, not a refactor, not a hypothetical. Prefer correctness "
    "bugs in money, auth, parsing, retries, or data loss.",
    "Prove it first: write a test in the repo's existing test framework that FAILS on the current code. Then make the "
    "smallest fix that makes it pass. Run the full test suite before and after.",
    "Prove the trigger too: show that the bad input really reaches this code, by running the real caller or library "
    "that produces it. If you could only build the input by hand, it is not proven: keep looking, or say so.",
    "If after a real search you find no bug you can prove with a failing test, change nothing and say so under "
    "blockers. A false bug is worse than none.",
    "Before finishing, review your diff adversarially (would a maintainer agree this is a bug?). In your summary give: "
    "the bug, how a user hits it, the failing test name.",
    "Commit message: Conventional Commit (fix:).",
    "Follow the repo's AGENTS.md / CONTRIBUTING / AI policy if it has one.",
]


def audit_task_file(repo: Path, name: str, task_id: str, budget: float = 3) -> tuple[str, str]:
    """A ready-to-edit audit task file for owner/name checked out at `repo`. Returns (yaml text, source)."""
    found = infer(repo)
    doc = {"setup": found["setup"], "verify": found["verify"], "rules": AUDIT_RULES,
           "tasks": [{"id": task_id, "repo": name, "type": "audit", "title": f"Bug hunt: {name}",
                      "description": f"Hunt for one real, provable bug in {name}.",
                      "acceptance": ["A new test that fails on the base commit and passes with the fix",
                                     "The existing test suite still passes"],
                      "max_budget_usd": budget}]}
    return yaml.safe_dump(doc, sort_keys=False, width=120, allow_unicode=True), found["source"]
