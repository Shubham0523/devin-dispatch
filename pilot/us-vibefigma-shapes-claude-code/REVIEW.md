# VibeFlow (YC), Claude Code

**Bug:** combined shapes and polygons from Figma came out as solid coloured boxes.

**Fix:** both are drawn from their own outline.

- Harness: verified.
- Checked again: 8 of the 10 new tests fail on the old code, all pass on the new one. The built command was run before and after with a stub in place of the Figma API.
- Not checked: a live Figma file.
- PR opened: https://github.com/vibeflowing-inc/vibe_figma/pull/15
- Cost: 1.27 USD
