# Live pilot: Claude Code on PriorLabs/tabpfn-extensions #54

**Agent:** Claude Code (headless, Sonnet), run with `patch-and-prove run --agent claude-code`. This is not a Devin run.
**Date:** 2026-12-08.
**Cost:** $0.68 API-equivalent, 4 minutes.
**Diff:** +209 / -7 across 7 files. Nothing was pushed or posted.

## Why this issue

Prior Labs is hiring Forward Deployed Engineers. Its CTO filed [#54](https://github.com/PriorLabs/tabpfn-extensions/issues/54) and tagged it a good first issue. `patch-and-prove check` found it open, with no assignee and no linked PR.

**The ask:** users with both backends installed have no persistent way to choose between the API client and the local package. Today the only option is an environment variable.

## What the agent built

- **`tabpfn_extensions.set_backend("client" | "local")`** saves the choice to `extensions.json`, in the same user config directory that `tabpfn-common-utils` uses.
- **Resolution order:** the `USE_TABPFN_LOCAL` env var, then the saved file, then local (today's default). Nothing changes for current users.
- **Safety:** it refuses to save a backend that isn't installed, which would otherwise break every later import. A corrupt file only warns.
- **One info log line** when both backends are installed and nothing is set. There is no interactive prompt at import.
- **Also:** README section, changelog fragment, `platformdirs` as a direct dependency.

## Reviewer checks

- **Tests:** 32 pass, up from 18, re-run independently. They include a cross-process test: save in one interpreter, then import in fresh ones, using a stub `tabpfn_client` and no model downloads.
- **ruff 0.8.6**, the version pinned in pre-commit: format is clean. Check found one new error, S603 on the test's subprocess call with a fixed argv. The reviewer added a `noqa` in a separate commit.
- **`platformdirs`:** already in the lockfile as a transitive dependency, so the hand-edited `uv.lock` lines only promote it to direct. Worth re-running `uv lock` anyway.
- **mypy:** not run.

## Review concerns, for the PR description

1. **Value names:** the agent used `"client"` / `"local"`; the issue says `"api-client"` / `"offline"`. This is a one-line change if maintainers prefer the issue's names.
2. **The changelog fragment is named after the issue (54).** The repo's convention is the PR number, so rename it once the PR exists.
3. **Partial coverage:** embedding, bayesian_optimization and pval_crt import `tabpfn` directly and ignore the setting, as they already ignore the env var. This is documented, not fixed.
4. **Applies from the next process,** not the current one. The README says so.

## Verdict

**Worth submitting**, after concern 2 and with concerns 1 and 3 raised in the PR. It's small, it keeps the current default, and it's tested end-to-end.

The self-report's blockers matched the reviewer's findings exactly. The one item it flagged as unchecked, ruff after its last edit, turned out to be a real lint error.
