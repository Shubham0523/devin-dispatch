"""Historical replay: re-run issues a project already fixed and score the agent against the real fix's tests.

The method follows SWE-bench:
1. Find merged PRs that close an issue and change both source and tests.
2. Validate each one: at the commit before the fix, apply only the PR's tests. Some must fail (FAIL_TO_PASS)
   and pass once the real fix is applied. Tests that pass both times are PASS_TO_PASS (regression check).
3. The agent gets a history-free snapshot of the pre-fix code plus the issue text, and nothing else.
4. Scoring: put the PR's test files over the agent's work and run FAIL_TO_PASS + PASS_TO_PASS.
   Resolved means every one passes.

This answers "does it work on *our* code?" with pass/fail results instead of opinions, and never touches
upstream: no comments, no PRs.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import Any

import yaml

from .backends import _git

TEST_FILE = re.compile(r"(^|/)tests?/(.*/)?test_[^/]*\.py$")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
SUMMARY_LINE = re.compile(r"^(PASSED|FAILED|ERROR|XPASS|XFAIL) (\S+::\S+)")
ADDED_DEF = re.compile(r"^\+\s*(?:async\s+)?def (test_\w+)", re.M)
HUNK_DEF = re.compile(r"^@@.*@@.*\bdef (test_\w+)", re.M)


# ---------------------------------------------------------------- pure helpers (unit-tested)

def parse_pytest_summary(output: str) -> dict[str, str]:
    """Map nodeid -> status from `pytest -rA` short summary lines."""
    out: dict[str, str] = {}
    for line in output.splitlines():
        m = SUMMARY_LINE.match(ANSI.sub("", line).strip())
        if m:
            out[m.group(2)] = m.group(1)
    return out


def changed_test_names(test_patch: str) -> list[str]:
    """Test functions a diff adds or edits, from `+def test_x` lines and hunk headers."""
    return sorted(set(ADDED_DEF.findall(test_patch)) | set(HUNK_DEF.findall(test_patch)))


def split_tests(before: dict[str, str], after: dict[str, str]) -> tuple[list[str], list[str]]:
    f2p = sorted(t for t, s in after.items() if s == "PASSED" and before.get(t) != "PASSED")
    p2p = sorted(t for t, s in after.items() if s == "PASSED" and before.get(t) == "PASSED")
    return f2p, p2p


def is_resolved(results: dict[str, str], f2p: list[str], p2p: list[str]) -> bool:
    return bool(f2p) and all(results.get(t) == "PASSED" for t in [*f2p, *p2p])


def candidate_ok(pr: dict[str, Any], max_lines: int = 250, max_src_files: int = 3) -> bool:
    paths = [f["path"] for f in pr.get("files", [])]
    tests = [p for p in paths if TEST_FILE.search(p)]
    src = [p for p in paths if p.endswith(".py") and not TEST_FILE.search(p)]
    return (
        bool(pr.get("closingIssuesReferences"))
        and bool(tests)
        and 1 <= len(src) <= max_src_files
        and pr.get("additions", 0) + pr.get("deletions", 0) <= max_lines
    )


# ---------------------------------------------------------------- shell helpers

def _env(venv: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["VENV"], env["VIRTUAL_ENV"] = str(venv), str(venv)
    env["PATH"] = f"{venv / 'bin'}{os.pathsep}{env.get('PATH', '')}"
    return env


def setup_env(cwd: Path, venv: Path, setup: list[str]) -> None:
    for cmd in setup:
        r = subprocess.run(cmd, shell=True, cwd=cwd, env=_env(venv), capture_output=True, text=True, timeout=1800)
        if r.returncode != 0:
            raise RuntimeError(f"setup failed: {cmd}: {r.stderr[-800:]}")


def run_tests(cwd: Path, venv: Path, args: list[str], timeout: int = 1200) -> dict[str, str]:
    cmd = [str(venv / "bin" / "python"), "-m", "pytest", *args, "-rA", "-q", "--color=no", "-p", "no:cacheprovider",
           "--timeout=180", "-W", "ignore"]
    try:
        r = subprocess.run(cmd, cwd=cwd, env=_env(venv), capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {}
    return parse_pytest_summary(r.stdout)


def _gh_json(args: list[str]) -> Any:
    r = subprocess.run(["gh", *args], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def ensure_base(workdir: Path, repo: str) -> Path:
    repo_dir = workdir / repo.replace("/", "__")
    base = repo_dir / "base"
    if not base.exists():
        repo_dir.mkdir(parents=True, exist_ok=True)
        _git(["clone", "--quiet", f"https://github.com/{repo}.git", str(base)], cwd=repo_dir)
    else:
        _git(["fetch", "--quiet", "origin"], cwd=base)
    return base


def write_gold_tests(base: Path, fix_sha: str, test_files: list[str], dest: Path) -> None:
    """Overwrite (or create) the PR's test files in dest with their post-fix content."""
    for path in test_files:
        content = subprocess.run(["git", "show", f"{fix_sha}:{path}"], cwd=base, capture_output=True)
        if content.returncode == 0:
            (dest / path).parent.mkdir(parents=True, exist_ok=True)
            (dest / path).write_bytes(content.stdout)


