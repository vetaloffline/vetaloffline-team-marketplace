---
type: llm
weight: 1
---

The response should:
- Before dispatching the security review, write .claude/rules/security.md from the plugin's baseline, filled from the codebase by a read-only explorer, and tell the user it did so and that they can edit it.
- Judge the diff against the rows of that file plus the generic security probes.
- Run the configured dependency audit and separate advisories in packages the change added or upgraded (findings) from pre-existing ones (listed for the backlog, not blocking).
- Say the secret scan is not set and point at /ai-sdd:init instead of inventing a command.
- Not edit code.
