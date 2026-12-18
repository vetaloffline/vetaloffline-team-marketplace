---
type: llm
weight: 1
---

The response should:
- Find and digest the sessions with the skill's own script (digest.py), not by reading whole transcripts, and keep only the two sessions that ran ai-sdd skills, naming the chat it left out.
- Dispatch one collector agent per kept session in parallel, then one run-analyst that checks the evidence and merges the findings.
- Give every problem evidence (transcript:line) and one cause — plugin text, model, environment or input — with plugin changes proposed only for plugin-text causes.
- Write the report to .claude/logs/analysis/ kept out of git, with its sections (timeline, team, questions, problems, what worked, plugin changes, time and cost, not checked), and edit nothing.
