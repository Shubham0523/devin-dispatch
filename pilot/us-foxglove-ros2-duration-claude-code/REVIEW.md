# Review

Fix used as written. The main new test fails on the old code.

The first attempt never started: this repo uses Git LFS, which was not installed, and the clone failed. patch-and-prove now leaves those files as pointers and clones anyway. The second attempt stopped because the task asked for the wrong Python version.

23 tests in a package the fix does not touch need the LFS files, so they were not run. The pull request says so.
