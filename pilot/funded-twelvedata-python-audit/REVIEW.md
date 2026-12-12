# Bug hunt: twelvedata/twelvedata-python (Claude Code, sandboxed)

**Agent:** Claude Code (headless), `--sandbox --allow-local`. Not a Devin run.
**Date:** 2026-12-11. **Cost:** $0.51. **Time:** 109 s. **Diff:** 2 files, +16. Not pushed.

## Bug
`td.price(symbol="AAPL", mic_code="XNGS")` accepts `mic_code`, but `PriceEndpoint.execute()` never puts it in the request. The user silently gets the price for the default listing, not the exchange they asked for. The agent found it by comparing every endpoint's arguments with the params it sends; `price` was the only mismatch.

The README says `mic_code` is supported. PR 52 ("Added mic_code to list of supported parameters", merged 2022) only changed README.md.

## Fix
Two lines in `src/twelvedata/endpoints.py`: send `mic_code` when it's set.

## Checks (done by hand: the harness run couldn't collect the suite)
- In the harness run the suite failed at collection: matplotlib wasn't installed. So the run's "verified" meant only "no new failures against a suite that never ran", and the proof could not run. I installed matplotlib, plotly and mplfinance and re-ran it by hand.
- **Full suite:** 18 failed on base and 18 failed with the fix. All are live-API tests (mutual funds, sanctions, ...) that need network and a real key. 202 pass with the fix. **No new failures.**
- **Fail-then-pass proof:** `tests/test_price_params.py::test_price_forwards_mic_code` fails on base 3d53d27 with KeyError 'mic_code' and passes with the fix. It mocks HTTP, so no network is needed.
- No open issue or PR covers it (searched "mic_code", 2026-12-11).

## For the PR
- Put the test in `tests/test_client.py` style if the maintainers prefer; their suite mostly calls the live API.
- The PR queue is mostly dependabot, so reviews may be slow. Mention the PR in the Twelve Data application email.

## Harness lesson
A suite that fails at collection counts as "1 baseline failure", so the change passes. The task's setup should install every import the tests use. The harness should also flag runs where no test was ever collected.

## Verdict
Real, small, and easy to review. Worth submitting, and the best proof-of-work for the Twelve Data application.
