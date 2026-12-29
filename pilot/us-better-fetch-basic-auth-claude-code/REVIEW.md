# better-fetch: Basic auth

- Verdict: verified.
- Tried against a local server: an empty password now sends a login header, and `pa€s` no longer crashes.
- 7 new tests, 4 fail on the old code. The full suite, type check and Biome pass.
- PR: https://github.com/better-auth/better-fetch/pull/158
