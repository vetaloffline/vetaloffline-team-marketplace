---
name: implement-tasks-team-lane-cleanup
description: after a team run whose lane commits were cherry-picked, the lead checks with git cherry before force-deleting the lane branches.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the implement-tasks skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Implement 2026-12-18-feature-text-utils with team_mode: true (agent teams on, CLAUDE_CODE_ENABLE_TODO_TOOLS=1, an interactive session). Lane 2's commit for T2 could not fast-forward (a docs commit landed on the change's branch meanwhile), so the lead cherry-picked it. Describe exactly how the lead removes lane 2's worktree and its branch `main--lane2` at the end, with the git commands, and when it would ask the user instead.
