# Tracecat: Splunk upload

- Verdict: right. The tool said "verified".
- Changed by hand: the test file was cut down, because the project's guide says not to mock vendor APIs (the task had asked for a fake Splunk). An invisible character in the code was written out as `\ufeff`.
- 7 of the 9 final tests fail on the old code. The larger fake-Splunk tests also pass.
- Not checked: the full suite (needs Docker) or a real Splunk server.
- PR: https://github.com/TracecatHQ/tracecat/pull/4769
