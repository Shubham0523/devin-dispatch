"""Setup and verify commands guessed from CI workflows, else from the manifest."""
import json

from devin_dispatch.infer import audit_task_file, infer
from devin_dispatch.tasks import load_tasks

WORKFLOW = """
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e .[test]
      - run: |
          # comment
          ruff check .
          pytest -q tests
      - run: codecov --token ${{ secrets.CODECOV }}
  publish:
    steps:
      - run: twine upload dist/*
"""


def test_ci_workflow_wins(tmp_path):
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text(WORKFLOW)
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n")
    assert infer(tmp_path) == {"setup": ["pip install -e .[test]"], "verify": ["pytest -q tests"], "source": "ci"}


def test_manifest_fallbacks(tmp_path):
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"test": "vitest run"}}))
    (tmp_path / "pnpm-lock.yaml").write_text("")
    assert infer(tmp_path) == {"setup": ["pnpm install --frozen-lockfile"], "verify": ["pnpm test 2>&1"],
                               "source": "manifest"}
    assert infer(tmp_path / "nothing-here") == {"setup": [], "verify": [], "source": "none"}


def test_generated_task_file_loads(tmp_path):
    (tmp_path / "go.mod").write_text("module x\n")
    text, source = audit_task_file(tmp_path, "acme/widgets", "yc-acme-audit")
    f = tmp_path / "t.yaml"
    f.write_text(text)
    [t] = load_tasks(f)
    assert source == "manifest" and t.verify == ["go test ./... 2>&1"] and t.type == "audit"
    assert any("FAILS on the current code" in r for r in t.extra_rules)


def test_big_ci_keeps_the_simplest_commands(tmp_path):
    wf = tmp_path / ".github" / "workflows"
    wf.mkdir(parents=True)
    runs = ["bun test --timeout 20000 packages/a packages/b", "xvfb-run -a cargo test -p ui", "bun test",
            "npm test", "if bun test x; then", "cargo test -p core --locked", "bun test packages/c > $LOG 2>&1",
            "cargo test --workspace --locked --no-fail-fast -p a"]
    steps = "\n".join(f"      - run: '{r}'" for r in runs)
    (wf / "ci.yml").write_text(f"jobs:\n  t:\n    steps:\n{steps}\n")
    assert infer(tmp_path)["verify"] == ["bun test", "npm test", "cargo test -p core --locked"]
