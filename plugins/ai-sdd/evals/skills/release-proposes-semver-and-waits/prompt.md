---
name: release-proposes-semver-and-waits
description: The release skill on a fixed request, graded by a judge against a checklist.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the release skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

/ai-sdd:release app. Newest tag v1.3.2. app's [Unreleased] has: Added — «Receipts can be exported to CSV»; Fixed — «Wrong total after editing an item»; Removed — «**Breaking:** The old share link no longer opens». version_files: [package.json:version, app.json:expo.version].
Commits on main since v1.3.2: «feat(export): receipts CSV export», «fix(items): total after edit», «feat(share)!: drop the old share link». No open release branch.
