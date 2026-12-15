# Lucebox bug hunt (Claude Code), YC W27

**Bug:** `.github/ci/check_env_flags.py` strips block comments before line comments, so a `/*` inside a string
(`"models/*.gguf"`) or a `//` comment opens a phantom block comment that swallows every `getenv` up to the next `*/`.
New undocumented `LUCE_*`/`GGML_*` flags in that span pass the env-flag policy check.
**Fix:** strip strings, char literals and comments in one regex pass (strings kept).

- Harness: **verified** (181 pass; the 7 failures in `test_box_step.py`/`test_serve_smoke.py` also fail on base).
  **Proven**: `test_extract_ignores_comment_openers_inside_strings_and_comments` fails on base, passes with fix.
- Human review: correct. Raw strings `R"(...)"` are still not handled (no regression). Impact: CI policy false negative.
- Setup notes: clone needs git-lfs (ran with LFS filter off); verify needs `pyyaml` (task fixed, then re-verified).
- Dupe check (2026-12-13): main unchanged; no matching issue/PR.
- Cost $0.74. PR opened 2026-12-13: https://github.com/Luce-Org/lucebox/pull/1178.

**Merged, Dec 15:** Luce-Org/lucebox#1178.
