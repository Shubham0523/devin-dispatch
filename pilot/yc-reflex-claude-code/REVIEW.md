# Live pilot: Claude Code on 2 open Reflex issues (YC W23)

**Agent:** Claude Code (headless, Sonnet), run with `patch-and-prove run --agent claude-code`. This is not a Devin run.
**Date:** 2026-12-08.
**Spend:** $1.48 API-equivalent in total, about 12 minutes of agent time.
Nothing was pushed or posted. The agent's work stays on local commits until a human reviews it and decides.

## How the issues were chosen

We shortlisted 14 promising issues across 6 YC-backed repos (LiteLLM, Reflex, Skyvern, Browser Use, Ragas, mem0). 12 of them were unusable:

- 10 already had a competing PR or someone claiming them
- 2 targeted code that Browser Use's 1.0 rewrite had deleted

Both issues we kept were filed and scoped by a Reflex maintainer, with no PR and no claim. Triage is most of the work: dispatching all 14 would have created 12 duplicate or dead PRs.

## Results

| Issue | Agent outcome | Cost | Diff | Human review verdict |
|---|---|---|---|---|
| [#7013](https://github.com/reflex-dev/reflex/issues/7013) Memoize `RadixThemesColorModeProvider` | changes_ready, tests pass | $0.87 | +95 / -1, 4 files | **Worth submitting**, with the caveats below |
| [#6436](https://github.com/reflex-dev/reflex/issues/6436) Dev server serves `.md` without a charset | changes_ready, tests pass | $0.61 | +88 / -1, 3 files | **Not ready**: unverified against a real Vite server, and the scope needs a maintainer decision first |

Diffs: [`diffs/`](diffs/). Raw log: [`results.jsonl`](results.jsonl).

### #7013: review notes

- **The change:** a `functools.cache` on a helper that builds the provider once.
- **Tests:** two real tests. The second checks that `App._app_root` never mutates the shared instance, which is the maintainer's main correctness worry. Re-run by the reviewer: 429 radix and app tests pass.
- **Benchmark:** the agent added a codspeed benchmark with 50 Radix cards, as the issue asked. Its local A/B numbers, which the reviewer has not reproduced:
  - many-Radix page: -4.0%
  - repeated stateful page: -5.4%
  - other pages: within noise
- **Caveats to state in the PR:**
  - the cache lives for the whole process, while the maintainer suggested a per-compile cache might fit better
  - a third-party plugin that mutates app wraps in place could leak changes between compiles
  - the maintainer said to close the issue if the gain is within noise; CI codspeed decides that

### #6436: review notes

- **The change:** a Vite dev-server middleware in the framework's `vite.config.js` template that sets `text/markdown; charset=utf-8` for `.md` requests.
- **Not verified against a running Vite server.** The fix depends on Vite's static file handler keeping a Content-Type that was set earlier.
- **Scope is a maintainer call:**
  - it changes every Reflex app's dev server, not only the docs app
  - one maintainer suggested fixing it in Cloudflare headers instead
- **Type is a maintainer call:** `text/markdown` may make some browsers download the file instead of showing it. `text/plain; charset=utf-8` would be the smaller change.
- **Recommendation:** ask on the issue which scope they want before opening a PR.

## What the agent's self-report got right

Both reports listed blockers that matched the reviewer's own concerns:

- the process-wide cache vs a per-compile cache
- no real Vite run
- the scope question

That is the behaviour the rules ask for ("review your own diff adversarially, list what a maintainer would object to"). Unlike the dask replay, nothing here contradicts the self-reports. They were simply checked, not trusted.
