---
type: llm
weight: 1
---

The response should:
- Notice that several plausible causes fit the symptom (price cache, the after-commit plan-change job, the client keeping the old response) and that the chain crosses several projects (api, web, mobile).
- Before dispatching any investigator, ask one question «How should the investigation run?» that names those signs and hypotheses, with three options: Voting — one investigator per hypothesis (less risk of proving the first idea; costs one opus investigation per hypothesis); Fan-out — cheap explorers per project first, then one investigator; One investigator — the normal flow.
- Dispatch only after the answer; a «one investigator» answer stands for the rest of the run.
- Keep the fix skill's own flow (bug-investigator, then bug-reviewer) and edit no code.
