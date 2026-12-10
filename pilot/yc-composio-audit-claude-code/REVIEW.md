# Composio Python SDK bug hunt (Claude Code)

**Bug:** `auth_configs.update()` (sync and async) accepted `name`, `proxy_config`, `restrict_to_following_tools`,
`scopes`, `shared_credentials` and `user_scopes`, silently dropped them, and still returned success. A user rotating
shared credentials or changing scopes believes it applied. **Fix:** both resources forward the fields (+ changeset).

- Harness: **verified, proven automatically**: 6 cases of `test_update_sends_every_option` fail on the original code and pass with the fix. $0.86.
- The flaky-test filter fired: `test_drop_empty_file_uploads_skips_dereference_for_non_file_schema` failed once and passed on re-run; it was not counted against the change.
- Composio's policy: "AI assistance is welcome. Unreviewed AI output is not." Review the diff yourself before submitting.
