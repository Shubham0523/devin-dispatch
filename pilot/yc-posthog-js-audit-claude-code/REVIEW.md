# PostHog JavaScript SDKs bug hunt (Claude Code), PostHog, YC W2020

**Bug:** `@posthog/ai` records the wrong model name for streamed calls made through the Vercel AI SDK. Ask for `gpt-4o` and
OpenAI may answer with `gpt-4o-2024-08-06`. `generateText` records the model that answered; `streamText` records the one you
asked for. The same model shows up under two names, and cost per model can be wrong.
**Fix:** read the model name the stream reports (`response-metadata`), as the normal path already does. A model name set by
hand still wins.

- **verified** and **proven**: two new tests (AI SDK v2 and v3 models) fail on the old code and pass with the fix. No new
  failures in the ai, node and mcp packages; 2 tests already failed before the change.
- **Works end to end** (`end-to-end.mts`): real `ai` 6.0.347 and `@ai-sdk/openai` 3.0.149 against a fake local OpenAI
  server. Streamed calls now record `gpt-4o-2024-08-06`; text, token counts and the hand-set name are unchanged.
- New: main still has the bug; no issue or PR found. PostHog/posthog-js#6163 was a similar streaming gap.
- **Strong PR candidate.** 18 of the last 20 closed outside PRs were merged. Their AI policy wants a PR rather than an
  AI-written issue, an explanation in your own words, AI use disclosed, and signed commits.
- Mutation check 1 of 2: no test for a stream that reports an empty model name. Add one before the PR.
- Cost $1.49. Self-report correct. The harness first said `verify_failed`: it could not read coloured test output, and the
  task reused a cached build that lacked a generated file. Both fixed.

**Merged, Dec 15:** PostHog/posthog-js#6214.