# ---------------------------------------------------------------- build

def discover(repo: str, since: str, limit: int = 300) -> list[dict[str, Any]]:
    prs = _gh_json(["pr", "list", "-R", repo, "--state", "merged", "--search", f"merged:>={since} sort:updated-desc",
                    "--limit", str(limit), "--json",
                    "number,title,mergeCommit,files,closingIssuesReferences,additions,deletions,mergedAt"])
    return sorted([p for p in prs if candidate_ok(p)], key=lambda p: p["mergedAt"], reverse=True)


def validate(base: Path, workdir: Path, pr: dict[str, Any], setup: list[str], log=print) -> dict[str, Any] | None:
    fix_sha = pr["mergeCommit"]["oid"]
    base_sha = _git(["rev-parse", f"{fix_sha}^"], cwd=base)
    changed = _git(["diff", "--name-only", "--diff-filter=d", base_sha, fix_sha], cwd=base).splitlines()
    test_files = [p for p in changed if TEST_FILE.search(p)]
    src_files = [p for p in changed if p not in test_files]
    names = changed_test_names(_git(["diff", base_sha, fix_sha, "--", *test_files], cwd=base))
    if not names:
        log(f"  #{pr['number']}: no test functions changed, skip")
        return None

    tmp = workdir / "validate" / f"pr{pr['number']}"
    venv = workdir / "validate" / f"venv{pr['number']}"
    shutil.rmtree(tmp, ignore_errors=True)
    _git(["worktree", "add", "--quiet", "--force", "--detach", str(tmp), base_sha], cwd=base)
    try:
        setup_env(tmp, venv, setup)
        selection = [*test_files, "-k", " or ".join(names)]
        _git(["checkout", fix_sha, "--", *test_files], cwd=tmp)
        before = run_tests(tmp, venv, selection)
        if src_files:
            _git(["checkout", fix_sha, "--", *src_files], cwd=tmp)
        after = run_tests(tmp, venv, selection)
    except Exception as exc:
        log(f"  #{pr['number']}: validation error: {exc}")
        return None
    finally:
        _git(["worktree", "remove", "--force", str(tmp)], cwd=base, check=False)
        shutil.rmtree(venv, ignore_errors=True)

    f2p, p2p = split_tests(before, after)
    if not f2p:
        log(f"  #{pr['number']}: no FAIL_TO_PASS tests (before={len(before)}, after={len(after)}), skip")
        return None
    issue_no = pr["closingIssuesReferences"][0]["number"]
    issue = _gh_json(["issue", "view", str(issue_no), "-R", repo_of(base), "--json", "title,body,labels"])
    labels = {l["name"] for l in issue.get("labels", [])}
    log(f"  #{pr['number']}: OK  f2p={len(f2p)} p2p={len(p2p)}")
    return {
        "id": f"replay-{pr['number']}",
        "repo": repo_of(base),
        "type": "feature" if "enhancement" in labels else "bugfix",
        "title": issue["title"],
        "description": (issue.get("body") or "").strip()[:6000] or issue["title"],
        "replay": {
            "issue": issue_no, "fix_pr": pr["number"], "fix_sha": fix_sha, "base_sha": base_sha,
            "merged_at": pr["mergedAt"], "test_files": test_files, "fail_to_pass": f2p, "pass_to_pass": p2p,
        },
    }


