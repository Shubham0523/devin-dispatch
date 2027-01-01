# Outlit (YC), Claude Code

**Bug:** when the tracking service was down for a moment, one failed send could crash the customer's whole Node server. A backlog of over 100 events also went out as one request that is over the API limit, after which tracking stopped.

**Fix:** failed sends are logged and retried, and large backlogs are split into requests of at most 100 events.

- Harness: verified for the batch limit. The crash was found while checking the run by hand, and fixed in a second commit afterwards.
- Checked again: 251 events sent through an outage on a local server all arrive once and in order. The old version crashes.
- Not checked: Outlit's hosted service.
- PR opened: https://github.com/OutlitAI/outlit-sdk/pull/340
- Cost: 0.48 USD
