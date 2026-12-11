# LiteLLM bug hunt (Claude Code)

**Bug:** Together AI size-based pricing used the regex `(\d+b)`, so `Qwen1.5-0.5B` matched `5b` and `1.8B` matched
`8b`. Models without their own cost-map row were billed in the 4.1B–8B band instead of up-to-4B, and an `8.5B` name
was billed too low. **Fix:** one regex, `(\d+(?:\.\d+)?b)`, in `litellm/cost/chat/providers/together_ai.py`.

- Harness: **verified (no new failures)** against a suite with ~1700 pre-existing failures here (network/env).
- Proof: the 3 cases of `test_together_ai_decimal_model_size_is_billed_in_its_own_band` fail on the original code
  and pass with the fix. The raw proof also listed 4 router tests that flipped by chance; this led to the harness
  change that counts only tests in files the agent touched.
- Duplicates: none found on GitHub (searched issues and PRs, 2026-12-11).
- Before submitting: the 8.5B test case uses a made-up model name; check which affected models Together serves today.
- Took 151 minutes, mostly LiteLLM's 86k-test suite. $0.95.
