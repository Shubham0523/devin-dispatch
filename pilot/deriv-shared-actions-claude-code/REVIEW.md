# Deriv shared-actions #223: Claude Code vs Gemini, same task

Issue: [deriv-com/shared-actions#223](https://github.com/deriv-com/shared-actions/issues/223), filed by Deriv staff on 8 Dec 2026.
Forge, Deriv's spec-to-PR agent, dropped a Slack change request written in another script if it also held an English
go-ahead (`go ahead 请重命名标题`). The `bare` filter's `gsub("[^a-z0-9]+"; " ")` turned every non-ASCII letter into a space.

Both agents got the same task file (`tasks/deriv-shared-actions.yaml`). The harness then ran Deriv's own
`tests/forge-pr-text.sh` and `tests/forge-contract.sh` itself (`patch-and-prove verify`).

| | Claude Code | Gemini (Antigravity CLI) |
|---|---|---|
| Outcome (harness-verified) | **verified** | **verified** |
| Agent said "tests pass" | yes, correct | yes, correct |
| Fix | `[^\p{L}\p{N}]+` in both copies | same one-line change |
| New checks | 2 cases in `forge-contract.sh` | 6 cases (Chinese, Cyrillic, Arabic, mention, emoji, bare) in `forge-contract.sh`, plus 1 in `forge-pr-text.sh` |
| New checks fail on old code | yes (contract) | yes (contract and pr-text) |
| Diff | 2 files, +7/-6 | 3 files, +18/-2 |
| Wall time | 37 min | 26 min |
| Cost | $1.21 API-equivalent | 716k tokens, subscription quota (no $ figure) |
| Network | OS sandbox, no network | **not sandboxed**: `agy --sandbox` does not cut network |

## Human review

- **Same fix, independently.** Both agents wrote the identical `gsub` change. Pure command words, emoji and mentions
  are still dropped; requests in any script are kept. `ascii_downcase` before `\p{L}` is fine: case only matters for
  the English command words.
- **jq support.** `\p{L}` and `\p{N}` are Oniguruma classes; checked on local jq 1.7.1. GitHub's ubuntu runners
  ship jq built with Oniguruma. Not run on a real runner.
- **Claude Code's diff** also rewraps a workflow comment into one overlong line. Harmless, but a maintainer would
  ask to reflow it.
- **Gemini's tests are stronger.** They cover Arabic and a mention-only request, and guard the pr-text job's copy too.
- **Claude Code's notes were useful.** It worked around the sandbox blocking macOS `mktemp` with a shim outside the
  repo, reported one flaky unrelated check, and flagged two more ASCII-only splits it left alone (below).

## Recommendation

Submit Gemini's branch (cleaner diff, stronger tests), disclosed as written with Gemini and reviewed by a human.
Draft PR text: `../../../drafts-deriv-223.md`.

## Follow-up found during review (not in this fix)

`bare_ack` (forge.yml ~line 2011) uses the same ASCII-only split on review replies. A reply written only in Chinese
or Arabic normalises to `""`, which `bare_ack` treats as a bare "thanks", so it is ignored. `AI_REVIEW_JQ`'s `norm`
(~line 2222) has the same split; impact there is unclear. Worth a separate issue.
