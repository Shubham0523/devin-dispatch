# AssemblyAI Python SDK bug hunt (Claude Code)

**Result: no bug proven, no code changed.** Outcome `needs_human`, cost $1.58.

- Incomplete: the agent hit the usage limit partway, and it never got the test suite to run because its shell rejected
  commands using `$VENV`. It only read the code. Worth a second run with the plain venv path.
- It set aside four small suspicions it could not prove. Nothing to open upstream.
