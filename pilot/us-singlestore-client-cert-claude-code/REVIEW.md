# Review

Fix used as written. The first check failed because of the task file, not the fix: the repo's tests start a Docker container unless a database address is set. With that set, the same code passed. It was also run against a local HTTPS server that demands a client certificate: the old code is refused, the new code connects. Not tested against a real SingleStore database.
