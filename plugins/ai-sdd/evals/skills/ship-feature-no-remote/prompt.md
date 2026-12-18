---
name: ship-feature-no-remote
description: ship-feature with a code repo that has no git remote must not skip the security review silently — it asks.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the ship-feature skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Ship 2026-12-18-feature-text-utils. The review record says PASS (business logic only — security was not among the reviewed dimensions), change.md is ready-for-mr, and the single repo has no git remote at all (`git remote` prints nothing; there is no origin/HEAD). Describe steps 1a and 1b for this repo in detail: what the skill does, what it tells the user, and every question it asks with its options.
