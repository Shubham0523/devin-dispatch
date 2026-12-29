"""The merged-PR list: README block, notes, and a quiet re-run that changes nothing. No network."""
import json

import pytest

from devin_dispatch import prs

DATA = {"author": "me", "since": "2026-12-01", "merged_count": 2, "open_count": 1,
        "merged": [{"repo": "acme/widgets", "number": 7, "title": "fix: a | b", "url": "https://github.com/acme/widgets/pull/7",
                    "created_at": "2026-12-20T00:00:00Z", "merged_at": "2026-12-22T00:00:00Z"},
                   {"repo": "acme/tools", "number": 3, "title": "fix: old", "url": "https://github.com/acme/tools/pull/3",
                    "created_at": "2026-12-10T00:00:00Z", "merged_at": "2026-12-11T00:00:00Z"}],
        "open": [{"repo": "acme/x", "number": 9, "title": "t", "url": "u", "created_at": "2026-12-21T00:00:00Z",
                  "merged_at": None}]}
README = "# x\n\n<!-- merged-prs:start -->\nold\n<!-- merged-prs:end -->\n\nrest\n"


def test_block_uses_notes_and_falls_back_to_repo_and_title():
    notes = {"https://github.com/acme/tools/pull/3": {"label": "Acme Tools #3", "note": "Plain words"}}
    block = prs.render_table(DATA, notes, "27 December 2026")
    assert block.startswith(prs.START) and block.endswith(prs.END)
    assert "**2 pull requests merged" in block and "as of 27 December 2026" in block
    assert "| [widgets #7](https://github.com/acme/widgets/pull/7) | fix: a \\| b |" in block  # a pipe can't split the row
    assert "| [Acme Tools #3](https://github.com/acme/tools/pull/3) | Plain words |" in block
    assert block.index("widgets #7") < block.index("Acme Tools #3")  # newest first, as given


def test_update_readme_keeps_the_rest_and_needs_markers():
    out = prs.update_readme(README, prs.render_table(DATA, {}, "27 December 2026"))
    assert out.startswith("# x\n\n<!-- merged-prs:start -->\n**2 pull") and out.endswith("<!-- merged-prs:end -->\n\nrest\n")
    with pytest.raises(ValueError):
        prs.update_readme("no markers", "x")


def test_second_run_with_same_data_changes_nothing(tmp_path, monkeypatch):
    (tmp_path / "README.md").write_text(README)
    monkeypatch.setattr(prs, "collect", lambda token: json.loads(json.dumps(DATA)))
    assert prs.main(["--root", str(tmp_path)]) == 0
    first = (tmp_path / "data/prs.json").read_text(), (tmp_path / "README.md").read_text()
    assert json.loads(first[0])["merged_count"] == 2
    assert prs.main(["--root", str(tmp_path), "--check"]) == 0  # nothing new: no commit, the date stays
    assert prs.main(["--root", str(tmp_path)]) == 0
    assert ((tmp_path / "data/prs.json").read_text(), (tmp_path / "README.md").read_text()) == first


def test_new_merge_is_reported_by_check(tmp_path, monkeypatch):
    (tmp_path / "README.md").write_text(README)
    monkeypatch.setattr(prs, "collect", lambda token: json.loads(json.dumps(DATA)))
    prs.main(["--root", str(tmp_path)])
    more = json.loads(json.dumps(DATA))
    more["merged"].insert(0, {**more["merged"][0], "number": 8, "url": "https://github.com/acme/widgets/pull/8"})
    more["merged_count"] = 3
    monkeypatch.setattr(prs, "collect", lambda token: more)
    assert prs.main(["--root", str(tmp_path), "--check"]) == 1


def test_readme_shows_featured_merges_first_and_links_the_full_list():
    notes = {"https://github.com/acme/tools/pull/3": {"featured": True}}
    block = prs.render_summary(DATA, notes, "29 December 2026")
    assert "**2 pull requests merged" in block
    assert block.index("tools #3") < block.index("widgets #7")  # featured first, then the newest
    assert f"[See all 2 merged pull requests]({prs.MERGED_FILE})" in block
    assert len(prs.featured(DATA, notes, n=1)) == 1


def test_main_writes_the_full_list_to_its_own_file(tmp_path, monkeypatch):
    (tmp_path / "README.md").write_text(README)
    monkeypatch.setattr(prs, "collect", lambda token: json.loads(json.dumps(DATA)))
    assert prs.main(["--root", str(tmp_path)]) == 0
    full = (tmp_path / prs.MERGED_FILE).read_text()
    assert full.startswith("# Merged pull requests") and "widgets #7" in full and "tools #3" in full
    assert "See all 2 merged pull requests" in (tmp_path / "README.md").read_text()
