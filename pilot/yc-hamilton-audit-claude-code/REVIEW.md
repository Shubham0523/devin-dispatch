# Hamilton bug hunt (Claude Code)

**Result:** real bug, fix proven. PR opened: https://github.com/apache/hamilton/pull/1860 First run stopped at setup ($0.31, a Mac library was missing); this one
cost $1.53.

**Bug:** `NumpyMatrixResult` only knew plain Python numbers. A numpy number next to an array (such as `arr.sum()`) crashed
with a TypeError, and a result made only of single numbers came back as an empty matrix.

**Check:** both new tests fail on their code and pass with the fix. Full run: 1,736 passed, 6 failed. The same 6 fail without
the fix, because Graphviz is not installed here. The xgboost, lightgbm and integration tests were left out.
Comparing 13 input shapes before and after: everything that worked still gives the same answer.

No duplicate found on 15 Dec 2026. `open-to-prs`: 33 of the last 37 closed outside PRs merged.
