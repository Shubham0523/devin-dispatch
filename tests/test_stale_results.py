"""An old result must never look like a fresh one."""
import json

from typer.testing import CliRunner

from devin_dispatch.cli import app

TASK = "tasks:\n- {id: t1, repo: a/b, type: audit, title: x, description: y}\nverify: ['true']\n"


def _setup(tmp_path):
    (tmp_path / "t.yaml").write_text(TASK)
    log = tmp_path / "p" / "results.jsonl"
    log.parent.mkdir()
    log.write_text(json.dumps({"task_id": "t1", "repo": "a/b", "outcome": "verified", "diff_path": "d"}) + "\n")
    return log


def test_verify_refuses_when_the_worktree_is_gone(tmp_path):
    log = _setup(tmp_path)
    r = CliRunner().invoke(app, ["verify", str(tmp_path / "t.yaml"), "--log", str(log), "--workdir", str(tmp_path)])
    assert r.exit_code == 1
    assert "NOT CHECKED" in r.output
    assert not (log.parent / "verified.jsonl").exists()


def test_run_says_when_it_skips_a_finished_task(tmp_path):
    log = _setup(tmp_path)
    r = CliRunner().invoke(app, ["run", str(tmp_path / "t.yaml"), "--agent", "claude-code", "--log", str(log),
                                 "--workdir", str(tmp_path), "--no-known"])
    assert "SKIPPED" in r.output, r.output
