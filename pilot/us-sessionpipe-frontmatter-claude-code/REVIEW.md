# Sessionpipe (Spacesheep, YC), Claude Code

**Bug:** a skill description that runs over several lines was cut off after its first line, and an `allowed-tools` list written as a block was lost.
**Fix:** read continued lines and block lists as YAML does.

- Harness: **verified**.
- Checked again before sending: compared with a full YAML parser over 1,200 real SKILL.md files: wrong descriptions fell from 12 to 1, wrong tool lists from 25 to 12, false problems from 39 files to 1. Full suite: the same 19 tests fail with and without the change.
- PR opened: [spacesheep-dev/sessionpipe#420](https://github.com/spacesheep-dev/sessionpipe/pull/420).
- Cost $1.43.
