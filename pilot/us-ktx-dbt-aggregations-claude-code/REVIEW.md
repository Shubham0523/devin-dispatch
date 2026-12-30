# ktx (Kaelio, YC), Claude Code

**Bug:** dbt measures with `agg: percentile` were imported as `none(column)` and `sum_boolean` as `sum(column)`. Postgres rejects both, so every metric that used them failed.
**Fix:** import them as `percentile(column, p)`, `percentile_disc(p) within group (order by column)` and `sum(case when column then 1 else 0 end)`.

- Harness: **verified**.
- Checked again before sending: the same YAML imported with the old and new code and queried on a Postgres engine: 6 measures and metrics that failed now return the right number. Full CLI suite: the same 27 tests fail with and without the change.
- PR opened: [Kaelio/ktx#524](https://github.com/Kaelio/ktx/pull/524).
- Cost $1.74.
