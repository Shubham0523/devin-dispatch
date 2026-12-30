# Mezmo (YC W15), Claude Code

**Bug:** in the AURA command line app, opening an event in the live stream panel crashed the app when an accent, emoji or curly quote sat at the edge of the screen.

**Fix:** text is now cut by screen columns, between whole characters.

- Harness: verified. It could not name the failing test on the old code, because the new tests call a new function there, so that was checked by hand.
- Checked again: 676 tests pass. With the old cutting logic put back, 6 of the 8 new tests fail, four with the crash itself.
- Not checked: the whole workspace (no cmake here), or the panel in a live terminal.
- PR opened: https://github.com/mezmo/aura/pull/1094
- Cost: 1.77 USD
