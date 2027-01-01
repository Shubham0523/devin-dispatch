# Asteroid (YC), Claude Code

**Bug:** when an agent run failed, the Slack thread got raw JSON and the conversation was lost.

**Fix:** the thread shows the real reason, and a reply carries on the same conversation.

- Harness: verified, but the first version would have stopped the program from starting: it used TypeScript syntax that Node cannot run directly, and the tests did not show it. It was caught by running it with the real `claude` command, and corrected by hand.
- Checked again: 66 tests pass, 2 of the 8 new ones fail on the old code, and a real failed run now shows its reason.
- Not checked: a real Slack workspace.
- PR opened: https://github.com/asteroidai/headless-ops/pull/14
- Cost: 0.46 USD
