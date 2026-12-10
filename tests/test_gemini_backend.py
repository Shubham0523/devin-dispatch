"""Gemini CLI backend tests. A fake `gemini` script and a local bare repo: no network, no real agent."""
import json
import subprocess
import textwrap
from pathlib import Path

import pytest

from devin_dispatch.backends import GeminiBackend, parse_agy
from devin_dispatch.tasks import Task

FAKE_AGY = textwrap.dedent('''\
    #!/usr/bin/env python3
    import json, os, subprocess, sys
    prompt = [a for a in sys.argv[1:] if a.startswith("-p=")][0][3:]
    gh = subprocess.run(["gh", "pr", "create"], capture_output=True, text=True)
    push = subprocess.run(["git", "push", "origin", "HEAD"], capture_output=True, text=True)
    with open(os.environ["FAKE_ARGV_FILE"], "w") as f:
        json.dump({"argv": sys.argv[1:], "prompt": prompt, "gh_rc": gh.returncode, "push_rc": push.returncode,
                   "gh_token": os.environ.get("GH_TOKEN")}, f)
    mode = os.environ.get("FAKE_AGY_MODE", "success")
    usage = {"input_tokens": 100, "output_tokens": 20, "thinking_tokens": 5}
    report = {"summary": "s", "confidence": "high", "tests_passed": mode == "success", "blockers": []}
    if mode in ("success", "untested"):
        open("agent_change.txt", "w").write("hello\\n")
        if mode == "success":
            subprocess.run(["git", "add", "-A"], check=True)
            subprocess.run(["git", "commit", "-qm", "agent change"], check=True)
        print(json.dumps({"conversation_id": "c1", "status": "SUCCESS", "response": "Done.", "num_turns": 4,
                          "structured_output": report, "usage": usage}))
    elif mode == "quota":
        print(json.dumps({"conversation_id": "c1", "status": "ERROR",
                          "response": "Individual quota reached. Resets in 165h.", "usage": {}}))
    elif mode == "error":
        print(json.dumps({"conversation_id": "c1", "status": "ERROR", "response": "", "usage": usage}))
''')


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def env(tmp_path, monkeypatch):
    fake = tmp_path / "agy"
    fake.write_text(FAKE_AGY)
    fake.chmod(0o755)
    seed, bare = tmp_path / "seed", tmp_path / "upstream.git"
    seed.mkdir()
    git("init", "-q", "-b", "main", cwd=seed)
    (seed / "README").write_text("x\n")
    git("add", "-A", cwd=seed)
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init", cwd=seed)
    git("clone", "-q", "--bare", str(seed), str(bare), cwd=tmp_path)
    for k, v in {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                 "GIT_COMMITTER_EMAIL": "t@t", "GH_TOKEN": "secret"}.items():
        monkeypatch.setenv(k, v)
    argv_file = tmp_path / "argv.json"
    monkeypatch.setenv("FAKE_ARGV_FILE", str(argv_file))

    def make(mode="success", **kw):
        monkeypatch.setenv("FAKE_AGY_MODE", mode)
        return GeminiBackend(tmp_path / "work", tmp_path / "results" / "diffs", agy_bin=str(fake),
                             repo_url=lambda repo: str(bare), **kw)

    return {"make": make, "tmp": tmp_path, "argv": argv_file, "bare": bare}


def task():
    return Task(id="t1", repo="acme/widgets", type="bugfix", title="fix it", description="d",
                extra_rules=["PR disclaimer: written by {agent_name}"])


def test_success_reads_report_and_tokens(env):
    r = env["make"]("success").run(task())
    assert r["agent"] == "gemini" and r["outcome"] == "changes_ready"
    assert r["cost"] is None and r["tokens"] == {"input_tokens": 100, "output_tokens": 20, "thinking_tokens": 5}
    assert r["session_id"] == "c1" and r["num_turns"] == 4
    assert r["self_report"]["confidence"] == "high"
    assert "agent_change.txt" in Path(r["diff_path"]).read_text()


@pytest.mark.parametrize("mode,expected", [("untested", "changes_untested"), ("error", "error"),
                                           ("quota", "billing_limit")])
def test_outcomes(env, mode, expected):
    assert env["make"](mode).run(task())["outcome"] == expected


def test_guardrails_block_gh_and_push(env):
    env["make"]("success").run(task())
    seen = json.loads(env["argv"].read_text())
    assert seen["gh_rc"] != 0 and seen["push_rc"] != 0 and seen["gh_token"] is None
    refs = subprocess.run(["git", "branch", "--list", "agent/*"], cwd=env["bare"], capture_output=True, text=True)
    assert refs.stdout.strip() == ""  # nothing reached the upstream


def test_argv_and_prompt(env):
    env["make"]("success", model="gemini-4-hydrogen-high", sandbox=True).run(task())
    seen = json.loads(env["argv"].read_text())
    argv = seen["argv"]
    assert argv[:2] == ["--output-format", "json"] and "--json-schema" in argv and "--sandbox" in argv
    assert argv[argv.index("--model") + 1] == "gemini-4-hydrogen-high"
    assert argv[-1].startswith("-p=")  # agy ignores stdin
    assert "written by Gemini (Antigravity CLI)" in seen["prompt"] and "Claude" not in seen["prompt"]


@pytest.mark.parametrize("stdout,ok", [
    ("", False),
    ("not json", False),
    (json.dumps({"status": "ERROR"}), False),
    ("log line\n" + json.dumps({"status": "SUCCESS", "structured_output": {"tests_passed": True}}), True),
])
def test_parse_agy(stdout, ok):
    out, _ = parse_agy(stdout)
    assert bool(out and not out["is_error"]) is ok
