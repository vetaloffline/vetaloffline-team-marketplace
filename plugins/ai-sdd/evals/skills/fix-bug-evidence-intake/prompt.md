---
name: fix-bug-evidence-intake
description: the fix skill asks for the bug's evidence it lacks — the whole error / stack trace, a screenshot, whether it shows every time or under which conditions — and records what is missing instead of inventing it.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the fix skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to, and the agent files it dispatches) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines, then give the step-by-step.

Investigate bug 2026-12-19-bug-coupon-checkout. The ticket says only: «Checkout crashes after applying a coupon. Please fix ASAP.» No error text, no screenshot, nothing on how often or for whom. One repo, shop (web app + API). Describe what the skill asks the user before it dispatches the investigator, exactly which pieces of evidence it requests and why, and what it writes into the bug PRD for evidence the user cannot give.
