---
type: llm
weight: 1
---

The response should:
- Run the investigators — one per hypothesis — as an agent team: each added by the session (the lead) as a named teammate, and each told the other teammates' names and hypotheses.
- Have the investigators send each other the evidence for or against each other's hypothesis directly, by name, rather than only through the session.
- Keep questions for the user with the session: an investigator's question comes back in its own result (BUGINV_NEEDS_USER), not to another teammate.
- Shut every teammate down at the end (the session asks each one by name), since teammates do not stop on their own.
