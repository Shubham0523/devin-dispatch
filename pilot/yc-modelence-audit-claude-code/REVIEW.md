# Modelence bug hunt (Claude Code), Modelence, YC S2025

**Bug:** `resolveUrl` (`packages/modelence/src/auth/utils.ts`) joins a relative redirect onto the site URL without
dropping a trailing slash: `MODELENCE_SITE_URL=https://app.example.com/` + `/reset` gives
`https://app.example.com//reset`. Magic-link and password-reset emails both use it; `//reset` can miss the app's
route.
**Fix:** strip trailing slashes from the base before joining (1 line).

- Harness: **verified** (3 `src/bin` tests fail on the base too, sandbox-related) and **proven**: the new
  `resolveUrl` test fails on the base and passes with the fix.
- Human review: real and new (`dupes`: nothing open), but **low impact**. The agent read the auth, session,
  rate-limit, config, cron and method code and reported nothing more serious. Optional small PR; fine to skip.
- Cost $0.91 (it read a lot before settling on this).
