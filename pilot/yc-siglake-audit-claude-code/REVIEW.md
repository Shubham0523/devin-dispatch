# Siglake bug hunt (Claude Code), Limnion, YC F2026

**Bug:** WAL segments are named `<ingester_id>-<uuid7>.arrow`, but `SegmentConsumer` (`poll`/`commit`) and the retention
sweep in `crates/siglake-wal` compare whole names. With several ingesters on one WAL directory, order follows the
ingester id, not time. After a consumer commits a segment from `ing-b`, newer segments from `ing-a` are never delivered,
and the sweep can delete them as already consumed. `docs/CONSUMING_SEGMENTS.md` states the wrong assumption.
**Fix:** compare by the trailing UUIDv7, whole name as tie-break.

- Harness: **verified** (no new failures). Automatic proof is not possible (Rust inline tests), so it is **proven by
  hand**: with the old comparison restored, `poll_follows_time_across_ingesters_sharing_a_directory` and
  `sweep_orders_segments_by_time_not_by_ingester_id` both fail; with the fix both pass. No mutation check run.
- Human review: real, new (`dupes`: nothing open; main unchanged), potentially silent data loss. Tests use file names,
  not a live two-ingester deployment.
- **Incomplete: open an issue before a PR.** The UUIDv7 is set when a segment *starts*, not when it is sealed. If ingester
  A starts first but seals after B's later segment was committed, A's segment is still skipped. A single cursor can't
  cover that; a cursor per ingester would. That design choice is the maintainers'. Existing saved cursors are also
  reinterpreted under the new order.
- Setup: the checkout path must have no spaces (jemalloc's configure refuses them). Cost $1.18. Self-report correct.
