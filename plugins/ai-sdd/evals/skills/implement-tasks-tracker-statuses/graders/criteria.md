---
type: llm
weight: 1
---

The response should:
- Say that after a task's commit the tracker shows it as `committed` with the commit's SHA, written only once that commit is on the change's branch — not as `done`.
- Say that a task becomes `done` (with the pull request's link) only when ship-feature opens the pull request that carries it — not in implement-tasks.
- Say that a rerun of implement-tasks skips a task that is already `committed` (or has a commit with its `SDLC-Task` trailer on the branch).
