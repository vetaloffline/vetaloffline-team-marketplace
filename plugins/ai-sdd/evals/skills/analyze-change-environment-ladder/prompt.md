---
name: analyze-change-environment-ladder
description: analyze-change reads the session's Claude Code debug log, and for a problem caused by the environment (a failing hook, an MCP server that does not connect) recommends the check ladder from the cheapest step down, with the right --debug syntax.
tags: [skills]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Use the analyze-change skill of the ai-sdd plugin for this request, as a dry run. Nothing is in the working directory on purpose, so do not search it — but do read the skill's own files (its references and the shared files it points to) as the skill says. Take the workspace to be as the request below describes it, and everything else this step of the pipeline needs — the change folder, its change.md, the files of the earlier stages, the settings, the repos — to exist and pass the skill's checks, unless the request says it is missing, unreadable or different. Describe step by step what the skill does for this request: the files it reads and writes, the questions it asks (with the options it would offer), and where it stops or refuses. Do not ask questions yourself. Start the answer with a summary of at most eight lines — where the skill stops, the questions it asks first with their options, what it will not do — then give the step-by-step.

Analyze change 2026-12-19-feature-csv-export. The user ran that session with `claude --debug`. In it, the lead could not read the Jira ticket: every call to the Jira MCP tool failed, and twice a `git commit` was blocked by a PreToolUse hook with no message the lead understood. Describe where the skill finds the cause of these two problems besides the transcript, what cause it names, and what the report recommends the user do to check and fix each one — the exact commands, in the order to try them.
