---
name: fix-regression-bisect
description: a regression is pinned to its commit with git bisect run and a reproduce script with the right exit codes, in a throwaway local clone, not a worktree of the repo.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the fix skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Investigate bug 2026-12-18-bug-discount-rounding. Invoice discounts round wrongly since this week; release tag v1.4.0 (40 commits ago) was correct — the user checked. One repo, api; the bug reproduces every time with `node -e "…buildInvoice(…)"`. Describe how the investigation finds the commit that introduced it: the commands, the script it writes and its exit codes, where it runs, and what goes into the report.
