# Unlayer (YC), Claude Code

**Bug:** the image editor stayed on the wrong image when the image changed and changed back while the first change was loading.

**Fix:** the check that runs after the earlier change has finished now decides, not one made too early.

- Harness: verified.
- Checked again: the bug was shown with a separate test before the run. 76 of 76 tests pass with the fix.
- Not checked: the real editor from the CDN.
- PR opened: https://github.com/unlayer/react-image-editor/pull/112
- Cost: 0.58 USD
