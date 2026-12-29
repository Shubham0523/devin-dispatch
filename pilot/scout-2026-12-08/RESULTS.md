# Scout: how many open-source issues are actually free to work on?

**Date:** 2026-12-08. **Command:** `patch-and-prove scout <56 repos> --since 2026-09-01`. Raw output: [`scout-output.tsv`](scout-output.tsv).

**Repos:**
- 27 YC-backed or FDE-hiring companies: LiteLLM, Reflex, Browser Use, Skyvern, mem0, OpenHands, LiveKit, Prior Labs, AssemblyAI and others.
- 29 Google Summer of Code organisations: SymPy, astropy, SunPy, napari, Zulip, Kolibri, TARDIS, kornia and others.

## Results

Of 2,753 open issues filed since 1 September, 66 passed the filter: filed by the project's team, no PR, no assignee, no claim, and open to outside contributors. That's 2.4%. (The scout reads each repo's 100 newest open issues; 1,982 of those were older and skipped.)

| Skipped because | Issues |
|---|---|
| Not filed by the project's team (or the team's membership is private) | 2,249 |
| Already has a linked PR | 258 |
| Assigned to someone | 97 |
| Marked "not open for contribution" / reserved for maintainers | 43 |
| Someone claimed it in a comment or the issue itself | 21 |
| Busy thread (more than 3 comments) | 19 |
| **Candidates** | **66** |

Of the 504 recent team-filed issues, 438 (87%) were already taken or closed to outsiders.

The 66 candidates were then read by hand:
- Most were design discussions, roadmaps, GPU work, or needed network access or another repo.
- **3 were dispatched:** AssemblyAI SDK #331, TARDIS #3747, and Prior Labs tabpfn-extensions #54 (earlier).

## What maintainers are saying (Nov–Dec 2026)

- DeepChem #5286: limiting contributions from new developers and closing AI-driven PRs and issues.
- Wagtail #14705: not taking part in GSoC 2027 with Wagtail core.
- Kornia and TARDIS publish agent rules. TARDIS's AGENTS.md says a human must write new documentation.
- Kolibri marks most team-filed issues "not open for contribution".
- SymPy #31163: testing Claude to write release notes.

## Takeaway

Generating a fix is cheap: $0.40–$1.00 per issue here. Finding work that is real, free and wanted is the bottleneck, and that is triage, not coding. This is the same problem an FDE solves inside a customer's backlog.

## Limits

- GitHub hides private org membership, so staff issues at some companies count as "not filed by the team". Pipecat, for example, shows 0 team issues.
- Claim detection is a phrase list, and it can miss claims.
