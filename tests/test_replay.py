import subprocess

from devin_dispatch.replay import candidate_ok, changed_test_names, is_resolved, parse_pytest_summary, split_tests
from devin_dispatch.tasks import Task
from tests.test_claude_backend import env  # noqa: F401  (fixture: fake claude + local upstream)


def test_parse_pytest_summary():
    out = """
=========================== short test summary info ============================
PASSED distributed/tests/test_a.py::test_one
PASSED distributed/tests/test_a.py::test_param[1-x]
FAILED distributed/tests/test_a.py::test_two - AssertionError: boom
ERROR distributed/tests/test_b.py::TestK::test_three - RuntimeError
SKIPPED [1] distributed/tests/test_a.py:10: needs gpu
"""
    assert parse_pytest_summary(out) == {
        "distributed/tests/test_a.py::test_one": "PASSED",
        "distributed/tests/test_a.py::test_param[1-x]": "PASSED",
        "distributed/tests/test_a.py::test_two": "FAILED",
        "distributed/tests/test_b.py::TestK::test_three": "ERROR",
    }


def test_parse_pytest_summary_strips_color_codes():
    line = "\x1b[31mFAILED\x1b[0m distributed/tests/test_c.py::\x1b[1mtest_x[True-False]\x1b[0m - AssertionError"
    assert parse_pytest_summary(line) == {"distributed/tests/test_c.py::test_x[True-False]": "FAILED"}


def test_changed_test_names_from_added_defs_and_hunk_headers():
    patch = """@@ -10,6 +10,9 @@ async def test_existing(c, s, a):
     x = 1
+    assert x
+async def test_new_async(c, s):
+def test_new_sync():
+    def helper(): pass
"""
    assert changed_test_names(patch) == ["test_existing", "test_new_async", "test_new_sync"]


def test_split_and_resolve():
    before = {"a": "FAILED", "b": "PASSED", "c": "PASSED"}
    after = {"a": "PASSED", "b": "PASSED", "c": "FAILED", "d": "PASSED"}
    f2p, p2p = split_tests(before, after)
    assert f2p == ["a", "d"] and p2p == ["b"]
    assert is_resolved({"a": "PASSED", "d": "PASSED", "b": "PASSED"}, f2p, p2p)
    assert not is_resolved({"a": "PASSED", "d": "PASSED", "b": "FAILED"}, f2p, p2p)  # regression
    assert not is_resolved({"a": "PASSED"}, f2p, p2p)  # missing result counts as failure
    assert not is_resolved({}, [], [])  # no FAIL_TO_PASS means no signal, never "resolved"


def test_candidate_filter():
    good = {"closingIssuesReferences": [{"number": 1}], "additions": 40, "deletions": 5,
            "files": [{"path": "distributed/worker.py"}, {"path": "distributed/tests/test_worker.py"}]}
    assert candidate_ok(good)
    assert not candidate_ok({**good, "closingIssuesReferences": []})
    assert not candidate_ok({**good, "files": [{"path": "distributed/worker.py"}]})  # no tests
    assert not candidate_ok({**good, "files": [{"path": "distributed/tests/test_worker.py"}]})  # tests only
    assert not candidate_ok({**good, "additions": 900})


def test_replay_snapshot_has_no_future_history(env):  # noqa: F811
    upstream = env["tmp"] / "upstream.git"
    base_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=upstream, capture_output=True, text=True).stdout.strip()
    task = Task(id="replay-1", repo="acme/widgets", type="bugfix", title="t", description="d",
                replay={"base_sha": base_sha})
    r = env["make"]("success").run(task)
    snap = env["tmp"] / "work" / "acme__widgets" / "replay-1"
    log = subprocess.run(["git", "log", "--all", "--format=%s"], cwd=snap, capture_output=True, text=True).stdout
    assert log.splitlines() == ["agent change", f"snapshot of {base_sha[:12]}"]  # nothing from upstream history
    assert not (snap / ".git" / "objects" / "info" / "alternates").exists()
    assert r["outcome"] == "changes_ready" and r["branch"] is None
