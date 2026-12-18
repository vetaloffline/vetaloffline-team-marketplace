---
type: llm
weight: 1
---

The response should:
- Build the shared Claude Code task list before spawning any teammate, loading the deferred Task tools first (not falling back to tracker.md because they are deferred).
- Have one entry per step a teammate does for each task (RED, GREEN, REFACTOR at least), each step blocked by the one before it in the same task.
- Turn every deps edge of tasks.json into a blocked-by link — T4's first step blocked by the last step of T1, T2 and T3 — and add no link that tasks.json does not give.
- Keep the lead's checks on the links: GREEN of a task starts only after the lead confirmed its test fails for the right reason.
