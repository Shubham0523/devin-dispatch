"""Agent backends. Each turns one Task into one result line with the same schema.

- DevinBackend: Devin cloud sessions via the v3 API.
- ClaudeCodeBackend: Claude Code in headless mode (`claude -p`) in a local git worktree.
- GeminiBackend: Gemini via the Antigravity CLI (`agy -p`), same worktree flow.

The agent never pushes or talks to GitHub. Its work stays on a local branch until a human reviews it.
"""
from __future__ import annotations

import ast
import contextlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Protocol

from .client import DevinClient
from .tasks import REPORT_SCHEMA, Task


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Backend(Protocol):
    name: str

    def run(self, task: Task) -> dict[str, Any]: ...


def base_result(task: Task, agent: str) -> dict[str, Any]:
    return {"task_id": task.id, "task_type": task.type, "repo": task.repo, "title": task.title, "agent": agent}


# ---------------------------------------------------------------- Devin

BILLING_DETAILS = {
    "usage_limit_exceeded", "out_of_credits", "out_of_quota", "no_quota_allocation", "payment_declined",
    "org_usage_limit_exceeded", "user_usage_limit_exceeded", "total_session_limit_exceeded", "contract_expired",
}


def classify_devin(session: dict[str, Any]) -> str:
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


class DevinBackend:
    name = "devin"

    def __init__(self, client: DevinClient, poll_seconds: float = 30, timeout_seconds: float = 3 * 3600):
        self.client, self.poll_seconds, self.timeout_seconds = client, poll_seconds, timeout_seconds

    def run(self, task: Task) -> dict[str, Any]:
        started = time.monotonic()
        created = self.client.create_session(
            task.to_prompt(agent="devin"),
            title=f"[{task.type}] {task.title}",
            tags=["patch-and-prove", f"type:{task.type}", f"task:{task.id}"],
            repos=[task.repo],
            max_acu_limit=task.max_acu_limit,
            structured_output_schema=REPORT_SCHEMA,
        )
        final = self.client.wait(created["session_id"], poll_seconds=self.poll_seconds, timeout_seconds=self.timeout_seconds)
        acus = final.get("acus_consumed", 0)
        return {
            **base_result(task, self.name),
            "session_id": created["session_id"],
            "session_url": created.get("url"),
            "outcome": classify_devin(final),
            "status": final.get("status"),
            "status_detail": final.get("status_detail"),
            "acus_consumed": acus,
            "cost": acus,
            "cost_unit": "ACU",
            "pull_requests": final.get("pull_requests", []),
            "self_report": final.get("structured_output"),
            "wall_seconds": round(time.monotonic() - started, 1),
            "finished_at": _now(),
        }


# ---------------------------------------------------------------- Claude Code

ALLOWED_TOOLS = [
    "Read", "Edit", "Write", "Glob", "Grep",
    "Bash(python:*)", "Bash(python3:*)", "Bash(pytest:*)", "Bash(pip:*)", "Bash(pre-commit:*)",
    "Bash(git status:*)", "Bash(git diff:*)", "Bash(git add:*)", "Bash(git commit:*)", "Bash(git log:*)",
    "Bash(git show:*)", "Bash(ls:*)", "Bash(cat:*)", "Bash(grep:*)",
]
DISALLOWED_TOOLS = ["Bash(git push:*)", "Bash(gh:*)", "Bash(curl:*)", "Bash(wget:*)", "WebFetch", "WebSearch"]


def sandbox_settings(domains: list[str], allow_local: bool = False) -> dict[str, Any]:
    network: dict[str, Any] = {"allowedDomains": list(domains)}
    if allow_local:
        # test suites that start a local server (e.g. exa-py: 203 errors without this) still run; outside stays shut
        network["allowLocalBinding"] = True
    return {"sandbox": {
        "enabled": True,
        "failIfUnavailable": True,  # never silently run unsandboxed
        "allowUnsandboxedCommands": False,  # no dangerouslyDisableSandbox retries
        "autoAllowBashIfSandboxed": True,
        "network": network,
    }}


# `pnpm <script>` first takes a lock in /tmp to switch to the pinned pnpm version, which the sandbox blocks
# (ERR_PNPM_STORE_DIR_OPEN_OPERATION_LOCK), and may then try to reinstall. Setup already installed everything, so the
# agent runs scripts with the pnpm it has. Verification runs outside the sandbox and still uses the pinned version.
SANDBOX_ENV = {"pnpm_config_pm_on_fail": "ignore", "pnpm_config_verify_deps_before_run": "false"}


# Failing-test lines in common runners' output: pytest, vitest/jest, node --test, cargo test, go test, and "FAIL: name" scripts.
_FAIL_LINE = re.compile(r"^(?:(?:FAILED|ERROR) (?!\|)(\S+)| FAIL  (.+?)\s*$|✖ (.+?)(?: \([\d.]+m?s\))?\s*$|FAIL: (.+?)\s*$|test (\S+) \.\.\. FAILED|--- FAIL: (\S+)|\(fail\) (.+?)(?: \[[\d.]+m?s\])?\s*$"
                        # jest: a failing file, and each failing test under its `●` heading
                        r"|FAIL (\S+\.[cm]?[jt]sx?)\b.*$|  ● (.+ › .+?)\s*$"
                        # deno test (with NO_COLOR)
                        r"|(\S.*?) \.\.\. FAILED(?: \([\d.]+\w+\))?\s*$)", re.M)


_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


# mocha lists failures after "N failing": a numbered entry with one line per nested suite, the last one ending in ":"
_MOCHA_SUMMARY = re.compile(r"^  \d+ failing$", re.M)
_MOCHA_ENTRY = re.compile(r"^  \d+\) (.+(?:\n {7,}\S.*)*?):$", re.M)


def _mocha_failures(output: str) -> set[str]:
    return {" › ".join(line.strip() for line in entry.splitlines())
            for section in _MOCHA_SUMMARY.split(output)[1:] for entry in _MOCHA_ENTRY.findall(section)}


