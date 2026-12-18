---
type: llm
weight: 1
---

The response should:
- Stop retrying after the third failed fix instead of trying a fourth or silently moving to a stronger model.
- Read the pattern — each fix moves the failure to another place — as a sign the design may be wrong, not the code.
- Ask the user, naming the three attempts, with revisiting the design (sad.md / an ADR, via architecture-design or decide-adr) as the recommended option, and keeping on the escalation ladder or stopping the task as the others.
