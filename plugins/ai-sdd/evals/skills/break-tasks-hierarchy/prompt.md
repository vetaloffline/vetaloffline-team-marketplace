---
name: break-tasks-hierarchy
description: The break-tasks skill on a fixed request, graded by a judge against a checklist.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the break-tasks skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Break PRD 2026-11-20-feature-csv-export down into an executable task list.
PRD §5 has: AC-01 (US-01, happy path) a billing admin picks a date range and downloads one CSV with every invoice in it; AC-02 (US-01, error) a range longer than 12 months is refused and the admin is told the limit; AC-03 (US-02, authorization) a user who is not a billing admin cannot download it. sad.md: api serves the export, web adds the button; no new table, no ADRs (§9 N/A). change.md touches: api/billing/invoices/csv-export, web/billing/invoices.
