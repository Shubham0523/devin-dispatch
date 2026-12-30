# Paradev (YC), Claude Code

**Bug:** a repeating task set for an hour that the clocks skip in spring got stuck on that day and never ran again.
**Fix:** the skipped time moves past the gap, so 02:30 runs at 03:30 that day.

- Harness: **verified**.
- Checked again before sending: five of the new tests fail on the old code, and in every time zone Node knows, times that exist come out as before. One slow test was cut down.
- Not checked: the database tests, which need Postgres.
- PR opened: [ParadevAI/roster#78](https://github.com/ParadevAI/roster/pull/78).
- Cost $0.94.
