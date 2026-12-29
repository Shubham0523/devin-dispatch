# Review: Hob, skipped fields in connector calls

Correct. The tool said verified, and a separate check agreed.

- A real Pydantic model rejected the old call and accepts the new one.
- Three new tests fail without the change. The two failures left in the full suites (a PyPI install and the microphone) have causes outside the change.
- No live connector or real model was used.
- Pull request: FrigadeHQ/hob 27.
