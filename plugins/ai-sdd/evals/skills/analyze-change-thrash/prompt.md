---
name: analyze-change-thrash
description: analyze-change finds where the user corrected the agent twice or more on the same point (thrash) and treats it as a signal.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the analyze-change skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Analyze change 2026-12-18-feature-text-utils. In the session that ran implement-tasks the user corrected the lead three times in a row about the same thing — how truncate counts an emoji — before it got it right. Describe how the skill finds this in the transcripts, how it appears in the report (which section, what it records), and what cause and recommendation it can lead to.
