# LanceDB Python bug hunt

**Result:** real bug, fix proven. Claude Code, $2.03. Merged 16 Dec 2026: https://github.com/lancedb/lancedb/pull/5860

**Bug:** `where(..., prefilter=False)` asks LanceDB to filter after the search. On full-text and hybrid search, adding a
second `where()` without `prefilter` silently switched it back to filtering before. Vector search already kept the setting.
In a 20-row example, the same full-text search returned 5 rows instead of 2.

**Check:** 3 new tests fail on their code and pass with the fix. Full Python suite (slow and S3 tests left out): 6,963
passed, 25 failed; the same 25 fail without the fix. Comparing 24 chained searches before and after: only the buggy one
changed.

**Related:** closed PR #4153 tried another rule (the first call always wins) and did not cover vector search. No duplicate
found on 16 Dec 2026. LanceDB calls the `prefilter` option experimental.
