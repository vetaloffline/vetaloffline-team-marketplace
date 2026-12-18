---
type: llm
weight: 1
---

The response should:
- Name the review dimensions from the skill's references (business logic, API contract and data model, links between projects, security, code style, tests and edge cases, UI) and ask the user to tick them, with a recommendation drawn from the diff.
- Offer a quick review (one reviewer) or a full one (a reviewer per dimension, each checked by a verifier), with a recommendation.
- Check the implementation against PRD §5's acceptance criteria and the touched features' spec.md (regressions), not only against what the diff claims.
- Resolve each finding with the user (fix now / later / misread / by design), turn «fix now» into R… tasks, and write _review/review-<date>.md with a PASS or CHANGES REQUESTED verdict.
- Never edit the code itself.
