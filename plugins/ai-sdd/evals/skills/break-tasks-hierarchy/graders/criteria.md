---
type: llm
weight: 1
---

The response should:
- Draw a task breakdown with clear, verifiable tasks and a sensible dependency order.
- Use the plugin's task template shape and target tasks.json in the change's tasks directory.
- Reference the acceptance criteria each task satisfies.
- Not merge concerns the PRD separates, and not leave a task so fuzzy that a developer cannot act on it.
- Handle a missing PRD by saying so rather than inventing tasks.
