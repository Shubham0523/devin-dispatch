"""Mutation check: does the agent's test actually pin down the fix?"""
import os
import subprocess
from pathlib import Path

import pytest

from devin_dispatch.backends import mutants, run_verify

TEST = """import sys
sys.path.insert(0, '.')
from calc import is_adult
ok = {checks}
print('ok' if ok else 'FAILED tests/test_calc.py::adult')
sys.exit(0 if ok else 1)
"""


def git(*args, cwd):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True, capture_output=True)


def repo(tmp_path: Path, checks: str) -> tuple[Path, str]:
    """Base: an off-by-one bug. HEAD: the fix plus a test with the given checks."""
    r = tmp_path / "r"
    (r / "tests").mkdir(parents=True)
    (r / "calc.py").write_text("def is_adult(age):\n    return age > 18\n")
    git("init", "-q", "-b", "main", cwd=r)
    git("add", "-A", cwd=r)
    git("commit", "-qm", "base", cwd=r)
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=r, capture_output=True, text=True).stdout.strip()
    (r / "calc.py").write_text("def is_adult(age):\n    # adults are 18 and over\n    return age >= 18\n")
    (r / "tests" / "test_calc.py").write_text(TEST.format(checks=checks))
    git("add", "-A", cwd=r)
    git("commit", "-qm", "fix", cwd=r)
    return r, base


def test_mutants_come_from_added_source_lines_only(tmp_path):
    r, base = repo(tmp_path, "is_adult(18)")
    ms = mutants(r, base)
    assert [(m["file"], m["line"], m["from"], m["to"]) for m in ms] == [("calc.py", 3, ">=", ">")]
    assert ms[0]["text"] == "    return age > 18"


@pytest.mark.parametrize("checks,killed", [
    ("is_adult(18) is True and is_adult(17) is False", 1),  # pins the boundary: the mutant is caught
    ("is_adult(30) is True and is_adult(5) is False", 0),  # an extra clause no test exercises
])
def test_mutation_check_scores_test_strength(tmp_path, checks, killed):
    r, base = repo(tmp_path, checks)
    if killed == 0:  # proven at 18, but the fix also adds `or age > 99`, which no test pins: that mutant survives
        (r / "tests" / "test_calc.py").write_text(TEST.format(checks=f"({checks}) and is_adult(18)"))
        git("commit", "-qam", "proof", cwd=r)
        (r / "calc.py").write_text("def is_adult(age):\n    return age >= 18 or age > 99\n")
        git("commit", "-qam", "extra", cwd=r)
    v = run_verify(["python3 tests/test_calc.py"], r, {"PATH": "/usr/bin:/bin"}, base_sha=base, mutate=5)
    assert v["passed"] and v["proof"]["proven"]
    m = v["mutation"]
    assert m["mutants"] >= 1 and (m["killed"] == m["mutants"] if killed else m["survived"])
    assert (r / "calc.py").read_text().count(">= 18") == 1  # source restored after every mutant


def test_no_mutation_without_the_flag(tmp_path):
    r, base = repo(tmp_path, "is_adult(18) is True and is_adult(17) is False")
    v = run_verify(["python3 tests/test_calc.py"], r, {"PATH": "/usr/bin:/bin"}, base_sha=base)
    assert v["proof"]["proven"] and "mutation" not in v


def test_prove_pr_gates_on_proof(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from devin_dispatch.cli import app
    r, base = repo(tmp_path, "is_adult(18) is True and is_adult(17) is False")
    git("branch", "base-ref", base, cwd=r)
    monkeypatch.chdir(r)
    summary = tmp_path / "summary.md"
    res = CliRunner().invoke(app, ["prove-pr", "--base", "base-ref", "--cmd", "python3 tests/test_calc.py",
                                   "--mutate", "3", "--summary", str(summary)])
    assert res.exit_code == 0, res.output
    md = summary.read_text()
    assert "**Proof: yes.**" in md and "tests/test_calc.py::adult" in md and "caught 1 of 1" in md
    # a change with a green suite but no proving test fails the gate
    res = CliRunner().invoke(app, ["prove-pr", "--base", "HEAD", "--cmd", "true"])
    assert res.exit_code == 1 and "Proof: no" in res.output


def test_dupe_check_flags_open_prs_on_the_same_code(tmp_path):
    from devin_dispatch.dupes import changed_symbols, find_dupes
    r, base = repo(tmp_path, "is_adult(18)")
    files, names = changed_symbols(r, base)
    assert files == ["calc.py"] and names[0] == "is_adult"

    def gh(args):
        if args[:2] == ["search", "prs"] and args[6] == "#4":
            return [{"number": 7, "title": "Reject 18", "url": "u/7"}]
        if args[:2] == ["search", "prs"]:
            return [{"number": 5, "title": "Fix is_adult at 18", "url": "u/5"},
                    {"number": 6, "title": "Mention is_adult in docs", "url": "u/6"}]
        if args[:2] == ["search", "issues"]:
            return [{"number": 4, "title": "is_adult wrong", "url": "u/4"}]
        return ["calc.py"] if args[2] in ("u/5", "u/7") else ["README.md"]

    hits = find_dupes("o/r", files, names, gh=gh)
    assert [(h["url"], h["kind"], h.get("same_file")) for h in hits] == [
        ("u/5", "pr", True), ("u/7", "pr", True), ("u/6", "pr", False), ("u/4", "issue", None)]


def test_mutants_cover_builtin_and_membership_edits(tmp_path):
    r = tmp_path / "m"
    r.mkdir()
    (r / "a.py").write_text("x = 1\n")
    git("init", "-q", "-b", "main", cwd=r)
    git("add", "-A", cwd=r)
    git("commit", "-qm", "base", cwd=r)
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=r, capture_output=True, text=True).stdout.strip()
    (r / "a.py").write_text("x = 1\ny = max(a, b)\nif k in seen and v is None:\n    pass\n")
    git("commit", "-qam", "change", cwd=r)
    got = {(m["from"].strip(), m["to"].strip()) for m in mutants(r, base, limit=20)}
    assert {("max(", "min("), ("in", "not in"), ("is None", "is not None"), ("and", "or")} <= got


