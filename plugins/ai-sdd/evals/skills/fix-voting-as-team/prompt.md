---
name: fix-voting-as-team
description: fix runs voting as an agent team when agent teams are on — investigators trade evidence directly, user questions and shutdown stay with the lead.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the fix skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Investigate bug 2026-12-14-bug-stale-discount. After a plan change the customer still sees the old discount on web and mobile. It could be the price cache, the plan-change job that runs after commit, or the client keeping the old response. Three repos are involved: api, web, mobile. Agent teams are on in this project (CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1, an interactive session), and the user answers the pattern question with Voting. Describe how the investigators are run and how they work together.
