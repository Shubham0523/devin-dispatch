# Greenfield FDE demo: bilingual clinic appointment agent on LiveKit Agents

**Agent:** Claude Code (headless, Sonnet), run with `patch-and-prove run --agent claude-code`. This is not a Devin run.
**Date:** 2026-12-08. **Cost:** $1.01 API-equivalent, 6 minutes. **Size:** 11 files, +730 lines.
**Where it is:** a local repo only (`pilot-work-yc/Shubham0523__livekit-clinic-agent`), not published.

**Why:** LiveKit is hiring Forward Deployed Engineers (UK and Ireland, remote). Its open issues had nothing free to fix, so this tests the other half of the FDE job: getting a customer's use case running on the product. It also shows the harness can run a greenfield build from a local repo, not only fix issues.

## What it built

- `agent.py`: a LiveKit Agents 1.9.1 voice agent for a Dubai outpatient clinic.
  - Replies in English or Arabic, following the caller.
  - Tools: list slots, book, cancel, and transfer to a human over SIP.
- `clinic.py`: an in-memory schedule, written so it can be swapped for a real booking API.
- **Guardrails enforced in code,** not only in the prompt:
  - A booking needs a new caller turn after the details are read back.
  - Interruptions are blocked mid-booking.
  - Phone numbers are masked in logs, and LiveKit's `lk.pii.*` log fields are redacted.
  - A tool result never says something was booked or transferred unless it happened.
- **19 offline tests:** schedule logic, the tools, and behaviour tests driven by a scripted LLM.
- README with a "what I'd ask the customer before production" list.

## Reviewer checks

- 19/19 tests pass, re-run independently with no API keys.
- I read `agent.py`. It uses the installed version's real API (`AgentServer`, `function_tool`, `ToolError`, `RunContext.disallow_interruptions`, `transfer_sip_participant`).

## Not verified (the agent listed all of these itself)

- No real call was made: there were no keys.
  - Arabic quality, refusing medical advice and the 998 redirect all rely on the prompt.
- Bookings are in memory, per call.
- The confirmation gate checks that the caller took a turn, not that they said "yes".

## Harness finding

The agent ran a `console --text` smoke test with dummy keys, and it reached ElevenLabs. The harness denies the agent's web tools, but code the agent runs could still use the network. **Fixed:** `patch-and-prove run --sandbox` now runs the agent's shell in Claude Code's OS sandbox with no network; a live probe was blocked.

That's a real gap for an enterprise rollout. Agents need a network sandbox (an egress allowlist), not only tool permissions.

## Verdict

A credible starting point to show a LiveKit founder or FDE lead. Before sending it, run one real call with your own keys and record a 30-second clip.
