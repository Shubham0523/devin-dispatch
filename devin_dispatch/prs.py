"""Keep the merged pull request list current: data/prs.json for the website, MERGED_PRS.md, and the README's short list.

Runs on a timer as a GitHub Action (.github/workflows/update-prs.yml). Standard library only, so the Action needs no
install. GitHub search finds the author's pull requests in other people's repos since SINCE; a hand-written label and
one-line note per pull request live in data/pr-notes.json, and a new one falls back to its repo name and title.

    python -m devin_dispatch.prs            # refresh data/prs.json and the README
    python -m devin_dispatch.prs --check    # exit 1 if either would change
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AUTHOR = "Shubham0523"
SINCE = "2026-12-01"  # pull requests made with this tool; older ones were made by hand
START, END = "<!-- merged-prs:start -->", "<!-- merged-prs:end -->"
MERGED_FILE = "MERGED_PRS.md"
FEATURED = 5  # merges the README shows
API = "https://api.github.com/search/issues"


def search(query: str, token: str | None) -> list[dict[str, Any]]:
    """Every result of a GitHub issue search (pull requests here), up to the API's 1,000."""
    items: list[dict[str, Any]] = []
    for page in range(1, 11):
        url = f"{API}?{urllib.parse.urlencode({'q': query, 'per_page': 100, 'page': page})}"
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                                   "User-Agent": "patch-and-prove-prs"})
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.load(resp)
        if body.get("incomplete_results"):
            raise RuntimeError("GitHub returned incomplete search results; try again later")
        items += body["items"]
        if len(items) >= body["total_count"] or not body["items"]:
            return items
    return items


def _repo(item: dict[str, Any]) -> str:
    return item["repository_url"].split("/repos/", 1)[1]


def collect(token: str | None, author: str = AUTHOR, since: str = SINCE) -> dict[str, Any]:
    base = f"is:pr author:{author} -user:{author}"
    merged = search(f"{base} is:merged merged:>={since}", token)
    open_ = search(f"{base} is:open created:>={since}", token)

    def row(i: dict[str, Any]) -> dict[str, Any]:
        return {"repo": _repo(i), "number": i["number"], "title": i["title"], "url": i["html_url"],
                "created_at": i["created_at"], "merged_at": (i.get("pull_request") or {}).get("merged_at")}

    merged_rows = sorted((row(i) for i in merged), key=lambda r: r["merged_at"] or "", reverse=True)
    open_rows = sorted((row(i) for i in open_), key=lambda r: r["created_at"], reverse=True)
    return {"author": author, "since": since, "merged_count": len(merged_rows), "open_count": len(open_rows),
            "merged": merged_rows, "open": open_rows}


def _row_md(r: dict[str, Any], notes: dict[str, dict[str, Any]]) -> str:
    n = notes.get(r["url"], {})
    label = n.get("label") or f"{r['repo'].split('/')[1]} #{r['number']}"
    note = (n.get("note") or r["title"]).replace("|", "\\|")
    return f"| [{label}]({r['url']}) | {note} |"


def _merged_q(data: dict[str, Any]) -> str:
    q = urllib.parse.quote_plus
    return f"https://github.com/pulls?q={q(f'is:pr author:{data['author']} is:merged merged:>={data['since']}')}"


def render_table(data: dict[str, Any], notes: dict[str, dict[str, Any]], as_of: str) -> str:
    """The MERGED_PRS.md block between the markers: the count line and one row per merged pull request."""
    lines = [START,
             f"**{data['merged_count']} pull requests merged by other companies' maintainers** "
             f"(as of {as_of}; [see the live list on GitHub]({_merged_q(data)})):", "",
             "| Project | What was fixed |", "|---|---|"]
    lines += [_row_md(r, notes) for r in data["merged"]]
    lines.append(END)
    return "\n".join(lines)


def featured(data: dict[str, Any], notes: dict[str, dict[str, Any]], n: int = FEATURED) -> list[dict[str, Any]]:
    """The merges the README shows: those marked "featured" in data/pr-notes.json, newest first, then the newest."""
    marked = [r for r in data["merged"] if notes.get(r["url"], {}).get("featured")]
    rest = [r for r in data["merged"] if r not in marked]
    return (marked + rest)[:n]


