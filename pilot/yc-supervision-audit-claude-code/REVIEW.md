# supervision bug hunt (Claude Code), Roboflow, YC S2020

**Bug:** `ClassificationDataset.as_folder_structure` (`src/supervision/dataset/core.py`) exports a class whose name starts
with `.`, but `from_folder_structure` skips hidden folders. On reload that class's images are gone and later class ids
shift, with no error.
**Fix:** raise `ValueError` for such names, next to the existing class-name checks.

- **verified** and **proven**; mutation 2 of 2. No open PR or issue covers it.
- **Low impact, not worth a PR on its own:** class names starting with a dot are rare, and the fix makes an export that
  used to finish raise an error. If used at all, ask in an issue first.
- The agent reports finding nothing wrong in YOLO, COCO, VOC, LabelMe and CreateML round-trips, or in hand-checked
  metrics. Video and `cv2` were not covered (their tests don't run here).
- Rules for a PR: sign the CLA, write the description yourself, disclose AI help, run pre-commit (not run here).
- Cost $1.41. Self-report correct.
