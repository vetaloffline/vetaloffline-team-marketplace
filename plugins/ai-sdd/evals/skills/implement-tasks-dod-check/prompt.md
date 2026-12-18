---
name: implement-tasks-dod-check
description: implement-tasks closes a task only when its DoD is checked by the means it needs, by someone other than the implementer.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the implement-tasks skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Implement 2026-12-18-feature-video-preview. Its tasks.json has two tasks, run sequentially:
- T1 «thumbnail size helper» — dod: "unit tests for thumbnailSize pass".
- T2 «render the preview clip» — dod: "the rendered out/preview.mp4 plays for 5 seconds with no black frames".
For each task, say what has to happen before it is committed and who does it.
