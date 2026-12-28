# Review

Fix used as written. Both new tests fail on the old code, also in UTC. The node test project passes in UTC and Asia/Kolkata (210 passed, 1 skipped); type checks and Prettier are clean. The claim about null dates was checked against the server's SQL. The e2e tests need a browser and a server and were not run.