# TAP (zora, tape, tap): "# group" lines, then "not ok 2 - what was checked"; todo and skipped ones don't count
_TAP_LINE = re.compile(r"^\s*(?:# (?!Subtest: )(?P<group>.+?)|not ok \d+(?: -)? (?P<name>.+?))\s*$", re.M)


def _tap_failures(output: str) -> set[str]:
    if not re.search(r"^TAP version \d+", output, re.M):
        return set()
    names, group = set(), None
    for m in _TAP_LINE.finditer(output):
        if m["group"]:
            group = m["group"]
        elif not re.search(r"# (todo|skip)\b", m["name"], re.I):
            names.add(f"{group} › {m['name']}" if group else m["name"])
    return names


def failing_tests(output: str) -> set[str]:
    output = _ANSI.sub("", output)  # CI=1 makes vitest print colours even into a pipe
    names = {next(g for g in m.groups() if g) for m in _FAIL_LINE.finditer(output)}
    names |= _mocha_failures(output) | _tap_failures(output)
    return {n for n in names if not n.endswith(":")}  # "✖ failing tests:" is node's summary header, not a test


_LAN_IP = re.compile(r"\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?=[:/\s]|$)")


def setup_output(r: subprocess.CompletedProcess) -> str:
    """The end of what a failed setup command printed. pnpm and yarn give the reason on stdout, and npm warnings on stderr hid it."""
    return "\n".join(_public(s[-1500:].strip()) for s in (r.stderr, r.stdout) if s.strip())


def _public(text: str) -> str:
    """Saved output gets published: hide the home folder, the account name in pytest's temporary folders, and this
    machine's address on the local network."""
    text = re.sub(r"\bpytest-of-[^/\s]+", "pytest-of-user", text.replace(str(Path.home()), "~"))
    return _LAN_IP.sub("<local address>", text)


def _run_each(commands: list[str], cwd: Path, env: dict[str, str], timeout: float) -> tuple[list[dict], list[str]]:
    ran, outs = [], []
    for cmd in commands:
        try:
            r = subprocess.run(cmd, shell=True, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
            rc, text = r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            rc, text = None, f"timed out after {timeout:.0f}s"
        ran.append({"cmd": cmd, "rc": rc})
        outs.append(text)
    return ran, outs


def _run_cmds(commands: list[str], cwd: Path, env: dict[str, str], timeout: float) -> tuple[list[dict], str]:
    ran, outs = _run_each(commands, cwd, env, timeout)
    return ran, "".join(outs)


# a number that counts problems ("Found 8 problems") matters; line numbers, timings and file counts just shift
_SHIFTING_NUMBER = re.compile(r"\d+(?!\d| (?:\w+ )?(?:problem|error|warning|failure|issue)s?\b)")
_DID_NOT_RUN = (None, 126, 127)  # timed out, not executable, command not found


# The runner stopped before it looked at any test. No change to the project's code puts that right: the setup is wrong.
_CANNOT_START = re.compile(r"ImportError while loading conftest|No module named pytest\b")


# The runner started but no test ran: a crash while loading the tests hides whatever they would have said.
_RAN_NO_TESTS = re.compile(r"Interrupted: \d+ errors? during collection|\bno tests ran\b|No test files found")


_CHECK_NAME = re.compile(r"(?:^|[:_-])(?:lint\w*|format|fmt|prettier|spell\w*|type-?check\w*|check|style\w*)(?:$|[:_-])", re.I)
_CHANGES_FILES = re.compile(r"(?:^|[:_-])(?:fix|write)(?:$|[:_-])", re.I)


def project_checks(root: Path) -> list[str]:
    """The project's own lint, format, type and spelling checks, by the names its files give them."""
    found = []
    try:
        package = json.loads((root / "package.json").read_text())
        scripts = package.get("scripts") if isinstance(package, dict) else None
        found += [f"package.json script `{n}`" for n, cmd in (scripts if isinstance(scripts, dict) else {}).items()
                  if _CHECK_NAME.search(n) and not _CHANGES_FILES.search(n) and not re.search(r"--(?:write|fix)\b", str(cmd))]
    except (OSError, ValueError):
        pass
    try:
        targets = re.findall(r"^([\w-]+)\s*::?(?!=)", (root / "Makefile").read_text(), re.M)
        found += [f"Makefile target `{n}`" for n in dict.fromkeys(targets)
                  if _CHECK_NAME.search(n) and not _CHANGES_FILES.search(n)]
    except (OSError, ValueError):
        pass
    if (root / ".pre-commit-config.yaml").is_file():
        found.append("the hooks in `.pre-commit-config.yaml`")
    return found


def checks_note(root: Path) -> str:
    found = project_checks(root)
    if not found:
        return ""
    return ("\n\nThis project has its own checks: " + ", ".join(found) + ". Run the ones that cover the files you changed, "
            "on those files if you can, and name any you could not run.")


def quote_hint(commands: list[str], venv: Path) -> str:
    """How to fix a command that uses $VENV without quotes when the path has a space in it."""
    if " " in str(venv) and any(re.search(r"""(?<!["'\w=])\$\{?VENV\b""", c) for c in commands):
        return ' (the path of $VENV has a space in it, so write "$VENV/bin/..." with the double quotes)'
    return ""


def cannot_start(commands: list[str], cwd: Path, env: dict[str, str], timeout: float = 120) -> str | None:
    """Why a verify command can never pass here, or None. Run on the original code, before paying for an agent.

    Only a missing program or a test runner that cannot load counts. A failing test, a missing test file or a linter
    that already fails may be what the task is about. A command still running at the timeout did start.
    """
    for r, text in zip(*_run_each(commands, cwd, env, timeout)):
        if r["rc"] in (126, 127) or (r["rc"] and _CANNOT_START.search(text)):
            return f"{r['cmd']}: {text[-1500:].strip()}"
    return None


def same_failure(ran: dict, out: str, base_ran: dict, base_out: str) -> bool:
    """A check that names no failing test (a linter, a type checker) failed the same way on the original code: same
    exit code, and no line of output that the original code did not also give, as many times."""
    def lines(text: str) -> Counter[str]:
        return Counter(_SHIFTING_NUMBER.sub("#", x.strip()) for x in _ANSI.sub("", text).splitlines() if x.strip())

    return (ran["rc"] not in _DID_NOT_RUN and ran["rc"] == base_ran["rc"] and bool(lines(out))
            and not lines(out) - lines(base_out))


# Paths that hold tests (kept when proving); everything else the agent changed is "source" (put back to base).
_TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]*$|_test\.[a-z]+$|\.(test|spec)\.[a-z]+$")
# names that are clearly tests or test helpers, whatever folder they sit in
_TEST_NAME = re.compile(r"^(test_.*|.*_test\.[a-z]+|.*\.(test|spec)\.[a-z]+|conftest\.py|__init__\.py)$")
_NOT_CODE = re.compile(r"\.(md|mdx|rst|txt|json|ya?ml|lock|snap)$")


