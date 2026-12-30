# Encord (YC W21), Claude Code

**Bug:** when two checklist options differed only by a symbol, like A+ and A-, an AI answer could be saved as the wrong label with no error. Single choice questions also failed on current versions of pydantic.

**Fix:** every option gets its own field name and answers are matched by name, not position. Names that already worked are unchanged.

- Harness: verified on pydantic 2.9.2 and on the current version. A first attempt stopped at setup because the test setup file needs a private key; it was started again without that file.
- Checked again: 2,732 answers with random option names, 0 wrong. The old code got 247 wrong and could not build 262 of 800 models.
- Not checked: tests that need Encord credentials.
- PR opened: https://github.com/encord-team/encord-agents/pull/222
- Cost: 1.47 USD
