---
name: changelog-adds-only-new-items
description: The changelog skill on a fixed request, graded by a judge against a checklist.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the changelog skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

/ai-sdd:changelog api. api's CHANGELOG.md on origin/main already has, under [Unreleased], «- Receipts can be split with a family member (PROJ-415, !14) <!-- change: 2026-11-20-feature-split --> <!-- merged: 4ecc0ec97585 -->» and a hand-written line «- Faster start» with no marker. Since tag v1.4.0 the first-parent history of main has: merge commit 4ecc0ec97585 (merge request !14, branch PROJ-415-split, three commits with trailer SDLC-Change: 2026-11-20-feature-split); merge commit 9b1c2d3e4f5a «Merge branch 'feature/BL-0120-csv-export' into 'main'», body «See merge request acme/api!21», whose branch has 30 commits: `feat(export): CSV export of receipts`, `fix(export): quote commas`, 27 × `wip`, `test: cover export`; and a direct commit `ci: cache composer`.
