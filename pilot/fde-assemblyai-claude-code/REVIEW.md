# Live pilot: Claude Code on AssemblyAI/assemblyai-python-sdk #331

**Agent:** Claude Code (headless, Sonnet), run with `devin-dispatch run --agent claude-code`. This is not a Devin run.
**Date:** 2026-12-08. **Cost:** $0.47 API-equivalent. **Diff:** 4 files, +5 / -4. Nothing was pushed or posted.

**Why this issue:** AssemblyAI is hiring Forward Deployed Engineers in London, and its Python SDK merges outside PRs (26 of its last 29 closed PRs came from contributors). #331 reports that `setup.py` still declares Python >=3.8, but every release since 0.38.0 fails on import on 3.8.

## What the agent changed

- `python_requires=">=3.9"`, and the 3.8 classifier is removed.
- README and CLAUDE.md now state the 3.9 minimum. The README adds a note: on Python 3.8, pin `assemblyai==0.37.0`.
- The version is bumped to 1.10.16, because the repo's version-bump check requires it.

## Reviewer checks

- On Python 3.9, the patched package installs and imports.
- On Python 3.8, pip now refuses to install it, which is the intended fix.
- The agent reported 1039 of 1040 tests passing. The one failure is a fork test, which it showed is flaky before the change too.

## Harness bug found

The harness's final auto-commit swept up `assemblyai.egg-info/` (2,523 lines), which `pip install -e .` had created during setup.

**Fixed in devin-dispatch:** files that setup creates are now excluded, tracked files that setup rewrites are marked skip-worktree, and the result lists them under `setup_modified`. A regression test covers both commit paths.

## Verdict

**Worth submitting, as a small PR.** The agent was right about the limit: this stops future releases from reaching 3.8 users, but releases 0.38.0 to 1.10.15 still claim 3.8 support on PyPI. Fixing those needs a maintainer to yank them, and the PR text should say so.
