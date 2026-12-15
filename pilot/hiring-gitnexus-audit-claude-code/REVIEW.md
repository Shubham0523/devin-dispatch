# GitNexus bug hunt

**Result:** real bug, fix proven. Claude Code, $2.24. PR opened: https://github.com/abhigyanpatwari/GitNexus/pull/4657

**Bug:** in `const service = { helper() {}, run() { this.helper() } }`, the index had no link from `run` to `helper`. It
could also link that call, and the same call inside a class, to unrelated functions stored under the name `helper` elsewhere.

**Check:** 3 of the 4 new tests fail on their code; all 4 pass with the fix. Scope-resolution and resolver tests: 11,025 pass
before, 11,029 after, no failures. Typecheck and their language-boundary test pass, and our lines are formatted to their style. Extra hand-written cases
showed no new wrong links.

**Still not linked (same as before):** objects written `as const`, and objects declared inside a function.
**Possible conflict:** open PR #4167 edits the same file for a different problem. No duplicate found on 15 Dec 2026.
