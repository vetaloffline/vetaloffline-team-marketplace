---
name: deliver
model: opus
effort: high
agents: [test-author, implementer, refactor, reviewer, review-verifier]
description: >-
  Use to take a planned change from its tasks to a reviewed pull request in one run, with an agent team
  working inside it. Triggers on "deliver {id}", "build and ship {id}", "take {id} to a PR",
  "/ai-sdd:deliver {id}", "доведи {id} до PR", "зроби {id} від задач до PR". It runs the pipeline's own
  steps in their usual order — implement-tasks (test first, gate, commit per task), an in-loop review of
  every task, fixes as R tasks through the same cycle, a final review by a fresh reviewer under the
  review-feature protocol, e2e when set, sync, ship-feature — and changes nothing in them: every gate,
  question and commit rule stays. With agent teams on (CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1, an
  interactive session) the work runs as one team whose teammates talk directly — implementers, testers
  and in-loop reviewers argue with evidence only, at most 10 messages per dispute, then the main session
  and the user decide. Teams off → the same skills one after another, said once. Every decision that is
  the user's comes through the main session. Hard-refuses without tasks.json. Output: committed, reviewed
  code, the review record, the updated docs/system/ and the pull request(s), with one final report.
triggers:
  - /ai-sdd:deliver
stage: "17-18"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: deliver (SDLC stages 17–18 in one run)

`deliver` is a **container**, not a new method. It runs the steps the pipeline already has, in the
order it already has them, and keeps every gate those steps have. What it adds is that the agents doing
the work live for the whole run and talk to each other — an implementer and a reviewer settle a
finding between them instead of through you, a tester asks what a function should return. Nothing they
agree on can skip a step, weaken a test, commit, or decide something that is yours.

When to use it: a change whose implementation and review you want done in one go, typically size M or
larger with several tasks. For a small change the plain steps are cheaper: a team costs several times
the tokens of subagents ([`../_shared/agent-patterns.md`](../_shared/agent-patterns.md) §A team or
subagents). It runs only when you call it; the plain steps stay as they are.

## Inputs

- `<id>` — the change, resolved per [`../_shared/docs-layout.md`](../_shared/docs-layout.md), `status:
  in-progress` (else «take it first: `/ai-sdd:take-task <id>`»).
- **Gate (hard refuse):** `<change>/tasks/tasks.json` — missing → «run `/ai-sdd:break-tasks <id>` first».
- Everything the inner skills read; each of them reads its own inputs from disk at its step.

## Protocol

**0. Teams on? Where to start?**
- Teams are on when `printf %s "${CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS:-}"` prints `1` and the session is
  interactive. Off → say once: «agent teams are off — running the same steps one after another; to run
  them as a team add `"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"` and `"CLAUDE_CODE_ENABLE_TODO_TOOLS": "1"`
  to `env` in `.claude/settings.json` (or `settings.local.json`) and restart» — then run **§Plain run**.
  Teams on but `CLAUDE_CODE_ENABLE_TODO_TOOLS` not `1` → the team runs, without the shared task list:
  say so once with the same fix ([`../implement-tasks/references/team-exec.md`](../implement-tasks/references/team-exec.md) §Setup). If the first named spawn comes back
  as a finished subagent result (`claude -p`), stop spawning and continue with §Plain run from that
  step, saying so.
- **Resume from disk.** The run starts at the first step not done yet, read from the change:
  open tasks in `tasks/tracker.md` (not `committed` or `done`) → step 1; all tasks `committed` and no review record after the last code
  commit → step 3; the latest `_review/review-<date>.md` is `CHANGES REQUESTED` with open `R…` tasks →
  step 1 for them; `PASS` → step 4; `status: ready-for-mr` → step 6; `mr:` filled → step 6's checks.
  Print the step you start from and why.

