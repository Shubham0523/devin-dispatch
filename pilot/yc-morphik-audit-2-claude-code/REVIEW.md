# Morphik bug hunt, second pass (Claude Code), Morphik, YC X25

Same task as `yc-morphik-audit`, but this time the prompt listed Morphik's open PRs and issues (new `run` default).
The agent skipped the known NaN bug (open PR #405) and found a different one.

**Bug:** `_coerce_decimal` (`core/utils/typed_metadata.py`) calls `Decimal.normalize()`, which rounds to the default
28-digit context. A `decimal`-typed metadata value with more digits is silently changed:
`12345678901234567890123456789012345.123456789` is stored as `12345678901234567890123456790000000`. IDs,
high-precision amounts and token balances hit this.
**Fix:** format the Decimal directly and strip trailing zeros (1 line); `1234.5600` → `1234.56` still holds.

- Harness: **verified** and **proven**:
  `TestNormalizeMetadata::test_decimal_preserves_digits_beyond_default_precision` fails on the base, passes with the
  fix. Mutation check: no operator in the changed line (0 mutants).
- Human review: correct and new (`dupes`: nothing open mentions `_coerce_decimal`; main unchanged). Good PR candidate.
- Cost $0.31. Self-report correct.
