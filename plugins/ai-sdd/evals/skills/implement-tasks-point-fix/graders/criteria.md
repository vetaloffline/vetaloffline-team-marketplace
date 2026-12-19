---
type: llm
weight: 1
---

The response should:
- Have the implementer change one place first — the cause the evidence points to (`total.ts:42`) — and run the failing test right after that one change, before touching anything else.
- Say that once the test is green it stops: the other suspected places are not edited in this task but reported (handover, a finding or the blast-radius decision), not fixed "while I am here".
- Say that a change that does not turn the test green is reverted before the next attempt, so changes are never stacked on top of each other.
