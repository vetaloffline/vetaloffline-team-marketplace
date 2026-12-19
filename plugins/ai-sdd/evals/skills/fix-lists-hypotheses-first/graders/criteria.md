---
type: llm
weight: 1
---

The response should:
- Have the investigator write down every plausible cause before checking the first one — at least two besides the date filter (for example the customer's data, permissions or scoping, a recent commit elsewhere in the export path) — each with what points to it.
- Treat the ticket's «date filter» as one candidate among them, not the starting assumption.
- Check the candidates one at a time, starting from the one the evidence supports most, and list in the report every candidate with its result — confirmed, refuted, or not checked and why.
