# OpenLLMetry bug hunt 2 (Claude Code), Traceloop, YC W2023

**Bug:** OpenLLMetry reports the size of each OpenAI embedding. When an app asks for embeddings in `base64` format, it
counts the characters of the encoded text instead: 8,192 for a 1,536-number embedding.
**Fix:** decode the text first, then count the numbers. One small helper in `embeddings_wrappers.py`.

- **verified** and **proven**: the new test fails on the old code and passes with the fix. Mutation check 1 of 1.
- Regression check in review: seven inputs on old and new code. Normal lists, empty lists and missing values are
  unchanged; base64 sizes are now right; invalid text gives 0 instead of its length.
- New: no issue or PR found. traceloop/openllmetry#4572 edits the same file but not this code.
- Impact: small. One wrong number on a dashboard, only for apps that ask for base64. Nothing breaks.
- The Dec 10 find (`yc-openllmetry-audit`) is the better PR. Open that one first.
- Cost $0.55. Self-report correct.
