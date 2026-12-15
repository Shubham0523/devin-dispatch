# Mastra rag bug hunt (Claude Code), Mastra, YC W2025

**Bug:** the JSON chunker (`packages/rag/src/document/transformers/json.ts`) drops a top-level key named `root`.
`{"root":{"a":1}}` becomes `{"a":1}`, and `{"root":{}}` produces no chunks at all. `createChunk` unwraps any `root` key
because the code uses that name internally. JSON converted from XML, and config files, can have this shape.
**Fix:** stop adding the internal `root` prefix, so nothing needs unwrapping.

- **verified** and **proven**; mutation 1 of 1. Main still has the bug; no open PR or issue found.
- Regression check in review: old and new chunkers on 5,000 random documents without a `root` key gave identical output.
  With `root` keys, 430 of 5,000 differed.
- **Open an issue, not a PR:** CONTRIBUTING.md says outside pull requests are disabled, and asks for a detailed issue with
  a minimal reproduction. The two examples above are the reproduction.
- Cost $0.83. Self-report correct.
