# Intuned (YC), Claude Code

**Bug:** the browser tool builds an address for whatever you click. For icons, that address matched nothing.

**Fix:** icons, and elements whose id has quotes in it, now get an address that works.

- Harness: verified. The repo's own type check and one of its tests already fail on the original code, in the same way.
- Checked again: evaluated in headless Chromium before and after. In a list of four icon buttons, 4 of 4 are found; before it was 0.
- Not checked: the tool installed as a browser extension.
- PR opened: https://github.com/Intuned/selector-forge/pull/20
- Cost: 0.60 USD
