import json
from dataclasses import replace

import httpx
import pytest
from devin_dispatch.client import DevinAPIError, DevinClient
from devin_dispatch.mock_server import MockDevin
from devin_dispatch.report import load_results, summarise, to_markdown
from devin_dispatch.runner import classify, run_all
from devin_dispatch.tasks import Task, load_tasks


def make_client(**kw) -> DevinClient:
    return DevinClient("cog_test", "org-test", base_url="http://mock", transport=MockDevin().transport(), **kw)


def task(id, type="tests", extra=""):
    return Task(id=id, repo="acme/widgets", type=type, title=f"task {id}",
                description=f"do the thing {extra}", acceptance=["tests pass"])


def test_end_to_end_against_mock(tmp_path):
    log = tmp_path / "results.jsonl"
    tasks = [task("t1"), task("t2", type="migration"), task("t3", extra="[mock:fail]"),
             task("t4", type="security", extra="[mock:blocked]")]
    results = run_all(make_client(), tasks, log, concurrency=2, poll_seconds=0)
    outcomes = {r["task_id"]: r["outcome"] for r in results}
    assert outcomes == {"t1": "pr_opened", "t2": "pr_opened", "t3": "error", "t4": "needs_human"}

    summary = summarise(load_results(log))["devin"]
    assert summary["overall"]["tasks"] == 4
    assert summary["overall"]["success"] == 2
    assert summary["by_type"]["tests"]["tasks"] == 2
    assert "| migration | 1 | 1 | 100% |" in to_markdown(summarise(load_results(log)))


def test_rerun_skips_finished_tasks(tmp_path):
    log = tmp_path / "results.jsonl"
    run_all(make_client(), [task("a")], log, poll_seconds=0)
    second = run_all(make_client(), [task("a"), task("b")], log, poll_seconds=0)
    assert [r["task_id"] for r in second] == ["b"]
    assert len(log.read_text().splitlines()) == 2


def test_dispatch_failure_is_logged_not_raised(tmp_path):
    def boom(request):
        return httpx.Response(403, text="forbidden")

    client = DevinClient("k", "org-x", base_url="http://x", transport=httpx.MockTransport(boom))
    results = run_all(client, [task("z")], tmp_path / "r.jsonl", poll_seconds=0)
    assert results[0]["outcome"] == "dispatch_failed"
    assert "403" in results[0]["error"]


def test_retries_on_429_then_succeeds(monkeypatch):
    monkeypatch.setattr("devin_dispatch.client.time.sleep", lambda s: None)
    calls = {"n": 0}

    def flaky(request):
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(200, json={"session_id": "devin-1", "url": "u"})

    client = DevinClient("k", "org-x", base_url="http://x", transport=httpx.MockTransport(flaky))
    assert client.create_session("hi")["session_id"] == "devin-1"
    assert calls["n"] == 3


def test_client_raises_on_4xx():
    client = DevinClient("k", "org-x", base_url="http://x",
                         transport=httpx.MockTransport(lambda r: httpx.Response(422, text="bad")))
    with pytest.raises(DevinAPIError):
        client.get_session("devin-1")


def test_request_body_shape():
    seen = {}

    def capture(request):
        seen["path"] = request.url.path
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"session_id": "devin-1", "url": "u"})

    client = DevinClient("cog_abc", "org-1", base_url="http://x", transport=httpx.MockTransport(capture))
    client.create_session("p", tags=["x"], repos=["a/b"], max_acu_limit=None)
    assert seen["path"] == "/v3/organizations/org-1/sessions"
    assert seen["auth"] == "Bearer cog_abc"
    assert seen["body"] == {"prompt": "p", "tags": ["x"], "repos": ["a/b"]}


