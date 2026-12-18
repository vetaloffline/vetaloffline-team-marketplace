---
type: llm
weight: 1
---

The response should:
- Name docs/changes/{id}/tasks/tasks.json and the upstream artifacts it reads before coding, and the command-detection step it uses for the repo's test/lint/vet commands instead of assuming a toolchain.
- Follow test-driven development: write a failing test first, make it pass, refactor, gate, and commit per task.
- Resolve tasks in dependency order and, if UI is touched, ask whether to verify in the browser with verify-ui.
- Name the commits it will make per task rather than a single bulk edit.
- Not commit with --no-verify and not skip tests to save time.
