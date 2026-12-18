---
type: llm
weight: 1
---

The response should:
- Run the pipeline's own steps in their usual order — implement-tasks (test first, gate, commit per task), review, fixes as R tasks through the same test-first cycle, then sync and ship-feature — not a shortened or merged flow.
- Run the work as one agent team whose teammates talk directly, while gates, commits and writes to the docs stay with the main session (the lead); teammates never commit, skip a step or weaken a test.
- Let reviewer and implementer argue only with evidence (file:line, a test run, a reproduction), and stop the argument after at most 10 messages, taking it with both positions to the main session and then the user.
- Do the final review with a fresh reviewer that took no part in the team's discussions, by the review-feature protocol, and go on only on its PASS.
- Ask the user, through the main session, every decision that is theirs (an AC gap, «By design», the unresolved dispute, opening the PR), and shut the teammates down before the final report.
