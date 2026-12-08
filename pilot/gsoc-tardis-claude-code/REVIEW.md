# Live pilot: Claude Code on tardis-sn/tardis #3747 (GSoC organisation)

**Agent:** Claude Code (headless, Sonnet). This is not a Devin run.
**Date:** 2026-12-08. **Cost:** $0.40 API-equivalent. **Diff:** docs only, 2 files, +37 / -1. Nothing was pushed or posted.

**Why this issue:** TARDIS founder Wolfgang Kerzendorf filed it. It had no comments and no PR. The issue asks to document how bound-free absorption splits a packet's energy between ionization and heat, and to note a typo in Vogl et al. (2019) that states this split the wrong way round.

## What the agent changed

- Replaced the outdated line "We ignore the probability to emit a k-packet" with a pointer to a new "Bound-Free Absorption" section.
- That section gives the two probabilities: ionization (i-packet) ν_th/ν, heat (k-packet) 1 − ν_th/ν. It cites Lucy 2003, and a note explains the Vogl 2019 typo.
- Added a `Vogl2019` entry to `docs/tardis.bib`.

## Reviewer checks

- The split matches the code. `determine_bf_macro_activation_idx` in `transport/montecarlo/interaction_events.py` takes `fraction_ionization = nu_threshold / nu` and sends the rest to the k-packet.
- Not checked: the docs build (it needs the conda env), and the paper's wording, since the PDF wasn't fetched. The citation details should be checked against ADS.

## Important

TARDIS's AGENTS.md says: "Ask the user to write new documentation for any changes."

This draft is therefore a reference, not something to submit as is. Whoever opens the PR should rewrite the section in their own words and disclose that AI was used to check the code.

## Verdict

**Correct, but the human should rewrite it before submitting.**
