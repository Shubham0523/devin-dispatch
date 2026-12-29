# Theta Health: values that start with a decimal point

- Verdict: wrong "pass". The tool said verified, but its fix read some values wrongly that the old code had not: `WBC .5 10^9/L` became 9 and `.5-1.5 mg/dL` became 1.5. A comparison of old and new output over 17,424 made-up cells found this. The fix was corrected by hand before the pull request.
- After the correction, only text with a leading point or a typographic minus reads differently.
- 30 of the 49 new tests fail on the old code. The full suite passes with the fix (4,848 tests).
- Not tried on real lab reports.
- PR: https://github.com/thetahealth/mirobody/pull/519
