# hotglue (YC), Claude Code

**Bug:** looking up a contact, campaign or topic built an invalid Salesforce query when the email or name had an apostrophe.

**Fix:** those values are escaped, and so is a backslash.

- Harness: verify failed. The one failing test fails in the same way on the original code, so the fix did not cause it.
- Checked again: 8 of the 9 new tests fail on the old code, and all 9 pass on the new one.
- Not checked: a real Salesforce account, and the repo's test_core.py.
- PR opened: https://github.com/hotgluexyz/target-salesforce-v3/pull/92
- Cost: 0.78 USD
