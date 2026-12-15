# React Email bug hunt (Claude Code), Resend, YC W2023

**Bug:** `<Markdown>` drops the checkbox from task lists. `- [ ] todo` and `- [x] done` both become plain bullets, so the
reader can't tell what is done.
**Fix:** let the markdown library (`marked`) build the list item, then add React Email's own style to it.

- **verified** and **proven**: the new test fails on the old code and passes with the fix.
- Regression check in review: 12 kinds of list, each with and without custom styles. The 9 ordinary kinds give identical
  HTML and text; only the 3 task-list kinds changed.
- Do email apps show checkboxes? By caniemail.com (tested 2019): yes in Gmail, Apple Mail, Yahoo and most Outlook versions;
  no in Outlook for Windows, Proton Mail and HEY.
- **Still missing:** the plain-text version loses the done/not-done state. Ask in the issue whether they want that too, or
  would prefer ☐ / ☑ characters, which work everywhere.
- New: no issue or PR found for it.
- Impact: medium-low; anyone who puts a markdown checklist in an email. They may call it a missing feature.
- They require an open issue before a bug-fix PR, and the person submitting must understand the change.
- Mutation check 1 of 2: no test covers an item without a style. Cost $0.46. The agent reported "tests not passed" because
  of one unrelated test that failed in its sandbox; that test passes in the harness's own check.
