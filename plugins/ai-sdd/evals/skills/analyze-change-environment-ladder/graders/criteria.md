---
type: llm
weight: 1
---

The response should:
- Use the session's Claude Code debug log (`~/.claude/debug/<session>.txt`, found by the digest script) as evidence for the two problems: the MCP server's connection errors and the hook that finished with a non-zero status, each cited by log line.
- Name the cause of both as the environment, not the plugin's text, so neither leads to a plugin change.
- Recommend a check ladder from the cheapest step down, stopping at the step that answers: `/context`, then the focused commands (`/mcp` for the Jira server, `/hooks` for the hook, plus `/permissions`, `/status` or `/doctor` as needed), then `/debug`, then restarting with a filtered `claude --debug=mcp` or `--debug=hooks`.
