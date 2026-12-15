# Monid bug hunt (Claude Code)

**Bug:** `deno task webhook listen` rejects genuine webhooks whose body contains `$$`, `$&` or `$'` (for example `US$'s`).
`renderPayload` (`scripts/webhook.ts`) passes the body to `replaceAll` as a replacement string, where those characters have
a special meaning. The signed text changes, so the signature no longer matches.
**Fix:** use function replacers, so the body is inserted exactly as received. Two lines.

- **verified** and **proven**: the new test fails on the old code and passes with the fix.
- Regression check in review: nine bodies on old and new code. The three broken ones now pass; the other six are unchanged.
  Ordinary prices such as `$5` already worked.
- New: main still has the bug. Of 240 open PRs, only monid-ai/monid#49 touches this file, in different functions.
- Impact: **small.** It is a local developer tool, and one provider (saperly) uses webhooks today. Not a security issue:
  it rejects good messages, it does not accept bad ones. Monid's hosted service is not in this repo, so whether it has the
  same bug is unknown.
- Mutation check: nothing to mutate. Cost $0.64. Self-report correct.
- Fine as a small PR. Disclose AI help.
- **PR opened, Dec 15:** monid-ai/monid#402, retested on current main.
