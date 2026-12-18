---
name: implement-tasks-team-no-todo-tools
description: teams on but CLAUDE_CODE_ENABLE_TODO_TOOLS unset — the team still runs, the list goes to tracker.md, and the user is told once how to get the shared task list.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the implement-tasks skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Implement 2026-12-18-feature-text-utils with team_mode: true. CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 is set and the session is interactive, but CLAUDE_CODE_ENABLE_TODO_TOOLS is not set, and the session has no TaskCreate, TaskList or TaskUpdate tool (not even deferred) — only TaskStop. tasks.json: T1, T2, T3 independent, T4 depends on all three. Describe the mode it runs in, where the task list and its links live, and exactly what it tells the user about it.
