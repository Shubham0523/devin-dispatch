# oh-my-openagent bug hunt #2 (Claude Code), Sisyphus Labs, YC W27

**Bug:** `containsPath` (`packages/utils/src/contains-path.ts`) treats any relative path starting with `..` as outside
the root, so `root/..cache/x` or `root/..foo` is wrongly rejected as an escape.
**Fix:** only `..` or `..<sep>` counts as escaping (real escapes still rejected).

- Harness: **verified** (1076 pass; 2 failures in `path-containment.test.ts` also fail on base). **Proven**: new test
  fails on base, passes with fix.
- Human review: correct; `relative()` output is normalized, so `..<sep>` covers every real escape. Same pattern remains
  in `boulder-state/src/storage/path.ts`, `skill-path-resolver.ts`, `sg-provisioner.ts` (left out).
- Dupe check (2026-12-13): `dev` unchanged; no matching issue/PR. Diff keeps `packages/utils` only: the agent's commit also swept in ~46 bundles the setup hook regenerated; drop them before any PR.
- Cost $0.46. PR opened 2026-12-13: https://github.com/code-yeongyu/oh-my-openagent/pull/16699 (CLA pending).
