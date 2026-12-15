# cog Python SDK bug hunt (Claude Code), Replicate, YC W20

**Bug:** `FieldType.normalize` (`python/cog/_adt.py`) iterates whatever a `List[...]` / `Optional[List[...]]` field
gets. A string is split into characters (`"abc"` → `["a", "b", "c"]`); `None`/an int raise a bare `TypeError`.
The inspector uses it for input defaults, so `tags: list[str] = Input(default="abc")` silently publishes the
default `["a", "b", "c"]` in the model's schema.
**Fix:** a `_normalize_list` helper that accepts only `list`/`tuple` and raises `ValueError` otherwise.

- Harness: **verified** (no new failures; 9 `test_trace.py` failures are on the base too: opentelemetry not
  installed) and **proven**: 5 cases in `TestRepeatedInputNormalization` fail on the base and pass with the fix.
  Mutation check: the tests caught 4 of 4 deliberate breaks of the fix.
- Human review: real, and new (`dupes`: no open PR or issue mentions `FieldType`). **Open question for maintainers:**
  raise, or wrap a scalar default into `[value]`? The fix raises. Ask on an issue before a PR. Only the Python SDK was
  checked (no Go/Rust toolchain here).
- Cost $0.75. Self-report correct.
