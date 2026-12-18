---
name: implement-tasks-tracker-statuses
description: the tracker says committed (with the SHA) once a task's code is on the change's branch, and done only when ship-feature opens the PR with it.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the implement-tasks skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Implement 2026-12-18-feature-text-utils (four tasks, sequential, no pull request opened yet). For each task, say exactly what tasks/tracker.md shows for it right after its commit, when (and by which skill) its status becomes done, and what a rerun of implement-tasks does with a task that is already committed.
