# Terse (YC), Claude Code

**Bug:** one `Decimal` field in an actor made the whole generated Python client fail to import.
**Fix:** the text pattern for decimals uses a feature that Pydantic's default matcher refuses. Such patterns are now compiled with Python's own.

- Harness: **verified**.
- PR opened: [TerseAI/durable-actors#770](https://github.com/TerseAI/durable-actors/pull/770).
- Cost $1.25.
