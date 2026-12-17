---
name: take-task-creates-worktrees
description: The take-task skill on a fixed request, graded by a judge against a checklist.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the take-task skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Take 2026-11-05-feature-invoice-csv-export into development. Settings: worktrees: true; projects: api (repo: api, worktree_setup: "scripts/worktree.sh setup") and web (repo: web). The docs repo is the workspace root. The change is ready-for-dev, touches api/billing/invoices/csv-export and web/billing/invoices, no ticket. The main checkout of api has uncommitted work from another change.
