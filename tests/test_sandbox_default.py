"""Without the OS sandbox an unattended agent can run almost nothing, so it must be on unless turned off by name."""
import pytest
from typer.testing import CliRunner

from devin_dispatch import cli


@pytest.mark.parametrize("flags, domains", [([], []), (["--no-sandbox"], None), (["--allow-domain", "x.dev"], ["x.dev"])])
def test_claude_code_is_sandboxed_by_default(tmp_path, monkeypatch, flags, domains):
    seen = {}

    class Stop(Exception):
        pass

    def backend(*args, **kw):
        seen.update(kw)
        raise Stop

    import devin_dispatch.backends as b
    monkeypatch.setattr(b, "ClaudeCodeBackend", backend)
    monkeypatch.setattr(cli, "ClaudeCodeBackend", backend, raising=False)
    (tmp_path / "t.yaml").write_text("tasks:\n- {id: a, repo: o/r, type: bugfix, title: t, description: d}\n")
    res = CliRunner().invoke(cli.app, ["run", str(tmp_path / "t.yaml"), "--agent", "claude-code", "--workdir", str(tmp_path),
                                       "--log", str(tmp_path / "r.jsonl"), *flags])
    assert isinstance(res.exception, Stop), res.output
    assert seen["sandbox_domains"] == domains and seen["allow_local"] is True
