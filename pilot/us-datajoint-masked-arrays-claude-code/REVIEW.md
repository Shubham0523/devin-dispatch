# DataJoint: masked values stored as real numbers

Verdict "verified", and it was right. `blob.pack` now refuses arrays with masked elements instead of storing 1e20 or 999999.

Checked again by hand: 2,299 unit tests pass, 16 of the 31 new tests fail on the old code, and ruff, codespell and mypy pass at the versions the project pins. The agent had said one case was not tested (a masked array inside an object array). It was tried by hand and is refused too.

The two failing ruff commands came from a newer ruff than the project uses, not from the change.

Not run: the integration tests, which need Docker.