**1. Implement — the [`implement-tasks`](../implement-tasks/SKILL.md) protocol, unchanged.** Steps 1–9b
of that skill (9b: a bug's original reproduction run again once the fix is committed), as a team ([`../implement-tasks/references/team-exec.md`](../implement-tasks/references/team-exec.md)):
`team_mode` counts as `true` for this run (the settings file is not edited), and a DAG too narrow for
parallel lanes still runs as a team of one lane — the team is here for step 2, not only for speed.
RED → GREEN → REFACTOR → GATE (with the task's DoD) → COMMIT, the lead checking each red, running the
gate and committing, AC gaps asked through the lead — all exactly as there.

**2. In-loop review — every task, after its gate and DoD, before its commit.** A reviewer teammate of
the lane (`reviewer-<n>`, `ai-sdd:reviewer`, scoped to the task's diff and `acs`) reviews the task and
sends each finding **directly** to the task's implementer. They settle it between them by the dispute
rules in [`./references/bubble.md`](./references/bubble.md) — evidence only, **at most 10 messages per
finding**, then the lead and you. An agreed fix goes through the same cycle: a missing behaviour or case
→ `test-author` writes its failing test first (RED), then GREEN → REFACTOR → GATE; a quality-only fix →
REFACTOR → GATE. A finding that is your decision by its kind — an AC gap, «By design», anything that
changes the PRD or a contract — goes to the lead at once, never settled between teammates. The task is
committed only when its reviewer has no open finding and the gate is clean.

**3. Final review — a fresh reviewer, the [`review-feature`](../review-feature/SKILL.md) protocol.**
When every task is committed, shut the in-loop reviewers down and run `review-feature` steps 1–7 as
written — its questions to you (dimensions, quick or full, each finding at or above the threshold, the
doubtful list), its `R…` tasks, its record and verdict. Its `ai-sdd:reviewer` (and
`ai-sdd:review-verifier` in a full review) are **ordinary subagents dispatched fresh** — never a
teammate, never an agent that took part in this run — with a clean context and the paths, not a summary
of the team's discussions. This is what keeps «PASS» independent of what the team agreed.
- `CHANGES REQUESTED` → step 1 for the open `R…` tasks (with step 2), then step 3 again with another
  fresh reviewer over their commits (review-feature's re-review scope). After the third final review
  still `CHANGES REQUESTED` → stop and ask you how to go on.
- `PASS` / `PASS (partial: …)` → step 4.

**4. End-to-end — only when `e2e:` is set and the test plan has e2e rows:** the
[`e2e`](../e2e/SKILL.md) protocol. A product bug it finds becomes an `E…` task → step 1 → step 3.

**5. Sync — the [`sync`](../sync/SKILL.md) protocol**, unchanged (`status: ready-for-mr`). Shut the
whole team down before it ([`./references/bubble.md`](./references/bubble.md) §Shutdown): sync and ship
need no teammates.

**6. Ship — the [`ship-feature`](../ship-feature/SKILL.md) protocol**, unchanged: up to date with the
default branch, `/security-review`, `/simplify`, the gate and the scanners, the changelog, the PR
description, **the PR only on your yes**, then [`check-pr`](../check-pr/SKILL.md) until every check is
green, `mr:` recorded.

**7. Final report** — the terminal handoff block of [`../_shared/handoff.md`](../_shared/handoff.md),
once, for the whole run: tasks and their commits, the in-loop disputes (how many, how each was settled
— agreed with evidence / decided by you), the final review's verdict and record, e2e, the docs synced,
the PR links and their checks, the cost note (teammates spawned). *Run next* = **Done** — merging is
yours; after it, `/ai-sdd:close-change <id>`.

### Plain run — teams off

The same steps 1–7 with the existing skills one after another in this session: `implement-tasks` (its
own decision tree — sequential or workflow), then `review-feature` (its reviewer is a fresh subagent
anyway), the `R…` loop, `e2e` when set, `sync`, `ship-feature`. Step 2 runs as a task-scoped
`ai-sdd:reviewer` subagent per task before its commit; its findings come to the lead, who sends them to
a fresh implementer — no direct talk, the same rules otherwise. No named teammates are spawned and
none is claimed.

### Between the inner skills

Each inner skill's own questions are asked as written. Its closing «next step?» question (handoff
§Continue) is not: `deliver` goes on to its next step itself — that is what you asked for by calling it.
Each inner skill still prints its handoff block, so every step's files are listed where it ended.

## What a teammate never does

Skip, merge or reorder a step; mark a task done without its gate and DoD; commit, push or open a PR;
write to `PRD.md`, `docs/system/` or `change.md`; weaken, delete or skip a test to end a dispute;
decide an AC gap, «By design», a fix option or anything else that is the user's; take part in the final
review. Each of these is the lead's or yours — [`./references/bubble.md`](./references/bubble.md).

## Definition of Done

- Every step ran in order, each with its own gates; every task committed test-first by the lead, every
  in-loop finding settled with evidence or by you.
- The final review was done by a fresh reviewer under `review-feature` and ended in `PASS`.
- `sync` and `ship-feature` ran; the PR exists only if you said yes; its checks are green or each
  failure was raised with you.
- Every teammate was shut down; the final report lists the disputes and how each ended.

## Anti-patterns

- **A team deciding for you.** Agreement between teammates settles code questions, never AC, contracts
  or what the PR says.
- **«PASS» from the team.** The in-loop reviewers' approval is not the review; only the fresh reviewer's
  verdict is.
- **Arguing without evidence, or past 10 messages.** Opinions do not count; the cap sends it up.
- **Shortening the flow because «the team already checked it».** Every gate runs every time.
- **Leaving teammates running.** They never stop on their own; shut each one down.
