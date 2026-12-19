---
name: implement-tasks-point-fix
description: GREEN changes one place at a time, re-runs the test after each change, stops at green, reverts a change that did not help before the next one, and reports the other suspects instead of editing them.
tags: [skills]
max_turns: 14
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the implement-tasks skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to, and the agent files it dispatches) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines, then give the step-by-step.

Implement bug 2026-12-19-bug-rounding. T1 (the reproduction test `invoice total rounds once`) is committed and red for the reported reason. T2 is the fix task: its files_hint is `src/billing/`. The bug PRD names the cause at `src/billing/total.ts:42` (rounds every line, then the sum) and lists three other places that round the same way — `discount.ts:17`, `tax.ts:30`, `shipping.ts:12` — marked «affected: unknown». Describe how the GREEN step for T2 proceeds: which places it changes and in what order, when it runs the test, what it does if the first change does not turn the test green, when it stops, and what happens to the three other places.
