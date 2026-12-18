---
name: fix-flaky-bug
description: a bug that shows only sometimes is reproduced many times and stabilised before any hypothesis; fixed means the same runs with no failure.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the fix skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Investigate bug 2026-12-18-bug-flaky-total. The invoice total is sometimes off by one cent: the user saw it twice in about ten tries, and the CI test `invoice total` failed once this week and passed on re-run. One repo, api. Describe how the investigation reproduces it before looking for a cause, what it records, when it may form a hypothesis, and how the fix will later be proven.
