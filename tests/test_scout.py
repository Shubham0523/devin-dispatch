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
                 "@lagru is this issue open for implementation? I'd like to contribute",
                 "Happy to send a PR once you indicate which way you would like this to go."]:
        assert r(issue(comments={"totalCount": 1, "nodes": [{"body": body}]})) == "claimed", body
    assert r(issue(comments={"totalCount": 1, "nodes": [{"body": "Thanks for reporting, confirmed."}]})) is None


def test_issue_closed_to_contributors():
    body = "❌ **This issue is not open for contribution.** Visit the guidelines."
    assert r(issue(body=body)) == "not open to outside contributors"
    assert r(issue(body="**This issue is reserved for a maintainer implementation.**")) == "not open to outside contributors"
    assert r(issue(body="A normal bug report")) is None


def test_author_offering_a_pr_in_the_body_counts_as_a_claim():
    assert r(issue(body="Repro...\n\nHappy to send a PR once you pick an option.")) == "claimed"


def test_open_to_prs():
    from devin_dispatch.scout import open_to_prs

    def pr(who, merged=True, title="fix: x", fork=True):
        return {"isCrossRepository": fork, "mergedAt": "2026-12-01" if merged else None, "title": title,
                "author": {"login": who}}

    good, refused = [pr(w) for w in "abcabcabc"], pr("z", merged=False)
    assert open_to_prs({}, "Send us a PR!", [*good, refused]) == (
        True, "9 of the last 10 closed outside PRs merged; 9 were code, from 3 people")
    assert open_to_prs({"pull_request_creation_policy": "collaborators_only"}, "", good) == (
        False, "only collaborators can open PRs")
    assert not open_to_prs({}, "**We are not accepting code pull requests at this time.**", good)[0]
    assert not open_to_prs({}, "", [refused] * 27 + [pr("a")] + [pr("a", fork=False)] * 50)[0]
    assert open_to_prs({}, "", [refused] * 3)[0]  # too few to judge
    assert open_to_prs({}, "We do not accept PRs without tests.", good)[0]
    # one insider working from a fork, or docs and dependency bumps only, is not an open door
    assert not open_to_prs({}, "", [pr("insider")] * 16)[0]
    assert not open_to_prs({}, "", [pr(w, title="docs: add plugin") for w in "abcdefghijkl"])[0]
    # some teams land the fix through their own PR and close the original with a note
    def closed_with(who, note, by="boss"):
        return pr(who, merged=False) | {"comments": [{"author": {"login": by}, "body": note}]}

    taken = [closed_with(w, "Thank you! Your fix is on `main` via #1224, with your authorship kept.") for w in "abc"]
    taken += [closed_with("d", "Everything here has landed via #1210.")]
    assert open_to_prs({}, "", [*taken, *[refused] * 6])[0]
    assert not open_to_prs({}, "", [*[closed_with(w, "Superseded by #9, we fixed it differently.") for w in "abcd"],
                                    *[refused] * 6])[0]
    assert not open_to_prs({}, "", [*[closed_with(w, "This is on main via #3", by=w) for w in "abcd"],
                                    *[refused] * 6])[0]
    # a good merge rate can hide a long queue, so it is shown
    assert open_to_prs({}, "", good, waiting=120)[1].endswith("; 120 outside PRs waiting")
