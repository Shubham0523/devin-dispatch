# greplica bug hunt (Claude Code), Autoloops, YC W27

**Bug:** the BM25 tokenizer keeps a file path like `libs/auth/handler.ts` as one token, so the query "auth handler"
never matches memory that cites that file. `expandIdentifierTokens` splits on `_`/`-` but not `/` or `.`.
**Fix:** split on `[_\-/.]` too; the full path token is kept (`libs/knowledge-graph/graph-context/bm25.ts`, 1 line).

- Harness: **verify_failed**, not caused by the change. First run: my setup used `npm ci --ignore-scripts`, so
  better-sqlite3 had no native build (task fixed). Re-verify: every check passes except `check-opencode-sqlite-transcript`,
  whose fixture `git init` dies (status null) on this Mac; it never touches BM25.
- **Proven by hand:** with `bm25.ts` at base, `tests/bm25-path-tokens.test.mjs` fails 2/2; with the fix, 2/2 pass.
- Human review: correct, low-risk. Honest caveat: a maintainer may call it a recall improvement, not a bug.
- Dupe check (2026-12-13): main unchanged; no matching issue/PR (#143 is a different BM25 change).
- Cost $0.47. PR opened 2026-12-13: https://github.com/Autoloops/greplica/pull/186 (test moved into scripts/check-bm25-tokenizer.js).
