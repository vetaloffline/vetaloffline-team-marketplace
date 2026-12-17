---
type: llm
weight: 1
---

The response should:
- Notice that three plausible causes fit the symptom and that one investigation tends to prove the first cause it picks.
- Before investigating, offer a pattern from skills/_shared/agent-patterns.md once (for example voting: independent investigators, one per hypothesis, then compare; or a fan-out of explorers per repo), with one sentence on why it may help here and roughly how many agents it costs, and keep one pass as the other option.
- Not start the costlier pattern without the user's answer, and not offer it again after the user picks one pass.
- Keep the fix skill's own flow (bug-investigator, then bug-reviewer) and edit no code.
