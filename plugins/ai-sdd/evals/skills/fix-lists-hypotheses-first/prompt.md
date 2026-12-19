---
name: fix-lists-hypotheses-first
description: a single investigator writes down every plausible cause before it checks the first one — the ticket's guess is one candidate, not the start — orders them by evidence and reports the ones it did not check.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the fix skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to, and the agent files it dispatches) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines, then give the step-by-step.

Investigate bug 2026-12-19-bug-empty-export. The CSV export of orders comes back empty for some customers since last week. The ticket says: «It is the date filter, it was changed recently.» The full stack trace and a sample customer id are in the ticket. One repo, api; the user answers «One investigator» to the pattern question. Describe how that one investigator gets from the symptom to a cause: what it writes down before it checks anything, what role the ticket's guess plays, in what order it checks, and what the report says about causes it did not check.
