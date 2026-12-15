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


def test_saved_patch_ending_in_a_blank_line_still_applies(tmp_path):
    import subprocess

    from devin_dispatch.backends import diff_since

    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, check=True,
                              capture_output=True, text=True).stdout.strip()
    f = tmp_path / "a.py"
    git("init", "-q")
    f.write_text("x = 1\na\n\n\ny = 2\n")
    git("add", "-A"), git("commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    f.write_text("x = 9\na\n\n\ny = 2\n")
    git("commit", "-qam", "change")
    patch = tmp_path / "p.diff"
    patch.write_text(diff_since(base, tmp_path))
    assert patch.read_text().endswith("\n \n")  # the hunk really does end on a blank line
    git("checkout", "-q", base)
    git("apply", str(patch))
    assert f.read_text().startswith("x = 9")
