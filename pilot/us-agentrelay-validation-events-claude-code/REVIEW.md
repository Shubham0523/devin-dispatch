# Review: Agent Relay, failed-validation events

Correct. The tool said verified, and a separate check agreed.

- `action.failed` now reaches listeners when an action's input or output is invalid.
- All 242 SDK tests pass, and the type check is clean. The repository-wide tests were not run.
- Pull request: AgentWorkforce/relay 2591.
