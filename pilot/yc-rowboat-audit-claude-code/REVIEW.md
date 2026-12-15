# Rowboat Harbor bug hunt (Claude Code), Rowboat Labs, YC S2024

**Bug:** `webCors` (`apps/harbor/packages/server/src/cors.ts`) strips a trailing slash from each `HARBOR_WEB_ORIGINS`
entry, but the session-cookie and live-socket checks use the raw list. With `https://app.example.com/` the CORS
preflight passes, then every cookie-authenticated call gets a 401.
**Fix:** one shared `webOriginSet`, used by CORS and by the cookie/socket sets in `http.ts`, `apex.ts`, `runtime.ts`.

- Harness: **verified** (no new failures) and **proven**: the REST and live-socket cases in
  `test/web-origins-slash.test.ts` fail on the base and pass with the fix. No mutation check run.
- Human review: real and new (`dupes`: no match in open PRs or issues). **Moderate**: an operator typo that fails
  confusingly, and fails closed (no access is granted). Reasonable small PR.
- Cost $1.78, the most expensive run tonight (3-minute suite, large codebase). Self-report correct.
