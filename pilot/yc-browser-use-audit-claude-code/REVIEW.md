# Browser Use bug hunt (Claude Code), Browser Use, YC W25

**Bug:** `model_ref()` (`browser_use/llm/__init__.py`) turns bu-pi style `provider/model` strings into Pydantic AI
`provider:model` strings, but skips any string containing a `:` anywhere. Model names often contain one
(`ollama/llama3:8b`, `openrouter/meta-llama/llama-3.3-70b:free`), so those pass through unconverted and the model is
rejected.
**Fix:** treat a string as already-Pydantic-AI only when the `:` comes before the first `/` (1 line).

- Harness: **verified** (no new failures; the red tests are sandbox `PermissionError`s that fail on the base too) and
  **proven**: `tests/ci/test_llm.py::test_model_ref_slash_string_with_colon_in_model_name` fails on the base and
  passes with the fix. Mutation check: 1 of 1 deliberate break caught.
- Human review: correct (`openrouter:meta-llama/...` still passes through; `ollama/llama3:8b` → `ollama:llama3:8b`).
  New: `dupes` matched only #6393 (OpenRouter costs, different change); main unchanged. Good PR candidate.
- Cost $0.53. Self-report said tests failed (underclaim): it saw the sandbox failures and did not compare to the base.
