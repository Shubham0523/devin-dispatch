"""Claude Code backend tests. A fake `claude` script and a local bare repo: no network, no real agent."""
import json
import os
import signal
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from devin_dispatch.backends import (
    ALLOWED_TOOLS, DISALLOWED_TOOLS, ClaudeCodeBackend, checks_note, classify_claude, project_checks, quote_hint,
)
from devin_dispatch.report import summarise, to_markdown
from devin_dispatch.runner import run_all
from devin_dispatch.tasks import Task, load_tasks

FAKE_CLAUDE = textwrap.dedent('''\
    #!/usr/bin/env python3
    import json, os, subprocess, sys, time
    prompt = sys.stdin.read()
    with open(os.environ["FAKE_ARGV_FILE"], "w") as f:
        json.dump({"argv": sys.argv[1:], "prompt": prompt, "cwd": os.getcwd(), "pid": os.getpid(), "path": os.environ["PATH"],
                   "pnpm": os.environ.get("pnpm_config_pm_on_fail")}, f)
    mode = os.environ.get("FAKE_CLAUDE_MODE", "success")
    base = {"type": "result", "subtype": "success", "is_error": False, "result": "done",
            "total_cost_usd": 0.42, "num_turns": 7, "session_id": "sess-1"}
    if mode == "hang":
        print(json.dumps({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 100, "output_tokens": 20}}}), flush=True)
        print(json.dumps({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 100, "output_tokens": 20}}}), flush=True)
        print(json.dumps({"type": "assistant", "message": {"id": "m2", "usage": {"input_tokens": 50, "output_tokens": 5}}}), flush=True)
        time.sleep(60)
    if mode == "slow":
        use = [{"type": "tool_use", "name": "Bash", "input": {"command": "ls"}},
               {"type": "tool_use", "name": "Edit", "input": {"file_path": "/secret/widget.py"}}]
        print(json.dumps({"type": "assistant", "message": {"id": "m1", "content": use, "usage": {"output_tokens": 3}}}), flush=True)
        time.sleep(1.5)
        mode = "success"
    if mode in ("placeholders", "placeholders_and_work"):
        os.mkdir(".claude")
        for name in (".bashrc", ".claude/settings.json"):
            open(name, "w").close()
            os.chmod(name, 0o444)
        if mode == "placeholders_and_work":
            open("__init__.py", "w").close()
    if mode in ("success", "untested"):
        open("agent_change.txt", "w").write("hello\\n")
        if mode == "success":
            subprocess.run(["git", "add", "-A"], check=True)
            subprocess.run(["git", "commit", "-qm", "agent change"], check=True)
        base["structured_output"] = {"summary": "s", "confidence": "high", "tests_passed": mode == "success", "blockers": []}
    elif mode == "blocked":
        base["structured_output"] = {"summary": "s", "confidence": "low", "tests_passed": False, "blockers": ["unclear spec"]}
    elif mode == "budget":
        base.update(subtype="error_max_budget_usd", is_error=True)
    elif mode == "error":
        base.update(is_error=True, result="boom")
    elif mode == "limit":
        base.update(is_error=True, result="You've hit your 5-hour limit · resets 9:10am")
    elif mode == "garbage":
        print("not json"); sys.exit(1)
    print(json.dumps(base))
''')


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def env(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "claude"
    fake.write_text(FAKE_CLAUDE)
    fake.chmod(0o755)
    # local "upstream" with one commit, cloned like a GitHub repo would be
    seed, bare = tmp_path / "seed", tmp_path / "upstream.git"
    seed.mkdir()
    git("init", "-q", "-b", "main", cwd=seed)
    git("config", "user.email", "t@t", cwd=seed)
    git("config", "user.name", "t", cwd=seed)
    (seed / "README").write_text("x\n")
    git("add", "-A", cwd=seed)
    git("commit", "-qm", "init", cwd=seed)
    git("clone", "-q", "--bare", str(seed), str(bare), cwd=tmp_path)
    for k, v in {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}.items():
        monkeypatch.setenv(k, v)
    argv_file = tmp_path / "argv.json"
    monkeypatch.setenv("FAKE_ARGV_FILE", str(argv_file))

    def make(mode="success", **kw):
        monkeypatch.setenv("FAKE_CLAUDE_MODE", mode)
        return ClaudeCodeBackend(tmp_path / "work", tmp_path / "results" / "diffs", claude_bin=str(fake),
                                 repo_url=lambda repo: str(bare), **kw)

    return {"make": make, "tmp": tmp_path, "argv": argv_file}


def task(id="t1", **kw):
    return Task(id=id, repo="acme/widgets", type="bugfix", title="fix it", description="d",
                extra_rules=["PR disclaimer: written by {agent_name}"], **kw)


def test_success_produces_branch_diff_and_usd_cost(env):
    r = env["make"]("success").run(task())
    assert r["outcome"] == "changes_ready"
    assert r["agent"] == "claude-code" and r["cost"] == 0.42 and r["cost_unit"] == "USD"
    assert r["branch"] == "agent/t1" and r["num_turns"] == 7
    assert "agent_change.txt" in Path(r["diff_path"]).read_text()
    assert "1 file changed" in r["diff_stat"]


def test_a_task_can_start_from_another_branch(env):
    bare = env["tmp"] / "upstream.git"
    git("branch", "dev", "main", cwd=bare)
    seed = env["tmp"] / "seed"
    git("checkout", "-qb", "dev", cwd=seed)
    (seed / "only_on_dev").write_text("x\n")
    git("add", "-A", cwd=seed)
    git("commit", "-qm", "dev work", cwd=seed)
    git("push", "-q", str(bare), "dev", cwd=seed)

    r = env["make"]("success").run(task(branch="dev"))
    assert r["outcome"] == "changes_ready"
    assert "1 file changed" in r["diff_stat"]  # measured against dev, not the default branch
    assert (env["tmp"] / "work" / "acme__widgets" / "t1" / "only_on_dev").exists()
    assert "Base branch: dev" in task(branch="dev").to_prompt("claude-code")
    assert "Base branch" not in task().to_prompt("claude-code")


def test_uncommitted_changes_are_committed_and_marked_untested(env):
    r = env["make"]("untested").run(task())
    assert r["outcome"] == "changes_untested"
    log = subprocess.run(["git", "log", "-1", "--format=%s"], cwd=env["tmp"] / "work" / "acme__widgets" / "t1",
                         capture_output=True, text=True).stdout
    assert "uncommitted changes left by claude-code" in log


def test_sandbox_placeholders_are_not_committed_as_work(env):
    r = env["make"]("placeholders").run(task())
    assert r["outcome"] not in ("changes_ready", "changes_untested") and not r.get("diff_path")

    r = env["make"]("placeholders_and_work").run(task(id="t2"))
    diff = Path(r["diff_path"]).read_text()
    assert "__init__.py" in diff
    assert ".bashrc" not in diff and "settings.json" not in diff


@pytest.mark.parametrize("mode,expected", [
    ("blocked", "needs_human"), ("budget", "budget_exceeded"), ("error", "error"), ("garbage", "error"),
])
def test_outcomes_without_changes(env, mode, expected):
    assert env["make"](mode).run(task())["outcome"] == expected


def test_timeout_kills_agent(env):
    r = env["make"]("hang", timeout_seconds=1).run(task())
    assert r["outcome"] == "timeout"
    # cost is unknown, not zero; tokens streamed before the kill are kept (duplicate message ids counted once)
    assert r["cost"] is None and r["tokens"] == {"input_tokens": 150, "output_tokens": 25}


def test_long_run_reports_progress_without_losing_output(env, capfd):
    backend = env["make"]("slow", timeout_seconds=30)
    backend.progress_seconds = 0.4
    r = backend.run(task())
    assert r["outcome"] == "changes_ready" and r["cost"] == 0.42
    assert r["tokens"] == {"output_tokens": 3}  # streamed before the first progress line, counted once
    # goes to stderr, so output piped from stdout stays clean; names the file but not the folder it is in
    out, err = capfd.readouterr()
    assert out == "" and "t1: claude-code is working" in err
    assert "2 steps, latest: Edit widget.py" in err and "/secret/" not in err


def test_summary_says_why_setup_failed(env):
    from devin_dispatch.cli import run_summary
    r = env["make"]("success", setup=["echo 'no such package' >&2; exit 3"]).run(task())
    assert run_summary(r).splitlines()[1].endswith("no such package")


def test_failed_setup_shows_the_reason_printed_on_stdout(env):
    r = env["make"]("success", setup=["echo 'npm warn unknown config' >&2; echo 'ERR no lockfile'; exit 1"]).run(task())
    assert r["error"].endswith("npm warn unknown config\nERR no lockfile")


def test_stopping_devin_dispatch_stops_its_agent(env, tmp_path):
    env["make"]("hang")  # writes the settings the fake agent reads
    script = tmp_path / "cli.py"
    script.write_text(textwrap.dedent(f"""\
        from devin_dispatch import cli
        real = cli.ClaudeCodeBackend
        cli.ClaudeCodeBackend = lambda *a, **kw: real(*a, **kw, claude_bin={str(tmp_path / "bin" / "claude")!r},
                                                      repo_url=lambda repo: {str(tmp_path / "upstream.git")!r})
        cli.app()
    """))
    tasks = tmp_path / "tasks.yaml"
    tasks.write_text("tasks: [{id: t1, repo: acme/widgets, type: bugfix, title: t, description: d}]")
    run = subprocess.Popen([sys.executable, str(script), "run", str(tasks), "--agent", "claude-code", "--no-known",
                            "--workdir", str(tmp_path / "work"), "--log", str(tmp_path / "log.jsonl")])
    try:
        for _ in range(100):
            if env["argv"].exists() and env["argv"].read_text():
                break
            time.sleep(0.1)
        agent = json.loads(env["argv"].read_text())["pid"]
        os.kill(agent, 0)  # running
        run.terminate()
        assert run.wait(timeout=10) == 128 + signal.SIGTERM
        for _ in range(50):
            try:
                os.kill(agent, 0)
            except ProcessLookupError:
                return
            time.sleep(0.1)
        os.kill(agent, signal.SIGKILL)
        pytest.fail("the agent was left running")
    finally:
        run.kill()


def test_existing_worktree_is_not_overwritten(env):
    backend = env["make"]("success")
    backend.run(task())
    marker = env["tmp"] / "work" / "acme__widgets" / "t1" / "agent_change.txt"
    r = backend.run(task())
    assert r["outcome"] == "dispatch_failed" and "already exists" in r["error"]
    assert marker.read_text() == "hello\n"


def test_failed_setup_stops_before_agent(env):
    r = env["make"]("success", setup=["exit 3"]).run(task())
    assert r["outcome"] == "setup_failed"
    assert not env["argv"].exists()


def test_an_unquoted_venv_path_with_a_space_says_how_to_fix_it():
    spaced, plain = Path("/work/my projects/venv"), Path("/work/venv")
    assert '"$VENV/bin/..."' in quote_hint(["$VENV/bin/python -m pytest"], spaced)
    assert quote_hint(['"$VENV/bin/python" -m pytest'], spaced) == ""
    assert quote_hint(["$VENV/bin/python -m pytest"], plain) == ""


@pytest.mark.parametrize("cmd", [
    "no-such-test-runner tests",
    "echo \"ImportError while loading conftest 'tests/conftest.py'.\"; exit 4",
    "echo '/venv/bin/python: No module named pytest'; exit 1",
])
def test_a_test_runner_that_cannot_start_stops_before_the_agent(env, cmd):
    r = env["make"]("success").run(task(verify=["true", cmd]))
    assert r["outcome"] == "setup_failed" and "cannot start" in r["error"] and cmd in r["error"]
    assert not env["argv"].exists() and r["cost"] == 0


def test_failures_the_agent_could_fix_do_not_stop_it(env):
    missing_file = "test -f agent_change.txt || { echo 'ERROR: file or directory not found: tests/new.py'; exit 4; }"
    r = env["make"]("success").run(task(verify=[missing_file, "echo 'a.py:3 bad style'; exit 1"]))
    assert env["argv"].exists() and r["outcome"] != "setup_failed"


def test_setup_and_agent_get_venv_outside_worktree(env):
    env["make"]("success", setup=['test -n "$VENV" && mkdir -p "$VENV/bin"']).run(task())
    seen = json.loads(env["argv"].read_text())
    venv = env["tmp"] / "work" / "acme__widgets" / "venvs" / "t1"
    assert seen["path"].startswith(str(venv / "bin"))
    assert not Path(seen["cwd"], "venvs").exists()


def test_tool_permissions_and_prompt(env):
    env["make"]("success", budget_usd=1.5).run(task(max_budget_usd=0.75))
    seen = json.loads(env["argv"].read_text())
    argv = seen["argv"]
    allowed = argv[argv.index("--allowedTools") + 1: argv.index("--disallowedTools")]
    assert allowed == ALLOWED_TOOLS
    assert all(t in argv for t in DISALLOWED_TOOLS)
    assert "Bash(git push:*)" not in allowed and "Bash(gh:*)" not in allowed
    assert argv[argv.index("--max-budget-usd") + 1] == "0.75"  # per-task cap wins
    assert "Do not push and do not open a pull request" in seen["prompt"]
    assert "Open one pull request" not in seen["prompt"]
    assert "written by Claude Code" in seen["prompt"]
    assert "Devin" not in seen["prompt"]


def test_claude_results_never_mention_the_other_agent(env, tmp_path):
    log = tmp_path / "r.jsonl"
    run_all(env["make"]("success"), [task()], log)
    row = json.loads(log.read_text())
    text = json.dumps({k: v for k, v in row.items() if k != "diff_path"})  # paths contain the test's own name
    assert row["agent"] == "claude-code" and "devin" not in text.lower()


def test_mixed_log_reports_agents_separately():
    rows = [
        {"task_id": "a", "task_type": "docs", "outcome": "pr_opened", "acus_consumed": 3, "pull_requests": []},
        {"task_id": "b", "task_type": "docs", "outcome": "changes_ready", "agent": "claude-code", "cost": 0.5,
         "cost_unit": "USD", "pull_requests": []},
    ]
    s = summarise(rows)
    assert s["devin"]["overall"]["cost"] == 3 and s["claude-code"]["overall"]["cost"] == 0.5
    md = to_markdown(s)
    assert "## devin" in md and "## claude-code" in md and "Cost (ACU)" in md and "Cost (USD)" in md


def test_a_run_stopped_by_the_usage_limit_can_simply_be_run_again(env, tmp_path):
    log = tmp_path / "log.jsonl"
    [r] = run_all(env["make"]("limit"), [task()], log)
    assert r["outcome"] == "billing_limit" and "5-hour limit" in r["error"]
    [r] = run_all(env["make"]("success"), [task()], log)
    assert r["outcome"] not in {"billing_limit", "dispatch_failed"} and r["diff_stat"]
    assert run_all(env["make"]("success"), [task()], log) == []  # now it does have a result


@pytest.mark.parametrize("out,has_diff,expected", [
    (None, False, "error"),
    ({"is_error": True, "subtype": "error_max_budget_usd"}, False, "budget_exceeded"),
    ({"is_error": True, "subtype": "error_max_budget_usd"}, True, "changes_untested"),
    ({"structured_output": {"tests_passed": True}}, True, "changes_ready"),
    ({"structured_output": {"tests_passed": False}}, True, "changes_untested"),
    ({"structured_output": {"blockers": ["x"]}}, False, "needs_human"),
    ({"structured_output": {"blockers": []}}, False, "no_changes"),
])
def test_classify_claude(out, has_diff, expected):
    assert classify_claude(out, has_diff) == expected


def test_agent_name_placeholder_in_task_file(tmp_path):
    f = tmp_path / "t.yaml"
    f.write_text("rules: ['Written by {agent_name}']\ntasks:\n  - {id: a, repo: a/b, type: docs, title: t, description: d}\n")
    t = load_tasks(f)[0]
    assert "Written by Devin" in t.to_prompt("devin") and "Written by Claude Code" in t.to_prompt("claude-code")


@pytest.mark.parametrize("mode", ["success", "untested"])
def test_setup_artifacts_stay_out_of_the_diff(env, mode):
    # `pip install -e .` writes egg-info; `uv sync` can rewrite a tracked lockfile. Neither is the agent's work,
    # whether the agent commits with `git add -A` itself (success) or leaves the commit to the harness (untested).
    setup = ["mkdir -p pkg.egg-info && echo meta > pkg.egg-info/PKG-INFO && echo y >> README"]
    r = env["make"](mode, setup=setup).run(task())
    diff = Path(r["diff_path"]).read_text()
    assert "agent_change.txt" in diff
    assert "egg-info" not in diff and "README" not in diff
    assert r["setup_modified"] == ["README"]


def test_sandbox_flag_passes_network_allowlist(env):
    env["make"]("success", sandbox_domains=["pypi.org"]).run(task())
    argv = json.loads(env["argv"].read_text())["argv"]
    sb = json.loads(argv[argv.index("--settings") + 1])["sandbox"]
    assert sb["enabled"] and sb["failIfUnavailable"] and not sb["allowUnsandboxedCommands"]
    assert sb["network"]["allowedDomains"] == ["pypi.org"]


def test_sandboxed_agent_does_not_switch_pnpm_version(env):
    # switching takes a lock in /tmp that the sandbox blocks, so every `pnpm <script>` failed
    check = ['test -z "$pnpm_config_pm_on_fail"']  # setup and verify keep the repo's pinned pnpm
    for name, kw, want in (("on", {"sandbox_domains": []}, "ignore"), ("off", {}, None)):
        t = task(verify=check)
        t.id = name
        assert env["make"]("success", setup=check, **kw).run(t)["outcome"] == "verified"
        assert json.loads(env["argv"].read_text())["pnpm"] == want


def test_no_sandbox_by_default(env):
    env["make"]("success").run(task())
    assert "--settings" not in json.loads(env["argv"].read_text())["argv"]


# --- harness verification: the project's commands, not the agent's word, decide the outcome

def test_verify_pass_marks_verified_and_claim_correct(env):
    r = env["make"]("success").run(task(verify=["test -f agent_change.txt"]))
    assert r["outcome"] == "verified" and r["verification"]["passed"] is True and r["claim"] == "correct"


def test_verify_fail_catches_an_overclaim(env):
    r = env["make"]("success").run(task(verify=["true", "exit 4", "echo never"]))
    assert r["outcome"] == "verify_failed" and r["claim"] == "overclaim"
    assert [c["rc"] for c in r["verification"]["commands"]] == [0, 4, 0]  # every command runs, for the baseline


def test_verify_skipped_without_changes(env):
    r = env["make"]("blocked").run(task(verify=["exit 1"]))
    assert r["outcome"] == "needs_human" and r["verification"] is None and r["claim"] is None


def test_allow_local_binding_in_sandbox(env):
    env["make"]("success", sandbox_domains=[], allow_local=True).run(task())
    argv = json.loads(env["argv"].read_text())["argv"]
    net = json.loads(argv[argv.index("--settings") + 1])["sandbox"]["network"]
    assert net == {"allowedDomains": [], "allowLocalBinding": True}


def test_pre_existing_failures_do_not_count_against_the_agent(env):
    # red before and after, same failing test: the change added nothing broken
    r = env["make"]("success").run(task(verify=['echo "FAILED tests/t.py::old"; exit 1']))
    v = r["verification"]
    assert r["outcome"] == "verified" and v["mode"] == "no_new_failures"
    assert v["baseline_failures"] == 1 and v["new_failures"] == []


def test_a_new_failure_is_caught_against_the_baseline(env):
    cmd = 'echo "FAILED tests/t.py::old"; test -f agent_change.txt && echo "FAILED tests/t.py::new"; exit 1'
    r = env["make"]("success").run(task(verify=[cmd]))
    assert r["outcome"] == "verify_failed" and r["verification"]["new_failures"] == ["tests/t.py::new"]
    wt = env["tmp"] / "work" / "acme__widgets" / "t1"
    assert (wt / "agent_change.txt").exists()  # the agent's work is put back after the baseline run


@pytest.mark.parametrize("out,expected", [
    ("FAILED tests/a.py::t1 - assert\nERROR tests/b.py::t2", {"tests/a.py::t1", "tests/b.py::t2"}),
    (" FAIL  tests/x.test.ts > suite > case\n", {"tests/x.test.ts > suite > case"}),
    ("✖ parseEnv drops a comment (3.1ms)\n✖ failing tests:\n", {"parseEnv drops a comment"}),
    ("FAIL: a check\nPASS: other\n", {"a check"}),
    ("test ops::tests::min_u64 ... FAILED\ntest ops::tests::ok ... ok\n", {"ops::tests::min_u64"}),
    ("--- FAIL: TestParse (0.00s)\n", {"TestParse"}),
])
def test_failing_tests_parses_common_runners(out, expected):
    from devin_dispatch.backends import failing_tests
    assert failing_tests(out) == expected


def test_proof_finds_the_test_that_fails_on_the_original_code(env):
    cmd = 'test -f agent_change.txt || { echo "FAILED tests/t.py::new"; exit 1; }'
    r = env["make"]("success").run(task(verify=[cmd]))
    assert r["outcome"] == "verified"
    assert r["verification"]["proof"] == {"proven": True, "tests": ["tests/t.py::new"]}
    assert (env["tmp"] / "work" / "acme__widgets" / "t1" / "agent_change.txt").exists()  # restored


def test_green_suite_without_a_failing_test_is_unproven(env):
    r = env["make"]("success").run(task(verify=["true"]))
    proof = r["verification"]["proof"]
    assert r["outcome"] == "verified" and proof["proven"] is False and "check by hand" in proof["note"]


def test_a_failure_that_does_not_repeat_is_flaky_not_new(env, tmp_path):
    runs = tmp_path / "runs"
    cmd = f'echo x >> {runs}; test $(wc -l < {runs}) -ne 2 || {{ echo "FAILED tests/t.py::flaky"; exit 1; }}'
    # the check before the agent passes, after-run fails, baseline passes, the re-run passes: flaky, not a regression
    r = env["make"]("success").run(task(verify=[cmd]))
    v = r["verification"]
    assert r["outcome"] == "verified" and v["flaky"] == ["tests/t.py::flaky"] and v["new_failures"] == []



def test_proof_ignores_unrelated_tests_that_flip_by_chance():
    from devin_dispatch.backends import proof_tests
    old = "FAILED tests/unit/cost/test_dispatch.py::t[a]\nFAILED tests/unit/test_router.py::flaky\n"
    assert proof_tests(old, "", ["litellm/cost.py", "tests/unit/cost/test_dispatch.py"]) == \
        ["tests/unit/cost/test_dispatch.py::t[a]"]
    vitest_old = " FAIL  mcp/dependencies.test.ts > suite > case\n FAIL  other.test.ts > x\n"
    assert proof_tests(vitest_old, "", ["mcp/dependencies.ts", "mcp/dependencies.test.ts"]) == \
        ["mcp/dependencies.test.ts > suite > case"]
    # plain-sentence names (shell test scripts) carry no path: kept
    assert proof_tests("FAIL: the go-ahead is kept\n", "", ["forge.yml", "tests/forge-contract.sh"]) == \
        ["the go-ahead is kept"]
    # a test title can start with a dotted word that is no file
    assert proof_tests("✖ where.or keeps the value (18.3ms)\n✖ other.test.js (2ms)\n", "", ["lib/a.js", "test/or.test.js"]) == \
        ["where.or keeps the value"]
    # no test files touched (e.g. a scripted check): keep everything
    assert proof_tests("FAIL: a check\n", "", ["src/x.sh"]) == ["a check"]


def test_failing_tests_reads_bun_test_output():
    from devin_dispatch.backends import failing_tests
    out = "(pass) ok one [2.00ms]\n(fail) starting at the exact due time skips today [3393.55ms]\n(fail) no timing\n"
    assert failing_tests(out) == {"starting at the exact due time skips today", "no timing"}


def test_task_env_reaches_setup_agent_and_verify(env):
    t = task(env={"NODE_OPTIONS": "--require $VENV/x.cjs"}, verify=['test "$NODE_OPTIONS" = "--require $VENV/x.cjs"'])
    for kw in ({}, {"sandbox_domains": []}):
        t.id = f"env{len(kw)}"
        r = env["make"]("success", setup=['test "$NODE_OPTIONS" = "--require $VENV/x.cjs"'], **kw).run(t)
        assert r["outcome"] == "verified"
        argv = json.loads(env["argv"].read_text())["argv"]
        settings = json.loads(argv[argv.index("--settings") + 1])
        assert settings["env"]["NODE_OPTIONS"].endswith(f"venvs/{t.id}/x.cjs")
        assert ("sandbox" in settings) == bool(kw)  # adding env must not drop the sandbox


def test_jest_failures_are_parsed():
    from devin_dispatch.backends import failing_tests
    out = ("PASS server/a.test.js\nFAIL server/pptx/images.test.js\n  ● Test suite failed to run\n\n"
           "FAIL server/b.test.js (5.2 s)\n  ● FlowExecutor › finds a key\n\n    expect(received)\n")
    assert failing_tests(out) == {"server/pptx/images.test.js", "server/b.test.js", "FlowExecutor › finds a key"}


def test_deno_failures_are_parsed():
    from devin_dispatch.backends import failing_tests
    out = ("engine: a run settles ... ok (2ms)\ncatalog cache hits respect the mode ... FAILED (4ms)\n"
           "FAILED | 221 passed (22 steps) | 1 failed (3s)\n")
    assert "catalog cache hits respect the mode" in failing_tests(out)
    assert "engine: a run settles" not in failing_tests(out)
    assert not {n for n in failing_tests(out) if "221" in n or n == "|"}


def test_coloured_vitest_failures_are_parsed():
    from devin_dispatch.backends import failing_tests
    out = ("\x1b[31m\x1b[1m\x1b[7m FAIL \x1b[27m\x1b[22m\x1b[39m tests/a.test.ts\x1b[2m > \x1b[22mSuite\x1b[2m > "
           "\x1b[22mkeeps the model\n")
    assert failing_tests(out) == {"tests/a.test.ts > Suite > keeps the model"}


MOCHA = """
  Utils
    #waitForFunction
      1) evaluates a sync function
      ✔ awaits async functions


  51 passing (15ms)
  2 failing

  1) Utils
       #waitForFunction
         evaluates a sync function:

      AssertionError: expected true to equal false
      + expected - actual

      -true
      +false

      at Context.<anonymous> (build/utils.spec.js:237:106)

  2) top-level test:
     TypeError: x is not a function
      at eval (<anonymous>:3:57)
"""


def test_failing_tests_reads_mocha_output():
    from devin_dispatch.backends import failing_tests
    assert failing_tests(MOCHA) == {"Utils › #waitForFunction › evaluates a sync function", "top-level test"}
    assert failing_tests("  Utils\n    ✔ a\n\n\n  51 passing (15ms)\n") == set()


def test_unreadable_failure_on_original_code_is_noted(env):
    """The tests do fail on the original code, but the runner prints no test name we can read: say so."""
    cmd = "test -f agent_change.txt || { echo 'something broke'; exit 1; }"
    v = env["make"]("success").run(task(verify=[cmd]))["verification"]
    assert v["proof"]["proven"] is False
    assert "named no failing test" in v["proof"]["note"]


def test_saved_output_hides_the_home_folder(env):
    v = env["make"]("success").run(task(verify=[f"echo {Path.home()}/repo ok"]))["verification"]
    assert v["tail"].strip() == "~/repo ok"


TAP = """TAP version 13
# outer thing
ok 1 - one is one
not ok 2 - one is two
  ---
    actual: 1
  ...
# inner
not ok 3 - inner bad
not ok 4 - later # TODO not written yet

1..4
# tests 4
# fail  3
"""


def test_failing_tests_reads_tap_output():
    from devin_dispatch.backends import failing_tests
    assert failing_tests(TAP) == {"outer thing › one is two", "inner › inner bad"}
    assert failing_tests("not ok 1 - said by something that is not TAP\n") == set()


def test_saved_output_hides_local_network_addresses():
    from devin_dispatch.backends import _public
    assert _public("Network: http://192.168.4.7:8000\n") == "Network: http://<local address>:8000\n"
    assert _public("version 10.1.2, http://127.0.0.1:3000") == "version 10.1.2, http://127.0.0.1:3000"
    assert _public("/tmp/pytest-of-jane.doe/pytest-5/x") == "/tmp/pytest-of-user/pytest-5/x"


# --- checks that name no failing test (a linter, a type checker)

_LINT = 'test -f agent_change.txt && echo "Checked 27 files" || echo "Checked 25 files"; echo "a.ts:3 no-any"'
_PROVEN = 'test -f agent_change.txt || { echo "FAILED tests/t.py::new"; exit 1; }'


def test_a_linter_that_already_failed_the_same_way_does_not_count(env):
    r = env["make"]("success").run(task(verify=[_PROVEN, f"{_LINT}; echo 'Found 1 problem'; exit 1"]))
    v = r["verification"]
    assert r["outcome"] == "verified" and r["claim"] == "correct"
    assert len(v["unchanged_checks"]) == 1 and v["broken_checks"] == [] and v["proof"]["proven"] is True


def test_a_check_that_ran_no_tests_is_named_and_not_hidden_behind_verified(env):
    from devin_dispatch.cli import run_summary
    crash = "echo 'ERROR tests/a.py'; echo '!!!! Interrupted: 1 error during collection !!!!'; exit 2"
    r = env["make"]("success").run(task(verify=[_PROVEN, crash]))
    assert r["outcome"] == "verified" and r["verification"]["ran_no_tests"] == [crash]
    assert f"not checked: `{crash}`" in run_summary(r)
    # tests that ran and failed on both sides are not this
    r = env["make"]("success").run(task(id="t2", verify=[_PROVEN, 'echo "FAILED tests/t.py::old"; exit 1']))
    assert r["verification"]["ran_no_tests"] == [] and "not checked" not in run_summary(r)


def test_a_branch_that_changes_during_the_check_gets_no_verdict(env):
    r = env["make"]("success").run(task(verify=[_PROVEN, "git commit -q --allow-empty -m moved"]))
    assert r["outcome"] == "error" and "changed while it was being checked" in r["error"]
    assert r["diff_stat"].startswith("1 file changed")


def test_a_new_linter_problem_counts_even_when_the_linter_already_failed(env):
    lint = f'{_LINT}; test -f agent_change.txt && echo "a.ts:9 no-any"; exit 1'
    r = env["make"]("success").run(task(verify=[_PROVEN, lint]))
    assert r["outcome"] == "verify_failed" and r["verification"]["broken_checks"] == [lint]
    counted = 'test -f agent_change.txt && echo "Found 9 problems" || echo "Found 8 problems"; exit 1'
    r = env["make"]("success").run(task(id="t2", verify=[_PROVEN, counted]))
    assert r["outcome"] == "verify_failed"


def test_a_new_linter_failure_is_not_hidden_by_tests_that_already_failed(env):
    lint = 'test ! -f agent_change.txt || { echo "a.ts:3 no-any"; exit 1; }'
    r = env["make"]("success").run(task(verify=['echo "FAILED tests/t.py::old"; exit 1', lint]))
    assert r["outcome"] == "verify_failed" and r["verification"]["broken_checks"] == [lint]


def test_the_same_failure_without_proof_is_not_a_pass(env):
    # a suite that crashes the same way before and after shows nothing about the change
    r = env["make"]("success").run(task(verify=['echo "cannot find module x"; exit 1']))
    assert r["outcome"] == "verify_failed"


def test_variables_in_front_of_test_commands_are_set_for_the_agent(env):
    """The agent's `PYTHONPATH=src python -m pytest` needs an approval nobody can give, so it must not have to type it."""
    t = task(env={"MODE": "from-env"}, verify=[
        'PYTHONPATH=src TZ="UTC" "$VENV/bin/python" -m pytest', "MODE=inline X=$(whoami) true", "A=1 true", "A=2 true"])
    runner = 'mkdir -p "$VENV/bin" && printf "#!/bin/sh\\n" > "$VENV/bin/python" && chmod +x "$VENV/bin/python"'
    env["make"]("success", sandbox_domains=[], setup=[runner]).run(t)
    sent = json.loads(env["argv"].read_text())
    settings = json.loads(sent["argv"][sent["argv"].index("--settings") + 1])
    assert settings["env"] == {"PYTHONPATH": "src", "TZ": "UTC", "MODE": "from-env"}  # not A: the commands disagree
    assert "sandbox" in settings
    assert "PYTHONPATH" in t.to_prompt(agent="claude-code") and "TZ" in t.to_prompt(agent="claude-code")


def test_no_word_about_variables_when_there_are_none():
    assert "already set" not in task(verify=["pytest -q --opt=a"]).to_prompt(agent="claude-code")


def test_project_checks_reads_the_names_a_project_gives_them(tmp_path):
    assert project_checks(tmp_path) == [] and checks_note(tmp_path) == ""
    scripts = ["test", "build", "spell-check", "spell-check:fix", "typecheck", "prettier:check", "lintAndFormat", "checkout"]
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {**{n: "x" for n in scripts}, "format": "prettier --write ."}}))
    (tmp_path / "Makefile").write_text("CHECK := 1\nlint::\n\tmypy\nformat-fix:\n\tblack .\ntest:\n\tpytest\n")
    (tmp_path / ".pre-commit-config.yaml").write_text("repos: []\n")
    assert project_checks(tmp_path) == [
        "package.json script `spell-check`", "package.json script `typecheck`", "package.json script `prettier:check`",
        "package.json script `lintAndFormat`", "Makefile target `lint`", "the hooks in `.pre-commit-config.yaml`"]
    (tmp_path / "package.json").write_text("[]")
    assert len(project_checks(tmp_path)) == 2


def test_agent_is_told_about_the_projects_own_checks(env):
    env["make"]("success", setup=["echo '{\"scripts\": {\"spell-check\": \"cspell\"}}' > package.json"]).run(task())
    assert "package.json script `spell-check`" in json.loads(env["argv"].read_text())["prompt"]