def repo_of(base: Path) -> str:
    url = _git(["remote", "get-url", "origin"], cwd=base)
    return re.sub(r"(\.git)?$", "", url.split("github.com/")[-1])


REPLAY_RULES = [
    "This is a snapshot of the repository from when the issue was open. Fix the issue in the source code.",
    "Do not look for or reconstruct the project's own fix; solve it from the issue and the code.",
    "Your change will be checked with the project's own tests. Run the tests most relevant to your change.",
]


def build(repo: str, since: str, want: int, workdir: Path, setup: list[str], out: Path,
          max_candidates: int = 25, log=print) -> list[dict[str, Any]]:
    workdir = workdir.expanduser().resolve()
    base = ensure_base(workdir, repo)
    found: list[dict[str, Any]] = []
    if out.exists():  # resume: keep tasks already validated into this file, don't redo them
        found = (yaml.safe_load(out.read_text()) or {}).get("tasks", [])
    done = {t["replay"]["fix_pr"] for t in found}
    candidates = [p for p in discover(repo, since) if p["number"] not in done]
    log(f"{len(candidates)} candidate PRs since {since}; validating up to {max_candidates}")
    for pr in candidates[:max_candidates]:
        if len(found) >= want:
            break
        task = validate(base, workdir, pr, setup, log)
        if task:
            found.append(task)
            out.write_text(yaml.safe_dump({"setup": setup, "rules": REPLAY_RULES, "tasks": found},
                                          sort_keys=False, allow_unicode=True, width=120))
        if len(found) >= want:
            break
    return found


# ---------------------------------------------------------------- score

def score(tasks_file: Path, log_path: Path, workdir: Path, out: Path, log=print) -> list[dict[str, Any]]:
    tasks = {t["id"]: t for t in yaml.safe_load(tasks_file.read_text())["tasks"]}
    workdir = workdir.expanduser().resolve()
    scored = []
    for line in log_path.read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        t = tasks.get(r["task_id"])
        if not t or "replay" not in t:
            continue
        rp = t["replay"]
        repo_dir = workdir / t["repo"].replace("/", "__")
        snap, venv = repo_dir / r["task_id"], repo_dir / "venvs" / r["task_id"]
        r["agent_outcome"] = r["outcome"]
        if not snap.exists() or not (venv / "bin" / "python").exists():
            r["outcome"] = "not_scored"
        else:
            write_gold_tests(repo_dir / "base", rp["fix_sha"], rp["test_files"], snap)
            results = run_tests(snap, venv, [*rp["fail_to_pass"], *rp["pass_to_pass"]])
            r["f2p_passed"] = sum(results.get(x) == "PASSED" for x in rp["fail_to_pass"])
            r["f2p_total"] = len(rp["fail_to_pass"])
            r["p2p_passed"] = sum(results.get(x) == "PASSED" for x in rp["pass_to_pass"])
            r["p2p_total"] = len(rp["pass_to_pass"])
            r["outcome"] = "resolved" if is_resolved(results, rp["fail_to_pass"], rp["pass_to_pass"]) else "unresolved"
            _git(["checkout", "--", "."], cwd=snap, check=False)  # put the agent's own test edits back
        log(f"{r['task_id']}: {r['outcome']} (agent said {r['agent_outcome']})")
        scored.append(r)
    out.write_text("".join(json.dumps(r) + "\n" for r in scored))
    return scored
