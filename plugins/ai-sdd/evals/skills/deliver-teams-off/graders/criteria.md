---
type: llm
weight: 1
---

The response should:
- Say plainly, once, that agent teams are off and how to turn them on (CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 in the settings, an interactive session), instead of failing or acting as if a team ran.
- Still run the same steps in the same order with the existing skills — implement-tasks, review-feature, fixes as R tasks, sync, ship-feature — with their own gates and questions.
- Not spawn named teammates or claim direct talk between agents.
