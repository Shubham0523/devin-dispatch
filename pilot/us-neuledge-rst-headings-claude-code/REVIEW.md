# Neuledge Context: lost reStructuredText headings

- Verdict: verified. The fix was right but too careful: it wanted a blank line after a title's underline, which NumPy and Celery don't have. Found by measuring on real docs, checked against docutils, and removed before the PR. Two tests were adjusted to match.
- Real docs of 11 projects, 5,124 headings: 1,424 missing before, 132 with the agent's version, 28 in the PR.
- 3 of 4 new tests fail on the old code; all 423 pass.
- PR: https://github.com/neuledge/context/pull/256
