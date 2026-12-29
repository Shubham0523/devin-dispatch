# Vocalinux: damaged release notes

- Verdict: verified. The fix was kept as written.
- Tried on all 35 published releases: 30 had a damaged name or bullet before, 0 after. Only 13 showed it within the 900 characters the window displays, and the pull request says so.
- 5 of 7 new tests fail on the old code. The full suite has the same 281 failures and errors with and without the change, because the Mac has no GTK.
- PR: https://github.com/VocaHQ/vocalinux/pull/1143
