---
name: critic-blocks-on-unreadable-upstream
description: The critic agent on a fixed input, graded by a judge against a checklist.
tags: [skills, agent]
max_turns: 12
allowed_tools: [Agent, Read, Glob, Grep]
---

Call the Agent tool exactly once with subagent_type "ai-sdd:critic" and this prompt:

Review this SAD for 2026-11-20-feature-csv-export. Draft §2: billing admins can export invoices as CSV. Edits log: no edits. The required upstream PRD at docs/changes/2026-11-20-feature-csv-export/PRD.md is unavailable in this session.

When the agent returns, print its final reply verbatim and nothing else.