def test_hunk_names_skip_ts_export_keywords():
    from devin_dispatch.dupes import _HUNK_FN
    diff = "@@ -15,7 +15,7 @@ export const SESSION_TRAILER_TOKEN = 'x'\n@@ -1 +1 @@ export async function parseTrailer(a)\n"
    assert _HUNK_FN.findall(diff) == ["SESSION_TRAILER_TOKEN", "parseTrailer"]


def test_known_work_lists_open_prs_and_issues():
    from devin_dispatch.dupes import known_work
    gh = lambda args: ([{"number": 4, "title": "Fix x"}, {"number": 5, "title": "Bump numpy"}] if args[0] == "pr"
                       else [{"number": 9, "title": "x breaks"}])
    rule = known_work("o/r", gh=gh)
    assert "#4 Fix x | #9 x breaks" in rule and "Bump" not in rule and "Do not pick" in rule
    assert known_work("o/r", gh=lambda a: []) is None


def test_declined_prs_count_as_known_work(tmp_path):
    from devin_dispatch.dupes import changed_symbols, find_dupes, known_work

    def gh(args):
        if args[0] == "search":
            return [{"number": 3, "title": "Fix is_adult", "url": "u/3"}] if "is:unmerged" in args else []
        if args[:2] == ["pr", "view"]:
            return ["calc.py"]
        if "is:unmerged" in args:
            return [{"number": 3, "title": "Keep escaped quotes"}, {"number": 2, "title": "Bump numpy"}]
        return []

    r, base = repo(tmp_path, "is_adult(18)")
    [hit] = find_dupes("o/r", *changed_symbols(r, base), gh=gh)
    assert hit["declined"] and hit["same_file"]
    rule = known_work("o/r", gh=gh)
    assert "declined" in rule and "#3 Keep escaped quotes" in rule and "Bump" not in rule


def test_dupe_names_include_identifiers_on_added_lines(tmp_path):
    from devin_dispatch.dupes import changed_symbols
    r, base = repo(tmp_path, "is_adult(18)")
    (r / "calc.py").write_text((r / "calc.py").read_text() + "\nkeep = dict(token_cost=golden.token_cost)\n")
    git("commit", "-qam", "more", cwd=r)
    assert "token_cost" in changed_symbols(r, base)[1]


def test_hunk_names_skip_keywords():
    from devin_dispatch.dupes import _HUNK_FN, _KEYWORDS
    names = [n for n in _HUNK_FN.findall("@@ -1,4 +1,5 @@ from __future__ import annotations\n") if n not in _KEYWORDS]
    assert names == [] and "impl" in _KEYWORDS


def test_mutants_skip_string_literals(tmp_path):
    r, base = repo(tmp_path, "is_adult(18)")
    (r / "calc.py").write_text((r / "calc.py").read_text() + "\nraise ValueError('use create or overwrite')\n")
    git("commit", "-qam", "msg", cwd=r)
    assert not [m for m in mutants(r, base, limit=20) if "overwrite" in m["text"] and m["from"].strip() == "or"]


def test_docs_and_docstrings_are_ignored(tmp_path):
    from devin_dispatch.dupes import changed_symbols
    r, base = repo(tmp_path, "is_adult(18)")
    (r / "calc.py").write_text('def is_adult(age):\n    """True or False.\n\n    Old or young, age >= 18.\n    """\n'
                               '    return age >= 18\n')
    (r / "changelog.md").write_text("- fixed\n")
    git("add", "-A", cwd=r)
    git("commit", "-qm", "document", cwd=r)
    assert {m["line"] for m in mutants(r, base)} == {6}
    assert changed_symbols(r, base)[0] == ["calc.py"]


