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
