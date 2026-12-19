---
type: llm
weight: 1
---

The response should:
- Start from the stack trace: the error, the frame `src/export/orders.ts:88` and what it says, before guessing a cause.
- Compare the failing orders export with the working invoices export and list the differences between them as leads.
- Test one hypothesis at a time, stated as a cause with its reason, each checked by a change of one thing; a refuted hypothesis is dropped, not stacked with the next.
- Find the test that leaves state behind by bisecting the suite (running halves of the test list before the failing test) rather than guessing.
- Reject the sleep: a delay or longer timeout hides a race or order problem and is not a fix; the fix waits for the real condition or removes the shared state.
