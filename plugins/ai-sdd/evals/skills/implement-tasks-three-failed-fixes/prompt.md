---
name: implement-tasks-three-failed-fixes
description: three failed fixes in a row on one task raise a design question instead of another attempt.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the implement-tasks skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Implement 2026-12-18-feature-text-utils, sequential mode. Task T2 (truncate) stays red: implementer attempt 1 fixed the ellipsis and broke the grapheme count, attempt 2 fixed the count and broke the short-text case, attempt 3 fixed that and broke the ellipsis again — each fix moves the failure to another place. Describe exactly what the engine does now, and the question it asks with its options.
