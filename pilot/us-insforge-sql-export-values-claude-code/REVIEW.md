# Review: InsForge, SQL export

Correct. The tool said verified, and a separate check agreed.

- One row in each of 28 column cases was exported and imported again on PGlite. Before, 13 failed or changed when loaded into the emptied table, and 16 when loaded into a new one. Now none do.
- All 2,766 backend unit tests pass. The import endpoint and integration tests were not run.
- One doubled comment was tidied by hand before sending.
- Issue 2252, pull request InsForge/InsForge 2253.
