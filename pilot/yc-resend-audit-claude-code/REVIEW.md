# Resend resend-python bug hunt (Claude Code)

**Bug:** `Webhooks.verify` accepted forged webhooks when the signing secret decoded to an empty key (`whsec_`,
masked `whsec_********`), because `b64decode` silently drops non-base64 characters: anyone can sign with an empty
HMAC key. **Fix:** raise `ValueError` when the decoded key is empty.

- Harness: first verify failed because the venv lacked pytest (task setup bug, fixed). Re-verify: **verified**, and
  **proven**: `test_verify_rejects_secret_that_decodes_to_empty_key` fails on the original code, passes with the fix.
- Security-flavoured: report privately to Resend first (check their security policy) rather than a public PR.
- Lint/mypy not run by the agent: run `tox -e lint` and `tox -e mypy` before submitting.
