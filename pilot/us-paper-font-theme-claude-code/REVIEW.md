# Paper Instruments (YC), Claude Code

**Bug:** setting a font on a heading had no visible effect, because the theme font still won (their issue 57).

**Fix:** the theme reference is removed when a font is set.

- Harness: verified.
- Checked again: 6 new tests fail on the old code. Full suite: 3010 passed.
- Not checked: the result in Word or LibreOffice.
- PR opened: https://github.com/paper-instruments/paper-docx/pull/66
- Cost: 1.19 USD
