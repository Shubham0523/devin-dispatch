"""Before calling a bug new: look for open PRs and issues upstream that already touch the same code.

The agent works offline, so it cannot know someone already fixed the bug. From the diff we take the changed source
files and the functions the hunks sit in, then search the repo's open PRs and issues for those names. A PR that also
edits one of the same files is a likely duplicate; a name match alone is a lead to read.

PRs closed without merging count too: the maintainers may have already said no to the same fix.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any, Callable

from .backends import _git, test_files_in

_HUNK_FN = re.compile(r"^@@[^@]*@@\s*(?:export\s+(?:default\s+)?)?(?:pub\s+)?(?:async\s+)?"
                      r"(?:def|function|func|fn|class|const|let|var|interface|type)?"
                      r"\s*(?:\([^)]*\)\s*)?([A-Za-z_][A-Za-z0-9_]{3,})", re.M)


_KEYWORDS = {"impl", "from", "import", "return", "async", "await", "export", "default", "public", "private", "static",
             "self", "this", "None", "null", "true", "false", "True", "False", "else", "elif", "with", "while"}
# nearly every PR edits the changelog, so sharing it says nothing
_DOCS = re.compile(r"\.(md|mdx|rst)$|(^|/)(changelogs?|\.changeset|\.release-intents)/", re.I)
_FIX = re.compile(r"\b(fix|bug|correct|preserve|handle|reject|prevent|support|keep|escape)", re.I)
_IDENT = re.compile(r"\b(?:[a-z]+_[a-z0-9_]+|[a-z]+[A-Z][A-Za-z0-9]+)\b")


def changed_symbols(cwd: Path, base_sha: str) -> tuple[list[str], list[str]]:
    """(source files changed, function/class names the changed hunks sit in)."""
    changed = _git(["diff", "--name-only", base_sha, "HEAD"], cwd=cwd).splitlines()
    files = [f for f in changed if f not in test_files_in(changed) and not _DOCS.search(f)]
    if not files:
        return [], []
    diff = _git(["diff", "-U0", base_sha, "HEAD", "--", *files], cwd=cwd, strip=False)
    names = [n for n in dict.fromkeys(_HUNK_FN.findall(diff)) if n not in _KEYWORDS][:5]
    # identifiers on the added lines (`token_cost=golden.token_cost`) often name the bug better than the enclosing
    # function, which in a big class can be shared by dozens of unrelated PRs
    added = "\n".join(line[1:] for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++"))
    for word in _IDENT.findall(added):
        if word not in names and len(names) < 8:
            names.append(word)
    return files, names


def _gh(args: list[str]) -> list[dict[str, Any]]:
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    return json.loads(r.stdout or "[]") if r.returncode == 0 else []


def find_dupes(repo: str, files: list[str], names: list[str],
               gh: Callable[[list[str]], list[dict[str, Any]]] = _gh) -> list[dict[str, Any]]:
    """Open PRs/issues in repo that mention a changed name; PRs editing a changed file are flagged `same_file`."""
    seen: dict[str, dict[str, Any]] = {}
    for name in names:
        for kind in ("prs", "issues"):
            for hit in gh(["search", kind, "--repo", repo, "--state", "open", name, "--limit", "10",
                           "--json", "number,title,url"]):
                seen.setdefault(hit["url"], {**hit, "kind": kind[:-1], "matched": name})
        for hit in gh(["search", "prs", "--repo", repo, "--state", "closed", name, "is:unmerged", "--limit", "10",
                       "--json", "number,title,url"]):
            seen.setdefault(hit["url"], {**hit, "kind": "pr", "matched": name, "declined": True})
    for issue in [h for h in seen.values() if h["kind"] == "issue"]:
        for hit in gh(["search", "prs", "--repo", repo, "--state", "open", f"#{issue['number']}", "--limit", "5",
                       "--json", "number,title,url"]):
            seen.setdefault(hit["url"], {**hit, "kind": "pr", "matched": f"#{issue['number']}"})
    for hit in seen.values():
        if hit["kind"] == "pr":
            pr_files = gh(["pr", "view", hit["url"], "--json", "files", "--jq", "[.files[].path]"])
            hit["same_file"] = bool(set(pr_files) & set(files)) if isinstance(pr_files, list) else False
    return sorted(seen.values(), key=lambda h: (not h.get("same_file"), h["kind"] != "pr"))


def known_work(repo: str, limit: int = 200, max_chars: int = 30000,
               gh: Callable[[list[str]], list[dict[str, Any]]] = _gh) -> str | None:
    """A prompt rule listing the repo's open PRs and issues, so a bug hunt skips bugs someone already reported.

    Three of the first seven YC bug hunts found a real bug that already had an open PR; checking after the run
    (`dupes`) catches that but wastes the run.
    """
    titles = []
    for kind in ("pr", "issue"):
        # every open PR (only fix-like titles are kept, so this stays small); the newest issues
        for item in gh([kind, "list", "--repo", repo, "--state", "open", "--limit", str(1000 if kind == "pr" else limit),
                        "--json", "number,title"]):
            # busy repos have hundreds open: keep bug reports and fixes, drop dependency bumps, features, docs
            if kind == "pr" and not _FIX.search(item["title"]):
                continue
            titles.append(f"#{item['number']} {item['title']}")
    # a fix the maintainers closed unmerged was often declined on purpose; newest first, kept to a quarter of the space
    declined: list[str] = []
    for item in gh(["pr", "list", "--repo", repo, "--state", "closed", "--search", "is:unmerged", "--limit", "200",
                    "--json", "number,title"]):
        if _FIX.search(item["title"]) and len(" | ".join(declined)) + len(item["title"]) < max_chars // 4:
            declined.append(f"#{item['number']} {item['title']}")
    refused = ("These fixes were closed without merging, often because the maintainers declined them. Do not propose "
               "them again: " + " | ".join(declined)) if declined else ""
    if not titles:
        return refused or None
    while len(" | ".join(titles)) > max_chars:  # newest of each kind come first, so the oldest go
        titles.pop()
    return ("These bugs are already reported or being fixed upstream (open PRs and issues). Do not pick one of "
            "them, or anything in the same function they touch; find a different bug: " + " | ".join(titles)
            + (". " + refused if refused else ""))