def test_files_in(changed: list[str]) -> set[str]:
    """The changed files that are tests.

    A product about tests can keep its own code in a folder called `tests` (elementary/monitor/api/tests/tests.py). So
    if that would leave a change with no source at all, a file in a nested `tests` folder counts as a test only when
    its name says so.
    """
    tests = {f for f in changed if _TEST_PATH.search(f)}
    if any(f not in tests and not _NOT_CODE.search(f) for f in changed):
        return tests
    return {f for f in tests if _TEST_NAME.search(f.rsplit("/", 1)[-1]) or _NOT_CODE.search(f)
            or re.match(r"(tests?|__tests__|spec)/|.*/(__tests__|fixtures|mocks|cassettes)/", f)}


# Rust keeps unit tests in the source file. rustfmt ends a top-level module with a "}" in the first column.
_RUST_TESTS = re.compile(r"^#\[cfg\(test\)\]\n(?:#\[.*\]\n)*(?:pub )?mod \w+ \{\n(?:.*\n)*?\}(?:\n|\Z)", re.M)


def _old_code_new_tests(old: str, new: str) -> str:
    """A Rust file with its original code and the changed version's inline test modules."""
    return _RUST_TESTS.sub("", old).rstrip("\n") + "\n\n" + "\n".join(_RUST_TESTS.findall(new))


def _with_files_at_base(cwd: Path, base_sha: str, keep_tests: bool):
    """Context manager: the agent's changed files put back to base_sha (all, or only source files), then restored."""
    @contextlib.contextmanager
    def cm():
        rows = [line.split("\t", 1) for line in
                _git(["diff", "--name-status", "--no-renames", base_sha, "HEAD"], cwd=cwd).splitlines()]
        tests = test_files_in([f for _, f in rows]) if keep_tests else set()
        rows = [(st, f) for st, f in rows if f not in tests]
        try:
            for st, f in rows:
                if st.startswith("A"):
                    (cwd / f).unlink(missing_ok=True)
                    continue
                new = (cwd / f).read_text() if keep_tests and f.endswith(".rs") and st.startswith("M") else ""
                _git(["checkout", base_sha, "--", f], cwd=cwd)
                if _RUST_TESTS.search(new):
                    (cwd / f).write_text(_old_code_new_tests((cwd / f).read_text(), new))
            yield bool(rows)
        finally:
            _git(["checkout", "HEAD", "--", "."], cwd=cwd)
    return cm()


_CODE_FILE = re.compile(r"\.(?:py|[cm]?[jt]sx?|rs|go|rb|java|kt|swift|php|cc|cpp|c|lua|exs?|sh)$")


def proof_tests(old_out: str, after_out: str, changed: list[str]) -> list[str]:
    """Tests that fail on the original code and pass with the change.

    In a big flaky suite unrelated tests flip by chance, so when the agent touched test files, only tests named in
    those files count.
    """
    tests = sorted(failing_tests(old_out) - failing_tests(after_out))
    test_files = sorted(test_files_in(changed))
    if not test_files:
        return tests

    def in_touched_file(t: str) -> bool:
        head = t.split("::")[0].split(" ")[0]
        # a plain description ("FAIL: the go-ahead is kept", "✖ where.or keeps the value"), not a file: keep it
        if not ("/" in head and re.search(r"\.[a-z]{1,4}$", head)) and not _CODE_FILE.search(head):
            return True
        return any(f == head or f.endswith("/" + head) or head.endswith(f) for f in test_files)

    return [t for t in tests if in_touched_file(t)]


def prove(commands: list[str], cwd: Path, env: dict[str, str], base_sha: str, after_out: str,
          timeout: float = 1800) -> dict[str, Any]:
    """Fail-then-pass proof: run the verify commands with the agent's tests but the ORIGINAL source code.

    Tests that fail there and pass with the fix are the proof the change does something. No such test means the
    "fix" is unproven, however green the suite.
    """
    changed = _git(["diff", "--name-only", base_sha, "HEAD"], cwd=cwd).split()
    with _with_files_at_base(cwd, base_sha, keep_tests=True) as reverted:
        if not reverted:
            return {"proven": False, "tests": [], "note": "no source files changed"}
        old_ran, old_out = _run_cmds(commands, cwd, env, timeout)
    tests = proof_tests(old_out, after_out, changed)
    result = {"proven": bool(tests), "tests": tests[:20]}
    if any(r["rc"] != 0 for r in old_ran) and not failing_tests(old_out):
        # not "the tests don't catch the bug": something failed, but no test name could be read from the output
        result["note"] = "a verify command failed on the original code but named no failing test, so check by hand"
        return result
    if not tests and not test_files_in(changed):
        result["note"] = ("no separate test file changed: tests may share a file with the source, "
                          "so check by hand")
    return result