def render_summary(data: dict[str, Any], notes: dict[str, dict[str, Any]], as_of: str,
                   stats: dict[str, Any] | None = None) -> str:
    """The README block: the headline numbers, a few standout merges, and a link to the full list."""
    projects = len({r["repo"].lower() for r in data["merged"]})
    lines = [START, f"- **{data['merged_count']} pull requests merged** by the maintainers of {projects} projects "
                    f"(as of {as_of})"]
    if stats and stats.get("runs"):
        s = stats
        lines += [f"- **{round(100 * s['passed'] / s['runs'])}%** of {s['runs']} runs passed the project's own tests, "
                  f"run by the tool, not the agent",
                  f"- **{s['proven']} of {s['proof_checked']}** checked fixes came with a test that fails before the fix "
                  f"and passes after",
                  f"- **${s['median_cost']:.2f}** typical cost of one run, about {s['median_minutes']} minutes",
                  f"- The agent said \"tests pass\" when they didn't in {s['overclaim']} of {s['claims_checked']} "
                  f"checked runs, and was too cautious in {s['underclaim']}. That is why the tool checks for itself."]
    lines += ["", "A few of the merged fixes:", "", "| Project | What was fixed |", "|---|---|"]
    lines += [_row_md(r, notes) for r in featured(data, notes)]
    lines += ["", f"[See all {data['merged_count']} merged pull requests]({MERGED_FILE}), "
                  f"or the [live list on GitHub]({_merged_q(data)}).", END]
    return "\n".join(lines)


def _stats(root: Path) -> dict[str, Any] | None:
    """Run numbers from pilot/, the same ones the public page shows; None when there are no runs."""
    if not (root / "pilot").is_dir():
        return None
    from .report import track_logs
    from .site import run_stats
    return run_stats(track_logs(root / "pilot"))


MERGED_HEADER = """# Merged pull requests

Every fix made with Patch & Prove that another project's maintainers merged, newest first. This file updates itself
every 15 minutes. Back to the [README](README.md).

"""


def update_readme(readme: str, block: str) -> str:
    start, end = readme.find(START), readme.find(END)
    if start < 0 or end < start:
        raise ValueError(f"README has no {START} ... {END} block")
    return readme[:start] + block + readme[end + len(END):]


def _as_of(now: datetime) -> str:
    return f"{now.day} {now:%B %Y}"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--check", action="store_true", help="exit 1 if the files would change, write nothing")
    args = p.parse_args(argv)
    root = args.root
    data = collect(os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
    notes_path, data_path = root / "data/pr-notes.json", root / "data/prs.json"
    readme_path, merged_path = root / "README.md", root / MERGED_FILE
    notes = json.loads(notes_path.read_text()) if notes_path.exists() else {}

    old_data = json.loads(data_path.read_text()) if data_path.exists() else {}
    same = {k: v for k, v in old_data.items() if k != "updated_at"} == data
    # the date in the files and updated_at only move when the list itself changed, so a quiet run commits nothing
    now = datetime.now(timezone.utc)
    updated = old_data.get("updated_at") if same and old_data.get("updated_at") else now.isoformat(timespec="seconds")
    as_of = _as_of(datetime.fromisoformat(updated))
    new_data = json.dumps({**data, "updated_at": updated}, indent=1) + "\n"
    readme = readme_path.read_text()
    new_readme = update_readme(readme, render_summary(data, notes, as_of, _stats(root)))
    merged = merged_path.read_text() if merged_path.exists() else MERGED_HEADER + START + "\n" + END + "\n"
    new_merged = update_readme(merged, render_table(data, notes, as_of))

    files = ((data_path, data_path.read_text() if data_path.exists() else "", new_data),
             (readme_path, readme, new_readme), (merged_path, merged_path.read_text() if merged_path.exists() else "", new_merged))
    changed = [str(p) for p, old, new in files if old != new]
    if args.check:
        print("would change: " + ", ".join(changed) if changed else "up to date")
        return 1 if changed else 0
    data_path.parent.mkdir(parents=True, exist_ok=True)
    for p, _, new in files:
        p.write_text(new)
    print(f"{data['merged_count']} merged, {data['open_count']} open; "
          + ("updated " + ", ".join(changed) if changed else "nothing changed"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
