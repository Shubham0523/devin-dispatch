# Kapso: list columns

- Verdict: verified. The code was kept as written; one long line in the skill page was wrapped by hand.
- Tried on a real dbt and DuckDB project: the table with an embedding is measured and compared, which stopped before.
- 3 new tests fail on the old code. 7 other tests fail with and without the change.
- PR: https://github.com/Leeroo-AI/kapso/pull/266
