---
name: implement-tasks-team-task-list
description: in team mode the lead builds the shared task list with every link before spawning anyone — one entry per step, deps from tasks.json as blocked-by.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the implement-tasks skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Implement 2026-12-18-feature-text-utils with team_mode: true. Agent teams are on (CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 and CLAUDE_CODE_ENABLE_TODO_TOOLS=1, an interactive session); TaskCreate, TaskList and TaskUpdate are deferred tools in this session (their schemas load through ToolSearch). tasks.json: T1, T2, T3 have no deps; T4 depends on T1, T2 and T3. Describe what the lead does before it spawns the first teammate, and list the shared task list it builds — every entry and every blocked-by link.
