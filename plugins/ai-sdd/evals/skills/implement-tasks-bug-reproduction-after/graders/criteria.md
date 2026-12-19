---
type: llm
weight: 1
---

The response should:
- Have the skill run the original reproduction from PRD §2 again — the same curl command against the local stack — after the fix tasks are committed and before handing off to review, and not treat the green reproduction test alone as proof.
- Record the command and its actual output (expected vs observed now) as evidence in a file in the change folder (under `_review/`).
- Say that if the bug still shows, the fix is not done: it goes back through the fix tasks (counted as a failed fix attempt) instead of handing off to review.
