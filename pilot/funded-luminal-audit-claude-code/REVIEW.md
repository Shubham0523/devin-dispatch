# Luminal bug hunt (Claude Code)

**Bug:** `GraphTensor::min`/`argmin` negate and then take max. For unsigned integers that is wrong: `x.min(..)` on
U64 `[0,5,7]` silently returned 5, and on `Int` without declared value ranges `min` failed to compile.
**Fix:** integer dtypes use bitwise NOT instead of negation (`src/frontend/reduction.rs`, `unary.rs`, `shifts.rs`).

- Harness: **verified** (core suite 1012 passed, 0 failed). Automatic proof not possible: the test is an inline Rust
  `#[cfg(test)]` module in the same file as the fix. **Checked by hand:** removing only the 3-line fix makes
  `min_over_integers_handles_values_without_a_negation` fail; restoring it makes it pass.
- Agent-flagged: not tested on CUDA/Metal; the bit-expansion may cost speed. A maintainer may prefer a native min.
