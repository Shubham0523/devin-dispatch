"""`run` must not spend money on a repo that will not take the PR (wandb/rai-toolkit, Dec 2026)."""
import pytest
from typer.testing import CliRunner

from devin_dispatch import cli, scout


@pytest.fixture
def ran(tmp_path, monkeypatch):
    seen = []
    (tmp_path / "t.yaml").write_text(
        "tasks:\n"
        "- {id: a, repo: o/closed, type: bugfix, title: t, description: d}\n"
        "- {id: b, repo: o/open, type: bugfix, title: t, description: d}\n")
    monkeypatch.setattr(cli, "run_all", lambda backend, tasks, *a, **k: seen.extend(t.id for t in tasks))
    monkeypatch.setattr(cli.signal, "signal", lambda *a: None)
    cli.takes_prs.cache_clear()

    def go(*extra):
        r = CliRunner().invoke(cli.app, ["run", str(tmp_path / "t.yaml"), "--agent", "claude-code",
                                         "--workdir", str(tmp_path), "--log", str(tmp_path / "r.jsonl"), *extra])
        assert r.exit_code == 0, r.output
        return seen, r.output

    yield go
    cli.takes_prs.cache_clear()


def closed(repo):
    return (repo == "o/open"), "only collaborators can open PRs"


def test_a_closed_repo_is_skipped_with_the_reason(ran, monkeypatch):
    monkeypatch.setattr(scout, "check_repo", closed)
    seen, out = ran()
    assert seen == ["b"]
    assert "o/closed: SKIPPED" in out and "only collaborators can open PRs" in out


def test_the_check_can_be_turned_off(ran, monkeypatch):
    monkeypatch.setattr(scout, "check_repo", closed)
    assert ran("--no-check-open")[0] == ["a", "b"]


@pytest.mark.parametrize("trouble", [FileNotFoundError("gh"), ValueError("bad json"), None])
def test_no_answer_from_github_does_not_block_the_run(ran, monkeypatch, trouble):
    def ask(repo):
        if trouble:
            raise trouble
        return False, "repo not found"

    monkeypatch.setattr(scout, "check_repo", ask)
    assert ran()[0] == ["a", "b"]
