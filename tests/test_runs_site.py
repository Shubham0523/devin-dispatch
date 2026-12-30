"""The past-run viewer: what is shown, what is left out, and that run text never becomes markup. No network."""
from devin_dispatch import runs_site


def run(task_id, pilot, **kw):
    return {"task_id": task_id, "pilot": pilot, "repo": "acme/widgets", "task_type": "bugfix", "agent": "claude-code",
            "outcome": "verified", "cost": 0.5, "wall_seconds": 120, "finished_at": "2026-12-20T10:00:00Z",
            "title": "Bug <b>bold</b>", **kw}


def test_runs_whose_review_says_hold_back_are_left_out(tmp_path):
    for p, text in [("a", "Good PR."), ("b", "**Do not submit.** Duplicate."), ("c", "Report privately first.")]:
        (tmp_path / p).mkdir()
        (tmp_path / p / "REVIEW.md").write_text(text)
    shown, hidden = runs_site.visible([run("x", "a"), run("y", "b"), run("z", "c")], tmp_path)
    assert [r["task_id"] for r in shown] == ["x"] and hidden == 2


def test_page_shows_proof_and_diff_as_text(tmp_path):
    (tmp_path / "a" / "diffs").mkdir(parents=True)
    (tmp_path / "a" / "diffs" / "x.diff").write_text("--- a/f.py\n+++ b/f.py\n@@ -1 +1 @@\n-old <script>\n+new\n")
    r = run("x", "a", diff_path="results/diffs/x.diff",
            verification={"passed": True, "proof": {"proven": True, "tests": ["test_f.py::test_new"]}},
            self_report={"summary": "Fixed <it>", "blockers": ["watch out"]},
            pull_requests=[{"pr_url": "https://github.com/Acme/Widgets/pull/7", "pr_state": "open"}])
    page = runs_site.run_page(r, tmp_path, {"https://github.com/acme/widgets/pull/7"})
    assert "<script>" not in page and "-old &lt;script&gt;" in page and "Bug &lt;b&gt;bold&lt;/b&gt;" in page
    assert "test_f.py::test_new" in page and "watch out" in page and ": merged</li>" in page


def test_same_task_id_gets_two_names_and_merged_runs_are_linked(tmp_path):
    rows = [run("x", "a", pull_requests=[{"pr_url": "https://github.com/taskdeskdev/taskdesk/pull/1"}]), run("x", "b")]
    assert len(set(runs_site.slugs(rows).values())) == 2
    pages, links = runs_site.build_all(rows, tmp_path, {"https://github.com/dreamshiftdev/dreamshift/pull/1"})
    assert "index.html" in pages and len(pages) == 3
    assert links == {"https://github.com/dreamshiftdev/dreamshift/pull/1": "runs/x--a.html"}


def test_short_stat():
    assert runs_site.short_stat("2 files changed, 24 insertions(+), 1 deletion(-)") == "2 files, +24 -1"
    assert runs_site.short_stat("1 file changed, 3 insertions(+)") == "1 file, +3 -0"
    assert runs_site.short_stat(None) == "no change"
