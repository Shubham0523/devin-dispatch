"""Find issues worth dispatching: filed by the project's own team, with no PR, no assignee and no claim."""
from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass

TEAM = {"MEMBER", "OWNER", "COLLABORATOR"}
CLAIM = re.compile(
    r"\b(i'?d (like|love) to (work|take|pick|try|contribute)|open for (implementation|contribution)|i('?m| am) (working|on it)|can i (work|take)|"
    r"assign (it |this )?(to )?me|pick (this|it) up|i'?ll (take|work|try)|i have a (working )?fix|happy to (send|open|submit) a (pr|pull request))",
    re.I,
)

CLOSED = re.compile(
    r"not open for contribution|reserved for (a )?maintainer|not open for (outside |external )?contributors|"
    r"help wanted: no|will be closed and pointed here",
    re.I,
)

QUERY = """query($o:String!,$n:String!){repository(owner:$o,name:$n){issues(states:OPEN,first:100,
orderBy:{field:CREATED_AT,direction:DESC}){nodes{number title url body createdAt authorAssociation author{login}
assignees(first:1){totalCount} labels(first:8){nodes{name}} comments(last:6){totalCount nodes{body}}
timelineItems(itemTypes:[CROSS_REFERENCED_EVENT,CONNECTED_EVENT],first:20){nodes{__typename
... on CrossReferencedEvent{source{__typename}}}}}}}}"""


@dataclass
class Candidate:
    repo: str
    number: int
    title: str
    url: str
    author: str
    created: str
    comments: int
    labels: list[str]


def linked_prs(issue: dict) -> int:
    return sum(
        1
        for ev in issue["timelineItems"]["nodes"]
        if ev["__typename"] == "ConnectedEvent" or (ev.get("source") or {}).get("__typename") == "PullRequest"
    )


def reject_reason(issue: dict, since: str, max_comments: int, team_only: bool) -> str | None:
    """Why an issue is not worth dispatching, or None if it is a candidate."""
    if issue["createdAt"] < since:
        return "old"
    if team_only and issue["authorAssociation"] not in TEAM:
        return "not filed by the team"
    if issue["assignees"]["totalCount"]:
        return "assigned"
    if CLOSED.search(issue.get("body") or ""):
        return "not open to outside contributors"
    if linked_prs(issue):
        return "has a PR"
    if issue["comments"]["totalCount"] > max_comments:
        return "busy thread"
    if any(CLAIM.search(c.get("body") or "") for c in [issue, *issue["comments"]["nodes"]]):
        return "claimed"
    return None


def scout_repo(repo: str, since: str, max_comments: int, team_only: bool) -> tuple[list[Candidate], dict[str, int]]:
    owner, name = repo.split("/", 1)
    out = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={QUERY}", "-F", f"o={owner}", "-F", f"n={name}"],
        capture_output=True, text=True, check=True,
    ).stdout
    issues = json.loads(out)["data"]["repository"]["issues"]["nodes"]
    found, rejected = [], {}
    for i in issues:
        why = reject_reason(i, since, max_comments, team_only)
        if why:
            rejected[why] = rejected.get(why, 0) + 1
            continue
        found.append(Candidate(repo, i["number"], i["title"], i["url"], (i["author"] or {}).get("login", "?"),
                               i["createdAt"][:10], i["comments"]["totalCount"],
                               [lb["name"] for lb in i["labels"]["nodes"]]))
    return found, rejected


# "we do not accept PRs without tests" is a condition, not a closed door
_NO_CODE_PRS = re.compile(
    r"(not (yet |currently )?(accepting|taking)|(do not|don't) accept) (any )?(external |outside |code )*"
    r"(pull requests|PRs|contributions)\b(?! (without|that|unless|which|if|with|for|to|from|where))", re.I)


# some teams land an outside fix through a PR of their own and close the original with a note
_LANDED_ELSEWHERE = re.compile(
    r"\b(is|are|it's) (now )?(on|in) `?(main|master|trunk|develop)`? (via|in|with|through|as)\b|"
    r"\b(landed|merged|cherry-picked|shipped) (it |this |them )?(in|via|as|into|through|with) (PR )?(#\d+|https://|[0-9a-f]{7,40}\b|`?(main|master)\b)",
    re.I)


def _landed(pr: dict) -> bool:
    # a private team member shows up as CONTRIBUTOR, so only the PR's own author is ruled out
    who = (pr.get("author") or {}).get("login")
    return bool(pr.get("mergedAt")) or any(
        (c.get("author") or {}).get("login") != who and _LANDED_ELSEWHERE.search(c.get("body") or "")
        for c in pr.get("comments") or [])


QUEUE_CAP = 300  # how many open PRs we list
_NOT_A_FIX = re.compile(r"(docs?|chore|build|ci)(\([^)]*\))?!?:|bump |update readme", re.I)


def open_to_prs(meta: dict, contributing: str, closed_prs: list[dict], waiting: int = 0) -> tuple[bool, str]:
    """Can an outsider's fix land here? (yes/no, why). Asked before a run, so no money is spent on a closed door."""
    outside = [p for p in closed_prs if p.get("isCrossRepository")]
    landed = [p for p in outside if _landed(p)]
    merged = len(landed)
    # dependency bumps and docs say nothing about whether a stranger's bug fix gets in
    code = [p for p in landed if not _NOT_A_FIX.match(p.get("title") or "")]
    people = {(p.get("author") or {}).get("login") for p in code}
    rate = (f"{merged} of the last {len(outside)} closed outside PRs merged; "
            f"{len(code)} were code, from {len(people)} people")
    if waiting:
        rate += f"; {waiting}{'+' if waiting >= QUEUE_CAP else ''} outside PRs waiting"
    if meta.get("archived"):
        return False, "archived"
    if meta.get("pull_request_creation_policy") == "collaborators_only":
        return False, "only collaborators can open PRs"
    said_no = _NO_CODE_PRS.search(re.sub(r"[*_\s]+", " ", contributing))
    if said_no:
        return False, f'CONTRIBUTING says "{said_no.group(0)}"'
    if len(outside) >= 10 and merged / len(outside) < 0.2:
        return False, rate
    if len(outside) >= 10 and len(people) < 3:
        return False, rate
    return True, rate


def check_repo(repo: str) -> tuple[bool, str]:
    def gh(*args: str) -> str:
        return subprocess.run(["gh", *args], capture_output=True, text=True).stdout

    meta = json.loads(gh("api", f"repos/{repo}") or "{}")
    if "full_name" not in meta:
        return False, "repo not found"
    contributing = ""
    for path in ("CONTRIBUTING.md", ".github/CONTRIBUTING.md", "docs/CONTRIBUTING.md"):
        text = gh("api", f"repos/{repo}/contents/{path}", "-H", "Accept: application/vnd.github.raw")
        if text and not text.startswith('{"message"'):
            contributing = text
            break
    prs = gh("pr", "list", "-R", repo, "--state", "closed", "--limit", "100", "--json",
             "isCrossRepository,mergedAt,title,author,comments")
    queue = gh("pr", "list", "-R", repo, "--state", "open", "--limit", str(QUEUE_CAP), "--json", "isCrossRepository",
               "--jq", "[.[]|select(.isCrossRepository)]|length")
    return open_to_prs(meta, contributing, json.loads(prs or "[]"), int(queue or 0))
