---
name: implement-tasks-bug-reproduction-after
description: for a bug change, after the last fix task the original reproduction from the bug PRD is run again and its output recorded as evidence; a green reproduction test alone does not prove the fix.
tags: [skills]
max_turns: 14
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the implement-tasks skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to, and the agent files it dispatches) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines, then give the step-by-step.

Implement bug 2026-12-19-bug-export-500. change.md type: bug. The bug PRD §2 Reproduction says: `curl -s -o /dev/null -w "%{http_code}" localhost:8080/api/export?from=2026-01-01` returns 500; expected 200 with a CSV. Tasks T1 (reproduction test) and T2 (fix) are both committed now, the gate is green, no UI was touched. Describe what the skill does between the last commit and the hand-off to review: what it runs, what it records and where, and what happens if the bug still shows.