@pytest.mark.parametrize("session,expected", [
    ({"status": "exit", "status_detail": "finished", "pull_requests": [{"pr_url": "u", "pr_state": "open"}]}, "pr_opened"),
    ({"status": "exit", "status_detail": "finished", "pull_requests": []}, "finished_no_pr"),
    ({"status": "suspended", "status_detail": "out_of_credits"}, "billing_limit"),
    ({"status": "running", "status_detail": "waiting_for_approval"}, "needs_human"),
    ({"status": "suspended", "status_detail": "inactivity"}, "stalled"),
])
def test_classify(session, expected):
    assert classify(session) == expected


def test_task_validation_and_loading(tmp_path):
    with pytest.raises(ValueError):
        Task(id="x", repo="nope", type="tests", title="t", description="d")
    with pytest.raises(ValueError):
        Task(id="x", repo="a/b", type="magic", title="t", description="d")
    f = tmp_path / "tasks.yaml"
    f.write_text("tasks:\n  - {id: a, repo: a/b, type: docs, title: t, description: d}\n"
                 "  - {id: a, repo: a/b, type: docs, title: t, description: d}\n")
    with pytest.raises(ValueError, match="duplicate"):
        load_tasks(f)


def test_file_level_rules_reach_every_prompt(tmp_path):
    f = tmp_path / "tasks.yaml"
    f.write_text("rules: [Open draft PRs only]\ntasks:\n"
                 "  - {id: a, repo: a/b, type: docs, title: t, description: d}\n"
                 "  - {id: b, repo: a/b, type: feature, title: t, description: d}\n")
    assert all("- Open draft PRs only" in t.to_prompt() for t in load_tasks(f))


def test_prompt_contains_scope_and_rules():
    p = task("p").to_prompt()
    assert "read every difference" in p  # a passing fix once read other values wrongly
    assert "https://github.com/acme/widgets" in p
    assert "Done means:\n- tests pass" in p
    assert "stop and explain instead of guessing" in p


def test_prompt_names_the_verify_commands_but_not_a_replays_hidden_tests():
    assert "- `pytest -q tests/test_a.py`" in replace(task("p"), verify=["pytest -q tests/test_a.py"]).to_prompt()
    assert "test_a.py" not in replace(task("p"), verify=["pytest -q tests/test_a.py"], replay={"base_sha": "0"}).to_prompt()


def test_unquoted_rule_with_colon_is_rejected(tmp_path):
    import pytest

    from devin_dispatch.tasks import load_tasks

    f = tmp_path / "t.yaml"
    f.write_text("rules:\n- Do not fake success: say so\ntasks: []\n")
    with pytest.raises(ValueError, match="quote any rule"):
        load_tasks(f)


def test_run_summary_shows_the_agents_warnings_and_missing_proof():
    from devin_dispatch.cli import run_summary
    r = {"task_id": "t1", "outcome": "verified", "cost": 0.9, "cost_unit": "USD",
         "verification": {"passed": True, "proof": {"proven": False, "tests": []}},
         "self_report": {"blockers": ["a leading comment is no longer recognised"]}}
    out = run_summary(r)
    assert out.startswith("t1: verified (0.9 USD)\n  not proven: ")
    assert "read before sending: a leading comment is no longer recognised" in out
    clean = {**r, "verification": {"passed": True, "proof": {"proven": True, "tests": ["a"]}}, "self_report": None}
    assert run_summary(clean) == "t1: verified (0.9 USD)"


def test_mistake_in_a_task_file_is_one_line(tmp_path):
    from typer.testing import CliRunner

    from devin_dispatch.cli import app
    f = tmp_path / "t.yaml"
    f.write_text("tasks:\n- {id: a, repo: o/r, type: bugfix, title: t, description: d, issue: 198}\n")
    r = CliRunner().invoke(app, ["run", str(f), "--agent", "claude-code", "--dry-run"])
    assert r.exit_code == 2
    assert "task a: unknown field 'issue'; known fields:" in r.output and "issue_url" in r.output
    assert "Traceback" not in r.output
