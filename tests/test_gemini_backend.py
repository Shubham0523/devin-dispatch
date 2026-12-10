"""Gemini CLI backend tests. A fake `gemini` script and a local bare repo: no network, no real agent."""
import json
import subprocess
import textwrap
from pathlib import Path

import pytest

from devin_dispatch.backends import GEMINI_REPORT_RULE, GeminiBackend, parse_gemini
from devin_dispatch.tasks import Task

FAKE_GEMINI = textwrap.dedent('''\
    #!/usr/bin/env python3
    import json, os, shutil, subprocess, sys
    prompt = sys.stdin.read()
    gh = subprocess.run(["gh", "pr", "create"], capture_output=True, text=True)
    push = subprocess.run(["git", "push", "origin", "HEAD"], capture_output=True, text=True)
    with open(os.environ["FAKE_ARGV_FILE"], "w") as f:
        json.dump({"argv": sys.argv[1:], "prompt": prompt, "gh_rc": gh.returncode, "push_rc": push.returncode,
                   "gh_token": os.environ.get("GH_TOKEN")}, f)
    mode = os.environ.get("FAKE_GEMINI_MODE", "success")
    stats = {"models": {"gemini-x": {"tokens": {"prompt": 100, "candidates": 20}},
                        "gemini-y": {"tokens": {"prompt": 5, "candidates": 1}}}}
    report = {"summary": "s", "confidence": "high", "tests_passed": mode == "success", "blockers": []}
    if mode in ("success", "untested"):
        open("agent_change.txt", "w").write("hello\\n")
        if mode == "success":
            subprocess.run(["git", "add", "-A"], check=True)
            subprocess.run(["git", "commit", "-qm", "agent change"], check=True)
        print("Loaded cached credentials.")  # gemini prints chatter before the JSON
        print(json.dumps({"response": "Done.\\n" + json.dumps(report), "stats": stats}))
    elif mode == "error":
        print(json.dumps({"error": {"type": "ApiError", "message": "quota"}}))
''')


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def env(tmp_path, monkeypatch):
    fake = tmp_path / "gemini"
    fake.write_text(FAKE_GEMINI)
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
        monkeypatch.setenv("FAKE_GEMINI_MODE", mode)
        return GeminiBackend(tmp_path / "work", tmp_path / "results" / "diffs", gemini_bin=str(fake),
                             repo_url=lambda repo: str(bare), **kw)

    return {"make": make, "tmp": tmp_path, "argv": argv_file, "bare": bare}


def task():
    return Task(id="t1", repo="acme/widgets", type="bugfix", title="fix it", description="d",
                extra_rules=["PR disclaimer: written by {agent_name}"])


def test_success_reads_report_and_tokens(env):
    r = env["make"]("success").run(task())
    assert r["agent"] == "gemini" and r["outcome"] == "changes_ready"
    assert r["cost"] is None and r["tokens"] == {"prompt": 105, "candidates": 21}
    assert r["self_report"]["confidence"] == "high"
    assert "agent_change.txt" in Path(r["diff_path"]).read_text()


@pytest.mark.parametrize("mode,expected", [("untested", "changes_untested"), ("error", "error")])
def test_outcomes(env, mode, expected):
    assert env["make"](mode).run(task())["outcome"] == expected


def test_guardrails_block_gh_and_push(env):
    env["make"]("success").run(task())
    seen = json.loads(env["argv"].read_text())
    assert seen["gh_rc"] != 0 and seen["push_rc"] != 0 and seen["gh_token"] is None
    refs = subprocess.run(["git", "branch", "--list", "agent/*"], cwd=env["bare"], capture_output=True, text=True)
    assert refs.stdout.strip() == ""  # nothing reached the upstream


def test_argv_and_prompt(env):
    env["make"]("success", model="gemini-2.5-pro", sandbox=True).run(task())
    seen = json.loads(env["argv"].read_text())
    assert seen["argv"][:4] == ["--output-format", "json", "--approval-mode", "yolo"]
    assert "--sandbox" in seen["argv"] and seen["argv"][seen["argv"].index("--model") + 1] == "gemini-2.5-pro"
    assert "written by Gemini CLI" in seen["prompt"] and GEMINI_REPORT_RULE in seen["prompt"]
    assert "Claude" not in seen["prompt"]


@pytest.mark.parametrize("stdout,report", [
    ("", None),
    ("not json", None),
    (json.dumps({"response": "no report here"}), None),
    (json.dumps({"response": 'x\n```{"tests_passed": true, "summary": "s"}```'}), {"tests_passed": True, "summary": "s"}),
])
def test_parse_gemini(stdout, report):
    out, _ = parse_gemini(stdout)
    assert (out or {}).get("structured_output") == report
