---
name: fix-investigation-discipline
description: the investigator reads the stack trace first, compares the broken path with a working neighbour, tests one hypothesis at a time, finds a polluting test by bisecting the test list, and never accepts a sleep as the fix for a race.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the fix skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to, and the agent files it dispatches) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines, then give the step-by-step.

Investigate bug 2026-12-19-bug-export-flaky. The CSV export test `exports orders` fails with `TypeError: Cannot read properties of undefined (reading 'id') at mapRow (src/export/orders.ts:88)` when the whole suite runs, but passes when run alone. The very similar `exports invoices` endpoint and its test always pass. A teammate suggests adding `await sleep(500)` before the export call. One repo, api. Describe how the investigator works this bug: what it looks at first, how it uses the working invoices export, how it forms and tests hypotheses, how it finds why the test fails only in the suite, and what it says about the sleep.