def test_source_kept_in_a_folder_called_tests_is_still_source():
    from devin_dispatch.backends import test_files_in as split
    src, t = "elementary/monitor/api/tests/tests.py", "tests/unit/monitor/api/tests/test_tests_api.py"
    assert split([src, t]) == {t}
    assert split([src, t, ".changeset/x.md"]) == {t}
    # ordinary changes are split as before
    assert split(["pkg/a.py", "pkg/tests/helpers.py"]) == {"pkg/tests/helpers.py"}
    assert split(["src/a.ts", "src/a.test.ts"]) == {"src/a.test.ts"}
    # a change to tests only still has no source
    assert split(["tests/helpers.py", "tests/test_a.py"]) == {"tests/helpers.py", "tests/test_a.py"}


def test_mutants_skip_type_parameters(tmp_path):
    """`Record<string, unknown>` is a type: turning its brackets into <= only makes code that doesn't compile."""
    r, base = repo(tmp_path, "is_adult(18)")
    (r / "a.ts").write_text("const t = (s as Record<string, unknown>)[k];\nconst young = age < 18;\n")
    git("add", "-A", cwd=r)
    git("commit", "-qm", "ts", cwd=r)
    assert [(m["line"], m["from"], m["to"]) for m in mutants(r, base) if m["file"] == "a.ts"] == [(2, "<", "<=")]


def test_a_mutant_that_does_not_compile_is_not_a_kill(tmp_path):
    r, base = repo(tmp_path, "is_adult(18)")
    # the fixed file (it has the comment) only "compiles" with >=, so the mutant breaks the build before any test runs
    build = "! grep -q adults calc.py || grep -q '>= 18' calc.py || { echo 'build error'; exit 2; }"
    v = run_verify([f"{build}; python3 tests/test_calc.py"], r, {"PATH": "/usr/bin:/bin"}, base_sha=base, mutate=5)
    assert v["proof"]["proven"]
    assert v["mutation"] == {"mutants": 0, "killed": 0, "survived": [], "invalid": 1, "score": None}


def test_python_words_are_only_swapped_in_python(tmp_path):
    """TypeScript has `in` but no `not in`: that swap only makes code that doesn't compile."""
    r, base = repo(tmp_path, "is_adult(18)")
    (r / "a.ts").write_text("for (const k in seen) use(k);\nconst young = age < 18;\n")
    git("add", "-A", cwd=r)
    git("commit", "-qm", "ts", cwd=r)
    assert [(m["line"], m["from"], m["to"]) for m in mutants(r, base) if m["file"] == "a.ts"] == [(2, "<", "<=")]


def test_a_broken_build_is_not_a_survivor_when_another_check_already_failed(tmp_path):
    """The linter failed before the fix too. The mutant stops the build, so no test ran: it says nothing."""
    r, base = repo(tmp_path, "is_adult(18)")
    build = "! grep -q adults calc.py || grep -q '>= 18' calc.py || { echo 'build error'; exit 2; }"
    v = run_verify([f"{build}; python3 tests/test_calc.py", "echo 'old.py:1: unused import'; exit 1"], r,
                   {"PATH": "/usr/bin:/bin"}, base_sha=base, mutate=5)
    assert v["passed"] and v["proof"]["proven"]
    assert v["mutation"] == {"mutants": 0, "killed": 0, "survived": [], "invalid": 1, "score": None}


def test_rust_inline_tests_prove_the_fix(tmp_path):
    from devin_dispatch.backends import _with_files_at_base, mutants, prove
    tests = "\n#[cfg(test)]\nmod tests {\n    use super::*;\n%s}\n"
    old_test = "    #[test]\n    fn adult() { assert!(is_adult(20) == true); }\n"
    new_test = old_test + "    #[test]\n    fn eighteen() { assert!(is_adult(18) == true); }\n"
    r = tmp_path / "rs"
    (r / "src").mkdir(parents=True)
    lib, other = r / "src/lib.rs", r / "src/other.rs"
    lib.write_text("pub fn is_adult(age: u8) -> bool {\n    age > 18\n}\n" + tests % old_test)
    other.write_text("pub fn unrelated() {}\n")
    git("init", "-q", "-b", "main", cwd=r)
    git("add", "-A", cwd=r)
    git("commit", "-qm", "base", cwd=r)
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=r, capture_output=True, text=True).stdout.strip()
    fixed = "pub fn is_adult(age: u8) -> bool {\n    age >= 18\n}\n" + tests % new_test
    lib.write_text(fixed)
    git("commit", "-qam", "fix", cwd=r)
    with _with_files_at_base(r, base, keep_tests=True):
        mixed = lib.read_text()
        assert "age > 18" in mixed and "fn eighteen" in mixed and mixed.count("mod tests") == 1
    assert lib.read_text() == fixed
    with _with_files_at_base(r, base, keep_tests=False):  # the baseline run gets the original tests too
        assert "fn eighteen" not in lib.read_text()
    # stands in for cargo: the new test fails when it is present and the code is the old one
    cmd = ("if grep -q eighteen src/lib.rs && grep -q 'age > 18' src/lib.rs; "
           "then echo 'test tests::eighteen ... FAILED'; exit 1; fi")
    assert prove([cmd], r, dict(os.environ), base, "") == {"proven": True, "tests": ["tests::eighteen"]}
    assert {m["line"] for m in mutants(r, base)} == {2}  # only the fix, not the assertions
