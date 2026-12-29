# CodeBoarding: dead Expand links

- Verdict: verified. The fix is right, but it broke one test the task had not listed: the repo asks for a version bump when its writers change. Found by running the full suite, and added before the PR.
- Real Sphinx build of 32 pages: 0 working links before, 31 after.
- 3,072 tests pass; 3 fail with and without the change on macOS.
- PR: https://github.com/CodeBoarding/CodeBoarding/pull/748
