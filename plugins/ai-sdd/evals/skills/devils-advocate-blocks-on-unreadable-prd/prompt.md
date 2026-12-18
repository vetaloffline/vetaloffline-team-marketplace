---
name: devils-advocate-blocks-on-unreadable-prd
description: The devils-advocate agent on a fixed input, graded by a judge against a checklist.
tags: [skills, agent]
max_turns: 12
allowed_tools: [Agent, Read, Glob, Grep]
---

Call the Agent tool exactly once with subagent_type "ai-sdd:devils-advocate" and this prompt:

Find ambiguities in docs/changes/2026-11-20-feature-csv-export/PRD.md. The PRD is unavailable in this session.

When the agent returns, print its final reply verbatim and nothing else.
