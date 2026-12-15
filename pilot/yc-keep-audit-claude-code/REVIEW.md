# Keep bug hunt (Claude Code), Keep, YC W2023

**Bug:** a Datadog alert whose tags don't include the word `monitor` is not created in Keep. `_format_alert`
(`keep/providers/datadog_provider/datadog_provider.py`) calls `tags_list.remove("monitor")`, which raises `ValueError`
when the tag is missing. Keep records a processing error instead of the alert.
**Fix:** delete that one line. The same function already removes the tag safely a few lines later.

- **verified** and **proven**: three new test cases fail on the old code and pass with the fix.
- Easy reproduction: **all three of Keep's own sample Datadog payloads (`alerts_mock.py`) crash the old code as written.**
  Their simulator hides this, because it swaps in tags that include `monitor`.
- Regression check in review: ten tag formats on old and new code. Every one that worked before gives the same result.
- New: main still has the line; no open issue or PR found. Mutation check: nothing to mutate (a deleted line).
- Impact: high when it happens (a missing alert). Datadog normally adds `monitor`, so it mostly affects custom payloads
  and empty tags. How often that happens in practice is not known.
- **Best PR candidate so far.** Keep merges outside PRs often and asks for nothing special. Disclose AI help.
- Cost $0.69. Self-report correct. One gunicorn test is flaky and unrelated.