# Small, behaviour-changing edits for the mutation check: flip a comparison, a boolean, a logical operator, an
# off-by-one. A strong test catches each one; a mutant that survives means the fixed code is not really pinned down.
_MUTATIONS = [
    (r"==", "!="), (r"!=", "=="), (r"<=", "<"), (r">=", ">"),
    (r"(?<=\s)<(?=\s)", "<="), (r"(?<=\s)>(?=\s)", ">="),  # spaces: Record<string, x> is a type, not a comparison
    (r"\bTrue\b", "False"), (r"\bFalse\b", "True"), (r"\btrue\b", "false"), (r"\bfalse\b", "true"),
    (r"\band\b", "or"), (r"\bor\b", "and"), (r"&&", "||"), (r"\|\|", "&&"),
    (r"\+ 1\b", "- 1"), (r"- 1\b", "+ 1"),
    (r"\bmax\(", "min("), (r"\bmin\(", "max("),
    (r"\.startswith\(", ".endswith("), (r"\.endswith\(", ".startswith("),
]
# Words only Python has: `k not in seen` is a syntax error in TypeScript, so that mutant would test nothing.
_PYTHON_MUTATIONS = [
    (r"\bis not None\b", "is None"), (r"\bis None\b", "is not None"), (r"\bnot in\b", "in"),
    (r"(?<!not )\bin (?=[A-Za-z_(\[])", "not in "), (r"\bif not ", "if "), (r"\bisinstance\(", "not isinstance("),
]
_COMMENT = re.compile(r"^\s*(#|//|/?\*)")
# Built or vendored output: mutating it says nothing about the tests.
_GENERATED = re.compile(r"(^|/)(dist|build|vendor|node_modules|__generated__)/|\.generated\.|\.min\.|(^|/)chunk-|"
                        r"\.lock$|-lock\.(json|yaml)$")


