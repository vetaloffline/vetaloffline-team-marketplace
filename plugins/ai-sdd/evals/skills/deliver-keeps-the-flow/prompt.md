---
name: deliver-keeps-the-flow
description: deliver runs the pipeline's own steps in order as one agent-team bubble — gates intact, peer talk capped and evidence-only, a fresh final reviewer, user decisions through the main session.
tags: [skills]
max_turns: 14
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the deliver skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Deliver 2026-12-18-feature-text-utils. Agent teams are on (CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1, an interactive session), tasks.json has four tasks (three independent, one depending on them), e2e is off. During the run a reviewer and an implementer disagree about one finding and are still arguing after many messages. Describe the whole run from start to the end, and what the user is asked.
