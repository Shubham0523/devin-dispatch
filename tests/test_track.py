"""Track record across pilots: verify config, claim accuracy, PR outcomes."""
import json

import pytest

from devin_dispatch.report import claim_of, refresh_prs, summarise, to_markdown, track_logs
from devin_dispatch.tasks import load_tasks


def row(task_id, outcome, said=None, agent="claude-code", **kw):
    r = {"task_id": task_id, "task_type": "bugfix", "repo": "a/b", "agent": agent, "outcome": outcome, "cost": 1.0}
    if said is not None:
        r["self_report"] = {"tests_passed": said}
    return {**r, **kw}


def test_top_level_verify_applies_unless_task_overrides(tmp_path):
    f = tmp_path / "t.yaml"
    f.write_text("verify: [pytest -q]\ntasks:\n"
                 "- {id: a, repo: o/r, type: bugfix, title: t, description: d}\n"
                 "- {id: b, repo: o/r, type: bugfix, title: t, description: d, verify: [make test]}\n")
    a, b = load_tasks(f)
    assert a.verify == ["pytest -q"] and b.verify == ["make test"]


def test_verify_must_be_strings(tmp_path):
    f = tmp_path / "t.yaml"
    f.write_text("verify: [{run: pytest}]\ntasks: []\n")
    with pytest.raises(ValueError, match="verify"):
        load_tasks(f)


@pytest.mark.parametrize("r,expected", [
    (row("x", "resolved", said=True), "correct"),
    (row("x", "unresolved", said=True), "overclaim"),
    (row("x", "resolved", said=False), "underclaim"),
    (row("x", "changes_ready", said=True), None),  # nothing checked it
    (row("x", "verify_failed", said=True, claim="overclaim"), "overclaim"),
])
def test_claim_of(r, expected):
    assert claim_of(r) == expected


def test_track_prefers_scored_log_and_counts_merges(tmp_path):
    (tmp_path / "replay").mkdir()
    (tmp_path / "replay" / "results.jsonl").write_text(json.dumps(row("r1", "changes_ready", said=True)) + "\n")
    (tmp_path / "replay" / "scored.jsonl").write_text(json.dumps(row("r1", "unresolved", said=True)) + "\n")
    (tmp_path / "live").mkdir()
    (tmp_path / "live" / "results.jsonl").write_text(json.dumps(row("l1", "changes_ready")) + "\n")
    (tmp_path / "live" / "prs.json").write_text(json.dumps({"l1": {"url": "u1", "pr_state": "open"}}))
    (tmp_path / "notes").mkdir()  # a folder without a log is ignored

    assert refresh_prs(tmp_path, lambda url: "merged") == 1
    rows = track_logs(tmp_path)
    assert [r["outcome"] for r in rows] == ["changes_ready", "unresolved"]
    o = summarise(rows)["claude-code"]["overall"]
    assert o["merged"] == 1 and o["claims"] == {"overclaim": 1}
    assert "overclaimed 1" in to_markdown(summarise(rows))


def test_verify_command_rechecks_a_finished_run(tmp_path):
    from typer.testing import CliRunner
    from devin_dispatch.cli import app
    tasks = tmp_path / "t.yaml"
    tasks.write_text("verify: ['test -f fixed.txt']\ntasks:\n- {id: t1, repo: o/r, type: bugfix, title: t, description: d}\n")
    wt = tmp_path / "work" / "o__r" / "t1"
    wt.mkdir(parents=True)
    log = tmp_path / "pilot" / "results.jsonl"
    log.parent.mkdir()
    log.write_text(json.dumps({**row("t1", "changes_ready", said=True), "repo": "o/r", "diff_path": "x.diff"}) + "\n")
    res = CliRunner().invoke(app, ["verify", str(tasks), "--log", str(log), "--workdir", str(tmp_path / "work")])
    assert res.exit_code == 0, res.output
    out = json.loads((log.parent / "verified.jsonl").read_text())
    assert out["outcome"] == "verify_failed" and out["claim"] == "overclaim" and out["agent_outcome"] == "changes_ready"


def test_scoreboard_and_pr_table():
    from devin_dispatch.report import head_to_head, pr_table
    proven = {"proof": {"proven": True}, "mutation": {"mutants": 4, "killed": 3}}
    rows = [row("t1", "verified", verification=proven,
                pull_requests=[{"pr_url": "https://github.com/a/b/pull/7", "pr_state": "merged"}]),
            row("t1", "verify_failed", agent="gemini", cost=None),
            row("t2", "verified")]
    board = head_to_head(rows)
    assert "| t1 | claude-code | verified | yes, 3/4 mutants caught | 1.0 |" in board
    assert "| t1 | gemini | verify_failed | not run | - |" in board and "t2" not in board
    assert "| [a/b#7](https://github.com/a/b/pull/7) | merged | claude-code | yes, 3/4 mutants caught |" in pr_table(rows)
    o = summarise(rows)["claude-code"]["overall"]
    assert (o["submitted"], o["mutants"], o["mutants_killed"]) == (1, 4, 3)
    assert "1 PRs opened, 1 merged" in to_markdown(summarise(rows))


def test_no_scoreboard_without_shared_tasks():
    from devin_dispatch.report import head_to_head, pr_table
    assert head_to_head([row("t1", "verified")]) == "" and pr_table([row("t1", "verified")]) == ""


def test_dashboard_embeds_runs_and_escapes_script_tags(tmp_path):
    from devin_dispatch.dashboard import build
    (tmp_path / "p1").mkdir()
    (tmp_path / "p1" / "REVIEW.md").write_text("x")
    rows = [{**row("t1", "verified", verification={"proof": {"proven": True, "tests": ["a</script>b"]}},
                   pull_requests=[{"pr_url": "https://github.com/a/b/pull/1", "pr_state": "merged"}]), "pilot": "p1"}]
    page = build(rows, tmp_path)
    assert page.startswith("<!DOCTYPE html>") and "</script>b" not in page and "a<\\/script>b" in page
    assert '"proof": "yes"' in page and "/p1/REVIEW.md" in page and '"state": "merged"' in page
