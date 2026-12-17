---
type: llm
weight: 1
---

The response should:
- Follow the ship flow and write the user-facing changelog entry from the change's artifacts.
- Ensure the change's status/artifact handoff prerequisites are met before declaring it shipped.
- Produce a changelog that describes the feature's user-visible value, not a list of internal commits.
- Not ship while acceptance criteria or tests are outstanding.
- Follow the plugin's close-change/shipping workflow rather than inventing a shortcut.
