"""The public page: built from the data files alone, with every value escaped. No network."""
from devin_dispatch import site

PRS = {"author": "me", "since": "2026-12-01", "merged_count": 2, "open_count": 5, "updated_at": "2026-12-27T20:00:00+00:00",
       "merged": [{"repo": "acme/widgets", "number": 7, "title": "fix: <script>", "url": "https://github.com/acme/widgets/pull/7",
                   "created_at": "2026-12-20T00:00:00Z", "merged_at": "2026-12-22T10:00:00Z"},
                  {"repo": "acme/tools", "number": 3, "title": "fix: old", "url": "https://github.com/acme/tools/pull/3",
                   "created_at": "2026-12-10T00:00:00Z", "merged_at": "2026-12-20T10:00:00Z"}],
       "open": []}
STATS = {"runs": 10, "passed": 8, "proven": 6, "proof_checked": 7, "claims_checked": 9, "claims_correct": 7,
         "overclaim": 1, "underclaim": 1, "total_cost": 7.2, "median_cost": 0.72, "median_minutes": 5,
         "mutants": 4, "mutants_killed": 3}


def test_page_has_counts_rows_and_a_bar_per_day():
    page = site.build(PRS, {"https://github.com/acme/tools/pull/3": {"label": "Acme Tools #3", "note": "Plain words"}}, STATS)
    assert "2 fixes merged by the maintainers of 2 open source projects" in page
    assert page.count('<li style="--h:') == 3  # 20, 21 and 22 Dec, the empty day included
    assert "Acme Tools #3" in page and "Plain words" in page and "widgets #7" in page
    assert "<script>" not in page and "fix: &lt;script&gt;" in page  # titles come from GitHub: text, never markup
    assert "80%" in page and "6 of 7" in page and "$0.72" in page


def test_run_stats_reads_claude_code_runs():
    rows = [{"task_id": "a", "task_type": "bugfix", "agent": "claude-code", "outcome": "verified", "cost": 1.0,
             "wall_seconds": 300, "verification": {"passed": True, "proof": {"proven": True}}},
            {"task_id": "b", "task_type": "bugfix", "agent": "gemini", "outcome": "verified", "cost": 9.0}]
    s = site.run_stats(rows)
    assert s["runs"] == 1 and s["passed"] == 1 and s["proven"] == 1 and s["median_cost"] == 1.0 and s["median_minutes"] == 5