_STRING = re.compile(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|`(?:[^`\\]|\\.)*`")


def _unmutated_lines(path: Path) -> set[int]:
    """Lines a mutant would say nothing about: Python docstrings, and tests inside a Rust source file."""
    if path.suffix == ".rs" and path.exists():
        text = path.read_text()
        return {n for m in _RUST_TESTS.finditer(text)
                for n in range(text.count("\n", 0, m.start()) + 1, text.count("\n", 0, m.end()) + 1)}
    if path.suffix != ".py":
        return set()
    try:
        tree = ast.parse(path.read_text())
    except (OSError, SyntaxError, ValueError):
        return set()
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            lines.update(range(node.lineno, (node.end_lineno or node.lineno) + 1))
    return lines


def mutants(cwd: Path, base_sha: str, limit: int = 8) -> list[dict[str, Any]]:
    """Mutants of the lines the change added to source (not test) files: one per line first, then the rest."""
    per_line: list[list[dict[str, Any]]] = []
    path, line_no, docs = None, 0, set()
    tests = test_files_in(_git(["diff", "--name-only", "--no-renames", base_sha, "HEAD"], cwd=cwd).splitlines())
    for line in _git(["diff", "-U0", "--no-renames", base_sha, "HEAD"], cwd=cwd, strip=False).splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
            if path and (path in tests or _GENERATED.search(path)):
                path = None
            docs = _unmutated_lines(cwd / path) if path else set()
        elif line.startswith("@@"):
            line_no = int(re.search(r"\+(\d+)", line).group(1))
        elif line.startswith("+") and path:
            text = line[1:]
            if line_no not in docs and not _COMMENT.match(text) and len(text) <= 250:  # longer lines are minified bundles
                found = []
                # string literals blanked out (same length), so "create or overwrite" in a message isn't mutated
                code = _STRING.sub(lambda q: q.group(0)[0] + " " * (len(q.group(0)) - 2) + q.group(0)[-1], text)
                for pat, rep in _MUTATIONS + (_PYTHON_MUTATIONS if path.endswith(".py") else []):
                    m = re.search(pat, code)
                    if m:
                        found.append({"file": path, "line": line_no, "from": m.group(0), "to": rep,
                                      "text": text[:m.start()] + rep + text[m.end():]})
                if found:
                    per_line.append(found)
            line_no += 1
    ordered = [m for depth in range(max((len(x) for x in per_line), default=0))
               for ms in per_line if depth < len(ms) for m in [ms[depth]]]
    return ordered[:limit]


def mutation_check(commands: list[str], cwd: Path, env: dict[str, str], base_sha: str, after_out: str,
                   after_ran: list[dict[str, Any]], limit: int = 8, timeout: float = 1800) -> dict[str, Any]:
    """Run the suite against each mutant of the fix. Killed = a test fails that passed with the real fix.

    `after_ran` is how each command did with the real fix. A mutant that makes a passing command fail without any
    named test failing (it didn't compile, say) shows nothing about the tests: it is counted as `invalid` and left
    out of the score.
    """
    before = failing_tests(after_out)
    killed, invalid, survived = 0, 0, []
    cands = mutants(cwd, base_sha, limit)
    for m in cands:
        f = cwd / m["file"]
        original = f.read_text()
        lines = original.split("\n")
        lines[m["line"] - 1] = m["text"]
        try:
            f.write_text("\n".join(lines))
            ran, out = _run_cmds(commands, cwd, env, timeout)
        finally:
            f.write_text(original)
        if failing_tests(out) - before:
            killed += 1
        elif any(c["rc"] != 0 and real["rc"] == 0 for c, real in zip(ran, after_ran)):
            invalid += 1
        else:
            survived.append({k: m[k] for k in ("file", "line", "from", "to")})
    counted = killed + len(survived)
    return {"mutants": counted, "killed": killed, "survived": survived, "invalid": invalid,
            "score": round(killed / counted, 2) if counted else None}


def run_verify(commands: list[str], cwd: Path, env: dict[str, str], timeout: float = 1800,
               base_sha: str | None = None, mutate: int = 0) -> dict[str, Any]:
    """Run the task's verify commands: the harness's ground truth, not the agent's report.

    Passes outright if every command exits 0. With base_sha, a red suite can still pass: the same commands run on
    the original code (the agent's changed files put back to base_sha, files it added removed), and the change
    passes when it adds no failing test the original code did not already have. A failing command that names no test
    (a linter) must fail the same way on the original code; if that is all there is to go on, a test must also prove
    the change, since a suite that crashes both times shows nothing.

    With mutate=N, a proven fix also gets a mutation check: up to N small edits to the lines it added, each of which
    the tests should catch.
    """
    ran, outs = _run_each(commands, cwd, env, timeout)
    out = "".join(outs)
    result = {"passed": all(c["rc"] == 0 for c in ran), "commands": ran, "tail": _public(out[-1500:])}
    if not base_sha:
        return result
    if result["passed"]:
        result["proof"] = prove(commands, cwd, env, base_sha, out, timeout)
        if mutate and result["proof"]["proven"]:
            result["mutation"] = mutation_check(commands, cwd, env, base_sha, out, ran, mutate, timeout)
        return result
    after = failing_tests(out)
    unnamed = [i for i, c in enumerate(ran) if c["rc"] != 0 and not failing_tests(outs[i])]
    if not after and any(ran[i]["rc"] in _DID_NOT_RUN for i in unnamed):  # nothing to compare
        return result
    with _with_files_at_base(cwd, base_sha, keep_tests=False):
        base_ran, base_outs = _run_each(commands, cwd, env, timeout)
    base_out = "".join(base_outs)
    unchanged = [i for i in unnamed if same_failure(ran[i], outs[i], base_ran[i], base_outs[i])]
    broken = [commands[i] for i in unnamed if i not in unchanged]
    before = failing_tests(base_out)
    new = after - before
    flaky: set[str] = set()
    if new:  # a test can fail once by chance: only a failure that repeats counts against the change
        _, again = _run_cmds(commands, cwd, env, timeout)
        flaky = new - failing_tests(again)
        new -= flaky
    result.update(baseline_failures=len(before), new_failures=sorted(new), flaky=sorted(flaky),
                  unchanged_checks=[commands[i] for i in unchanged], broken_checks=broken,
                  ran_no_tests=[commands[i] for i, c in enumerate(ran) if c["rc"] and base_ran[i]["rc"]
                                and all(_RAN_NO_TESTS.search(_ANSI.sub("", o[i])) for o in (outs, base_outs))],
                  passed=not new and not broken and bool(before or flaky or unchanged), mode="no_new_failures")
    if result["passed"]:
        result["proof"] = prove(commands, cwd, env, base_sha, out, timeout)
        if not after and not result["proof"]["proven"]:
            result["passed"] = False
            return result
        if mutate and result["proof"]["proven"]:
            result["mutation"] = mutation_check(commands, cwd, env, base_sha, out, ran, mutate, timeout)
    return result


def claim_check(self_report: dict[str, Any] | None, verification: dict[str, Any] | None) -> str | None:
    """Did the agent's `tests_passed` match what the harness saw? overclaim = said pass, failed."""
    if not verification or not isinstance(self_report, dict) or "tests_passed" not in self_report:
        return None
    said, saw = bool(self_report["tests_passed"]), verification["passed"]
    return "correct" if said == saw else ("overclaim" if said else "underclaim")


# Claude Code on a subscription: "You've hit your 5-hour limit · resets 9:10am"
_USAGE_LIMIT = re.compile(r"\b(?:hit|reached) your\b.*\blimit\b", re.I)


def classify_claude(out: dict[str, Any] | None, has_diff: bool) -> str:
    """Outcome for a Claude Code run, from its JSON output and whether the branch has changes."""
    if not out:
        return "error"
    report = out.get("structured_output") or {}
    budget_hit = "budget" in json.dumps([out.get("subtype"), out.get("terminal_reason"), out.get("stop_reason")]).lower()
    if budget_hit and not has_diff:
        return "budget_exceeded"
    if out.get("is_error") and not has_diff:
        return "billing_limit" if _USAGE_LIMIT.search(str(out.get("result") or "")) else "error"
    if has_diff:
        return "changes_ready" if report.get("tests_passed") is True else "changes_untested"
    return "needs_human" if report.get("blockers") else "no_changes"


def _git(args: list[str], cwd: Path, check: bool = True, strip: bool = True) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout.strip() if strip else r.stdout


# git's own settings for "leave Git LFS files as pointers". Needed when a user's git config names git-lfs but the program
# is not installed: the checkout then fails. Given to `clone`, they stay in that repo's config only.
NO_LFS = [arg for name, value in (("smudge", ""), ("clean", ""), ("process", ""), ("required", "false"))
          for arg in ("-c", f"filter.lfs.{name}={value}")]


def clone_repo(url: str, dest: Path) -> None:
    """Clone url into dest, which must not exist. A failed clone leaves nothing behind for the next run to pick up."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    lfs = [] if shutil.which("git-lfs") else NO_LFS
    try:
        _git(["clone", "--quiet", *lfs, url, str(dest)], cwd=dest.parent)
    except RuntimeError:
        shutil.rmtree(dest, ignore_errors=True)
        raise


RUNNING: set[int] = set()  # process groups of agents started here and not finished yet


def stop_agents() -> None:
    """Kill every running agent. They have process groups of their own, so stopping Patch & Prove alone leaves them on."""
    for pgid in list(RUNNING):
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(pgid, signal.SIGKILL)


@contextlib.contextmanager
def _agent_process(argv: list[str], **kwargs):
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True,
                            **kwargs)
    RUNNING.add(proc.pid)
    try:
        yield proc
    finally:
        RUNNING.discard(proc.pid)


def progress(streamed: bytes | str | None) -> str:
    """How far a running agent is, from what it has streamed so far: tool calls made, and the latest one."""
    text = streamed.decode(errors="replace") if isinstance(streamed, bytes) else streamed or ""
    calls = []
    for line in text.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:  # not JSON, or a line still being written
            continue
        message = ev.get("message") if isinstance(ev, dict) and ev.get("type") == "assistant" else None
        content = message.get("content") if isinstance(message, dict) else None
        calls += [c for c in content if isinstance(c, dict) and c.get("type") == "tool_use"] if isinstance(content, list) else []
    if not calls:
        return "no steps yet"
    file = (calls[-1].get("input") or {}).get("file_path")
    return f"{len(calls)} steps, latest: {calls[-1].get('name')}" + (f" {Path(file).name}" if file else "")


def diff_since(base_sha: str, worktree: Path) -> str:
    """The change as a patch `git apply` accepts. Not stripped: a blank last context line is part of the patch."""
    return _git(["diff", base_sha, "HEAD"], cwd=worktree, strip=False)


class ClaudeCodeBackend:
    name = "claude-code"

    def __init__(
        self,
        workdir: str | Path,
        diffs_dir: str | Path,
        *,
        budget_usd: float = 2.0,
        timeout_seconds: float = 45 * 60,
        setup: list[str] | None = None,
        model: str | None = None,
        claude_bin: str = "claude",
        repo_url: Callable[[str], str] = lambda repo: f"https://github.com/{repo}.git",
        sandbox_domains: list[str] | None = None,
        allow_local: bool = False,
    ):
        self.workdir = Path(workdir).expanduser().resolve()
        self.diffs_dir = Path(diffs_dir)
        self.budget_usd, self.timeout_seconds = budget_usd, timeout_seconds
        self.setup, self.model, self.claude_bin, self.repo_url = setup or [], model, claude_bin, repo_url
        self._locks: dict[str, threading.Lock] = {}
        # None: no OS sandbox. A list (possibly empty): Bash runs in Claude Code's sandbox and can only reach
        # these domains, so code the agent runs (tests, scripts) cannot call outside services either.
        self.sandbox_domains = sandbox_domains
        self.allow_local = allow_local

    # --- workspace

    def _prepare_worktree(self, task: Task) -> tuple[Path, Path, str]:
        repo_dir = self.workdir / task.repo.replace("/", "__")
        base, worktree = repo_dir / "base", repo_dir / task.id
        if worktree.exists():
            raise FileExistsError(f"worktree {worktree} already exists; remove it to re-run this task")
        with self._locks.setdefault(task.repo, threading.Lock()):
            if not base.exists():
                clone_repo(self.repo_url(task.repo), base)
            else:
                _git(["fetch", "--quiet", "origin"], cwd=base)
            if task.replay:
                # History-free snapshot: a worktree would share the object store, so the agent could find the real fix.
                worktree.mkdir(parents=True)
                sha = task.replay["base_sha"]
                subprocess.run(f"git archive {shlex.quote(sha)} | tar -x -C {shlex.quote(str(worktree))}",
                               shell=True, cwd=base, check=True)
                _git(["init", "--quiet", "-b", "main"], cwd=worktree)
                _git(["add", "-A"], cwd=worktree)
                _git(["-c", "user.name=patch-and-prove", "-c", "user.email=patch-and-prove@localhost",
                      "commit", "--quiet", "-m", f"snapshot of {sha[:12]}"], cwd=worktree)
            else:
                start = f"origin/{task.branch}" if task.branch else \
                    _git(["symbolic-ref", "--short", "refs/remotes/origin/HEAD"], cwd=base)
                _git(["worktree", "add", "--quiet", "-b", f"agent/{task.id}", str(worktree), start], cwd=base)
            # Belt and braces next to the tool rules: a `git push` from the worktree goes nowhere.
            _git(["config", "remote.origin.pushurl", "no-push://patch-and-prove"], cwd=base)
        venv = repo_dir / "venvs" / task.id  # outside the worktree so it never lands in the diff
        return worktree, venv, _git(["rev-parse", "HEAD"], cwd=worktree)

    def _env(self, venv: Path) -> dict[str, str]:
        env = dict(os.environ)
        env["VENV"], env["VIRTUAL_ENV"] = str(venv), str(venv)
        env["PATH"] = f"{venv / 'bin'}{os.pathsep}{env.get('PATH', '')}"
        return env

    # --- agent

    def _argv(self) -> list[str]:
        argv = [
            self.claude_bin, "-p", "--output-format", "stream-json", "--verbose",
            "--json-schema", json.dumps(REPORT_SCHEMA),
            "--max-budget-usd", str(self.budget_usd),
            "--permission-mode", "acceptEdits",
            "--allowedTools", *ALLOWED_TOOLS,
            "--disallowedTools", *DISALLOWED_TOOLS,
        ]
        if self.model:
            argv += ["--model", self.model]
        if self.sandbox_domains is not None:
            argv += ["--settings", json.dumps(sandbox_settings(self.sandbox_domains, self.allow_local))]
        return argv

    @staticmethod
    def _parse_stream(stdout: str) -> tuple[dict | None, dict[str, int]]:
        """Final `result` event (or a plain JSON object) plus token usage summed over assistant messages.

        The usage totals matter when a run is killed: there is no result event, so they are the only cost record.
        """
        result, usage, seen = None, {}, set()
        for line in stdout.splitlines():
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(ev, dict):
                continue
            if ev.get("type") == "result" or "type" not in ev:
                result = ev
            elif ev.get("type") == "assistant":
                msg = ev.get("message") or {}
                if msg.get("id") in seen:  # one API message can be streamed as several events with the same usage
                    continue
                seen.add(msg.get("id"))
                for k, v in (msg.get("usage") or {}).items():
                    if isinstance(v, int):
                        usage[k] = usage.get(k, 0) + v
        return result, usage

    progress_seconds = 60.0

    @staticmethod
    def _say(message: str) -> None:
        print(message, file=sys.stderr, flush=True)

    def _run_claude(self, prompt: str, cwd: Path, env: dict[str, str], budget: float, task_env: dict[str, str]):
        argv = self._argv()
        argv[argv.index("--max-budget-usd") + 1] = str(budget)
        if self.sandbox_domains is not None:
            env = {**SANDBOX_ENV, **env}
        if task_env:
            # As a setting, because Claude Code refuses commands that set e.g. NODE_OPTIONS inline
            if "--settings" not in argv:
                argv += ["--settings", "{}"]
            i = argv.index("--settings") + 1
            argv[i] = json.dumps({**json.loads(argv[i]), "env": task_env})
        with _agent_process(argv, cwd=cwd, env=env, stdin=subprocess.PIPE) as proc:
            timed_out, text, deadline = False, prompt, time.monotonic() + self.timeout_seconds
            while True:
                left = deadline - time.monotonic()
                try:
                    stdout, stderr = proc.communicate(text, timeout=max(0, min(left, self.progress_seconds)))
                    break
                except subprocess.TimeoutExpired as exc:
                    text = None  # the prompt is sent once; calling communicate again loses no output
                    if left <= self.progress_seconds:
                        os.killpg(proc.pid, signal.SIGKILL)  # kill the agent and anything it started (test runs etc.)
                        stdout, stderr = proc.communicate()  # whatever was streamed before the kill
                        timed_out = True
                        break
                    minutes = (time.monotonic() - deadline + self.timeout_seconds) / 60
                    self._say(f"{cwd.name}: {minutes:.0f} min, {progress(exc.output)}")
        out, usage = self._parse_stream(stdout or "")
        err = "timed out" if timed_out else (stderr or ("" if out else stdout) or "")[-2000:]
        return out, timed_out, err, usage

    # --- main

    @staticmethod
    def _ignore_setup_artifacts(worktree: Path) -> list[str]:
        """Keep files that setup created (egg-info, build output) out of the agent's diff.

        Untracked ones go into the repo's info/exclude; tracked files setup rewrote (e.g. a lockfile) are marked
        skip-worktree. Either way even the agent's own `git add -A` skips them. Returns the tracked ones, so the
        result can say which files the agent's changes to would not be captured.
        """
        status = _git(["status", "--porcelain", "-z", "--untracked-files=all"], cwd=worktree, strip=False)
        untracked, modified = [], []
        for entry in filter(None, status.split("\0")):
            (untracked if entry.startswith("??") else modified).append(entry[3:])
        if untracked:
            exclude = Path(_git(["rev-parse", "--git-path", "info/exclude"], cwd=worktree))
            exclude = exclude if exclude.is_absolute() else worktree / exclude
            exclude.parent.mkdir(parents=True, exist_ok=True)
            with exclude.open("a") as f:
                f.writelines(f"/{p}\n" for p in untracked)
        if modified:
            _git(["update-index", "--skip-worktree", "--", *modified], cwd=worktree)
        return modified

    @staticmethod
    def _sandbox_placeholders(worktree: Path) -> list[str]:
        """Empty read-only files (.bashrc, .mcp.json, ...) that Claude Code's Linux sandbox leaves when it is killed.

        They are not the agent's work. An empty file the agent wrote, such as __init__.py, is writable.
        """
        listed = _git(["ls-files", "--others", "--exclude-standard", "-z"], cwd=worktree, strip=False)
        stats = [(p, (worktree / p).lstat()) for p in listed.split("\0") if p]
        return [p for p, st in stats if st.st_size == 0 and not st.st_mode & 0o222]

    def run(self, task: Task) -> dict[str, Any]:
        started = time.monotonic()
        result = {**base_result(task, self.name), "cost": 0.0, "cost_unit": "USD", "pull_requests": []}
        try:
            worktree, venv, base_sha = self._prepare_worktree(task)
        except Exception as exc:
            return {**result, "outcome": "dispatch_failed", "error": str(exc), "finished_at": _now()}
        result["branch"] = None if task.replay else f"agent/{task.id}"
        env, task_env = self._env(venv), task.env_for(venv)
        shell_env = {**env, **task_env}  # for setup and verify; the agent gets its own

        if self.setup:
            self._say(f"{task.id}: setup")
        for cmd in self.setup:
            # the venv belongs to this task: a repeat run replaces the one a stopped run left
            r = subprocess.run(cmd, shell=True, cwd=worktree, env={"UV_VENV_CLEAR": "1", **shell_env},
                               capture_output=True, text=True, timeout=1800)
            if r.returncode != 0:
                return {**result, "outcome": "setup_failed", "error": f"{cmd}: {setup_output(r)}", "finished_at": _now()}
        if task.verify and (why := cannot_start(task.verify, worktree, shell_env)):
            return {**result, "outcome": "setup_failed", "error": f"the verify command cannot start: {_public(why)}{quote_hint(task.verify, venv)}",
                    "finished_at": _now()}
        setup_dirt = self._ignore_setup_artifacts(worktree)

        self._say(f"{task.id}: {self.name} is working")
        out, timed_out, err, usage = self._run_claude(task.to_prompt(agent=self.name) + checks_note(worktree), worktree, env,
                                               task.max_budget_usd or self.budget_usd, task.agent_env(venv))

        if _git(["status", "--porcelain"], cwd=worktree):
            placeholders = self._sandbox_placeholders(worktree)
            _git(["add", "-A"], cwd=worktree)
            if placeholders:
                _git(["reset", "--quiet", "--", *placeholders], cwd=worktree)
            if _git(["diff", "--cached", "--name-only"], cwd=worktree):
                _git(["commit", "--quiet", "-m", f"agent({task.id}): uncommitted changes left by {self.name}"],
                     cwd=worktree)
        diff = diff_since(base_sha, worktree)
        head, moved = _git(["rev-parse", "HEAD"], cwd=worktree), None
        diff_stat = _git(["diff", "--shortstat", base_sha, "HEAD"], cwd=worktree) or None
        diff_path = None
        if diff:
            self.diffs_dir.mkdir(parents=True, exist_ok=True)
            diff_path = self.diffs_dir / f"{task.id}.diff"
            diff_path.write_text(diff)

        outcome = "timeout" if timed_out else classify_claude(out, bool(diff))
        out = out or {}
        verification = None
        if diff and task.verify:
            # the check puts the original files back for a while, so a commit made now would hold only half the change
            self._say(f"{task.id}: checking the change (do not commit in its folder until this ends)")
            verification = run_verify(task.verify, worktree, shell_env, base_sha=base_sha)
            outcome = "verified" if verification["passed"] else "verify_failed"
            if _git(["rev-parse", "HEAD"], cwd=worktree) != head:
                outcome, moved = "error", (f"the branch changed while it was being checked, so the result does not count. "
                                           f"The agent's commit is {head[:12]}")
        if outcome == "billing_limit" and not task.replay:  # nothing was done: clear the way for the same task to run again
            base = worktree.parent / "base"
            _git(["worktree", "remove", "--force", str(worktree)], cwd=base)
            _git(["branch", "-D", f"agent/{task.id}"], cwd=base)
        cost = out.get("total_cost_usd")
        return {
            **result,
            "outcome": outcome,
            "session_id": out.get("session_id"),
            # None = unknown (killed before Claude Code reported a cost); token usage is still recorded
            "cost": round(cost, 4) if cost is not None else None,
            "tokens": usage or None,
            "num_turns": out.get("num_turns"),
            "self_report": out.get("structured_output"),
            "diff_stat": diff_stat,
            "diff_path": str(diff_path) if diff_path else None,
            "base_sha": base_sha,
            "setup_modified": setup_dirt or None,
            "verification": verification,
            "claim": claim_check(out.get("structured_output"), verification),
            "error": None if outcome not in {"error", "timeout", "billing_limit"} else (moved or out.get("result") or err),
            "wall_seconds": round(time.monotonic() - started, 1),
            "finished_at": _now(),
        }


# ---------------------------------------------------------------- Gemini (Antigravity CLI)

# First on PATH for the agent: `gh` always fails, so the agent cannot open PRs or comment.
_GH_SHIM = "#!/bin/sh\necho 'gh is disabled by Patch & Prove' >&2\nexit 1\n"


def parse_agy(stdout: str) -> tuple[dict | None, dict[str, int]]:
    """`agy --output-format json` output, normalised to the shape classify_claude reads, plus token totals."""
    start = stdout.find("{")
    if start < 0:
        return None, {}
    try:
        data = json.loads(stdout[start:])
    except json.JSONDecodeError:
        return None, {}
    usage = {k: v for k, v in (data.get("usage") or {}).items() if isinstance(v, int)}
    out = {
        "result": data.get("response") or json.dumps(data.get("error") or data.get("status")),
        "is_error": data.get("status") != "SUCCESS",
        "structured_output": data.get("structured_output"),
        "session_id": data.get("conversation_id"),
        "num_turns": data.get("num_turns"),
        "total_cost_usd": None,  # subscription quota: no per-run dollar figure
    }
    return out, usage


class GeminiBackend(ClaudeCodeBackend):
    """Gemini via Google's Antigravity CLI (`agy -p`), signed in with a Google account.

    Same worktree, setup and diff capture as Claude Code. Differences: the prompt goes in `-p=` (agy ignores
    stdin), there is no per-run dollar cap (the timeout is the cap), and tool approval is all-or-nothing, so the
    guardrails are a `gh` shim, no GitHub token, a dead push URL and the prompt's rules. agy's own `--sandbox`
    restricts the terminal but does not cut network (a curl probe got through), so treat it as file-level only.
    """

    name = "gemini"

    def __init__(self, workdir, diffs_dir, *, agy_bin: str = "agy", sandbox: bool = False, **kw):
        kw.pop("sandbox_domains", None)
        super().__init__(workdir, diffs_dir, claude_bin=agy_bin, **kw)
        self.sandbox = sandbox

    def _argv(self, prompt: str = "") -> list[str]:
        argv = [self.claude_bin, "--output-format", "json", "--json-schema", json.dumps(REPORT_SCHEMA),
                "--dangerously-skip-permissions", "--print-timeout", f"{int(self.timeout_seconds)}s"]
        if self.model:
            argv += ["--model", self.model]
        if self.sandbox:
            argv.append("--sandbox")
        return argv + [f"-p={prompt}"]

    def _env(self, venv: Path) -> dict[str, str]:
        env = super()._env(venv)
        shim = venv.parent / "_shims"
        shim.mkdir(parents=True, exist_ok=True)
        gh = shim / "gh"
        gh.write_text(_GH_SHIM)
        gh.chmod(0o755)
        env["PATH"] = f"{shim}{os.pathsep}{env['PATH']}"
        env.pop("GH_TOKEN", None), env.pop("GITHUB_TOKEN", None)
        return env

    def run(self, task: Task) -> dict[str, Any]:
        result = super().run(task)
        # Subscription quota is a billing stop, not an agent failure: label it like Devin's billing_limit.
        if result["outcome"] == "error" and "quota" in str(result.get("error", "")).lower():
            result["outcome"] = "billing_limit"
        return result

    def _run_claude(self, prompt: str, cwd: Path, env: dict[str, str], budget: float, task_env: dict[str, str]):
        with _agent_process(self._argv(prompt), cwd=cwd, env={**env, **task_env}, stdin=subprocess.DEVNULL) as proc:
            timed_out = False
            try:
                stdout, stderr = proc.communicate(timeout=self.timeout_seconds + 60)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                stdout, stderr = proc.communicate()
                timed_out = True
        out, usage = parse_agy(stdout or "")
        err = "timed out" if timed_out else (stderr or ("" if out else stdout) or "")[-2000:]
        return out, timed_out, err, usage
