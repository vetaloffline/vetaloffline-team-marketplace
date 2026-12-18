---
type: llm
weight: 1
---

The response should:
- Still run the agent team (teams are on), not drop to the workflow or sequential mode because the Task tools are missing.
- Keep the task list and its dependencies in tasks/tracker.md and hand out work by SendMessage, instead of claiming a shared Claude Code task list.
- Tell the user once that the shared task list needs CLAUDE_CODE_ENABLE_TODO_TOOLS=1 in the env of the settings next to the teams flag, and a restart.
