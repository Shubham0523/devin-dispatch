# Reticle: short numbers

- Verdict: verified, and right.
- Before: about 3,300 of 5,000 amounts in short form ("1.2K", "$1.2M") were read without their scale. After: none, they are refused with a reason. 5,000 plain and 5,000 dollar amounts read right both times.
- Checked again by hand: old code fails 25 of the new tests. `pnpm verify` and the conformance gate pass.
- Not run: the browser end-to-end tests.
- Note: a bare "5M" that means a size is now refused too. Said so in the PR.
- PR: https://github.com/reticlehq/reticle/pull/2826
