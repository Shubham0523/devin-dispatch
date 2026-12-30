# Skyhook Radar (YC), Claude Code

**Bug:** a colour in a pod's log ran on to the end of the line when the logger closed it the way most Node loggers do, and colours containing a zero were lost.
**Fix:** each colour code is applied in order, and each closing code ends only its own style.

- Harness: **verified**.
- Changed before sending: the agent's rewrite was replaced by a smaller one. Both gave the same result on 20,000 random lines.
- Checked again: all 17,622 frontend tests and both type checks pass, and three of the new tests fail on the old code.
- Not checked: how it looks in a running Radar.
- PR opened: [skyhook-io/radar#3648](https://github.com/skyhook-io/radar/pull/3648).
- Cost $1.61.
