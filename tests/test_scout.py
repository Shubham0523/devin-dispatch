from devin_dispatch.scout import reject_reason


def issue(**kw):
    base = {
        "createdAt": "2026-11-01T00:00:00Z",
        "authorAssociation": "MEMBER",
        "assignees": {"totalCount": 0},
        "comments": {"totalCount": 0, "nodes": []},
        "timelineItems": {"nodes": []},
    }
    base.update(kw)
    return base


def r(i, team_only=True):
    return reject_reason(i, "2026-08-01", 3, team_only)


def test_free_team_issue_is_a_candidate():
    assert r(issue()) is None


def test_rejections():
    assert r(issue(createdAt="2026-07-01T00:00:00Z")) == "old"
    assert r(issue(authorAssociation="NONE")) == "not filed by the team"
    assert r(issue(authorAssociation="NONE"), team_only=False) is None
    assert r(issue(assignees={"totalCount": 1})) == "assigned"
    assert r(issue(comments={"totalCount": 4, "nodes": []})) == "busy thread"


def test_linked_pr_from_cross_reference_or_connection():
    xref = {"nodes": [{"__typename": "CrossReferencedEvent", "source": {"__typename": "PullRequest"}}]}
    issue_ref = {"nodes": [{"__typename": "CrossReferencedEvent", "source": {"__typename": "Issue"}}]}
    connected = {"nodes": [{"__typename": "ConnectedEvent"}]}
    assert r(issue(timelineItems=xref)) == "has a PR"
    assert r(issue(timelineItems=connected)) == "has a PR"
    assert r(issue(timelineItems=issue_ref)) is None


def test_claim_comments():
    for body in ["I'd like to work on this", "Can I take this?", "I have a working fix where...", "please assign me",
                 "@lagru is this issue open for implementation? I'd like to contribute"]:
        assert r(issue(comments={"totalCount": 1, "nodes": [{"body": body}]})) == "claimed in a comment", body
    assert r(issue(comments={"totalCount": 1, "nodes": [{"body": "Thanks for reporting, confirmed."}]})) is None
