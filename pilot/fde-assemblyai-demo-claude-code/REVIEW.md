# Greenfield FDE demo: call QA for a Dubai contact centre on AssemblyAI

**Agent:** Claude Code (headless, Sonnet). This is not a Devin run.
**Date:** 2026-12-08. **Cost:** $0.94 API-equivalent, 4 minutes. **Size:** 14 files, +1,668 lines, of which 946 are a synthetic transcript fixture.
**Sandbox:** this was the first run with `--sandbox`: no network for anything the agent ran.
**Where it is:** a local repo only, not published.

**Why:** AssemblyAI is hiring Forward Deployed Engineers in London. This shows a customer use case end to end.

## What it built

`callqa/` is a CLI and library. It does four things:
1. Transcribes a call (English, Arabic or mixed) with speaker labels and PII redaction.
2. Runs QA checks:
   - Did the agent greet the caller and name the bank?
   - Was any card or IBAN number read back in full?
   - Was the required disclosure said (in English or Arabic)?
   - How much did each side talk, and where were the long silences?
3. Writes a JSON report and a markdown summary for a supervisor.
4. When a number was redacted, it marks the call "review", so a person listens instead of the tool guessing.

There are 25 offline tests and a README with a "what I'd ask the customer" section covering UAE data residency, PDPL/CBUAE, consent and retention.

## Reviewer checks

- 25/25 tests pass when I re-run them.
- `python -m callqa --transcript-json fixtures/...` runs with no key and writes both reports. Result: REVIEW.

## Not verified (the agent listed all of these)

- **Never run against the live API.**
  - It's unconfirmed that the API accepts this combination of model and options.
  - The card and account redaction tags were inferred, not confirmed. If they're wrong, the read-back check never fires. Test that first.
- Gulf Arabic accuracy and Arabic PII redaction are unevaluated.
- UAE data residency is unresolved.

## Verdict

A good starting point. Before showing it to anyone, run one real call with a key, and check the redaction tags with a test card number.
