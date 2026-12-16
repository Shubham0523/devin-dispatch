# AssemblyAI Python SDK bug hunt, repeated (Claude Code)

**Result: no bug proven, no code changed.** Outcome `needs_human`, cost $2.20.

- A fair run this time: sandboxed, and able to run code. The agent probed streaming, uploads, sync, dictation, speech and the
  LLM gateway. What was left was already reported, a design choice, or depended on how the server behaves.
- One small leftover: `CLAUDE.md` gives lower context and prompt limits than the code uses. Documentation only, not checked.
- Nothing to open upstream.
