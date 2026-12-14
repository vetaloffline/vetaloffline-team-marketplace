---
name: e2e
model: opus
effort: high
agents: []
description: >-
  Use after review-feature passed and before sync, when the project has end-to-end suites
  configured (e2e: in .claude/ai-sdd.local.md): it writes the change's end-to-end scenarios — the
  rows of test-plan.md at level e2e / e2e-through-UI — into the suite each row names, after the code
  exists (heavy tests, so not test-first), runs them against a local stack, and
  records the result in docs/changes/{id}/_review/e2e-<date>.md. A scenario that fails because the
  code is wrong is never weakened: it becomes a fix task for implement-tasks. The suite may live in
  a separate repo or a folder of a project repo; with no e2e: key it asks once where (an existing
  folder, a new one it creates, or no e2e at all) and writes the answer back to settings. Triggers
  on "e2e for {id}", "write e2e tests for {id}", "/ai-sdd:e2e {id}", "e2e тести для {id}",
  "напиши e2e", "прожени e2e". Output: scenarios + steps in the e2e suite on the change's branch,
  _review/e2e-<date>.md with Verdict GREEN | FAIL | SKIPPED.
triggers:
  - /ai-sdd:e2e
  - "e2e for"
  - "e2e тести"
stage: "17b"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: e2e (end-to-end scenarios after the implementation)

Unit and integration tests are written test-first inside `implement-tasks`. End-to-end scenarios
are not: they drive the whole stack, are slow and depend on the real flow existing, so this skill
writes them **after** the code passed `review-feature`, in the suite the project keeps for them,
and proves the change works across projects. What to test was fixed earlier — `plan-tests` wrote
the scenario texts (Given / When / Then from the AC) before any code.

It **never edits production code** and never weakens a scenario to make it pass. A red scenario is
either a test mistake (fixed here) or a product bug (sent back to `implement-tasks` as a task).

Layout and the change folder → [`../_shared/docs-layout.md`](../_shared/docs-layout.md). Question
phrasing → [`../_shared/ask-style.md`](../_shared/ask-style.md). Settings →
[`../implement-tasks/references/settings.md`](../implement-tasks/references/settings.md).

**«Not now».** When the user puts off something this skill raised, it goes to `<change>/_todo/` and the skill carries on → [`../_shared/todo.md`](../_shared/todo.md).

## The `e2e:` setting

```yaml
e2e:                 # unset → ask once (§Where the suite lives); off → no e2e stage at all
  repo: .            # repo holding the suite, path from the workspace root (a separate e2e repo or a project repo)
  path: tests/e2e    # folder of the scenarios inside that repo
  cmd_up: ""         # brings the local stack up; empty → detect from the repo, confirm, write back
  cmd_down: ""       # stops what cmd_up started, data kept (compose: stop + rm, never -v); empty → only the services this run started are removed
  cmd_run: ""        # runs scenarios; the scenario files are appended; empty → detect, confirm, write back
  rules: ""          # the suite's own conventions file(s); empty → the repo's CLAUDE.md / AGENTS.md / README
```

A workspace with more than one suite — say one that drives the services' APIs and one that drives
the UI — lists them, each with a `name` and the keys above, plus two that route the test plan's rows:

```yaml
e2e:
  - name: api                # how the test plan and the report name the suite
    repo: e2e-api
    path: features
    cmd_run: "make e2e"
    levels: [e2e]            # test levels it takes; omitted = every e2e level
    projects: [api, billing] # projects whose flows it covers; omitted = every project
  - name: ui
    repo: web
    path: tests/e2e
    cmd_run: "npm run e2e"
    levels: [e2e-through-UI]
```

| Value | Meaning |
|---|---|
| absent or `{}` | not decided yet — the first skill that needs it (`plan-tests`, or this skill) asks once |
| `off` | the project has no end-to-end suite: no e2e rows in test plans, no e2e stage, gates don't look for a report |
| `{ repo, path, … }` | one suite, read as a list of one named `e2e`, taking every e2e level for every project |
| a list of suites | each suite takes the rows whose level is in its `levels` and whose flow crosses one of its `projects`; e2e rows are written there, by this skill only |

**Every suite that covers a flow gets its rows.** An AC at an e2e level gets a row in **each** suite
whose `levels` and `projects` match it — an API suite and a UI suite both, when both cover the flow.
A suite is left out of an AC only by the user's choice at `plan-tests`, with the reason written in
the plan.

## Inputs

- `<id>` — the change, resolved per docs-layout §How a skill resolves its `<id>`. `<change>` = `docs/changes/<id>/` — or the same path in the change's **docs worktree** when it has one: look there first (`git -C <docs repo> worktree list`; [`worktrees.md`](../_shared/worktrees.md) §Finding the change).
- **Gate (hard refuse):**
  - `change.md` `status: in-progress` → else refuse with the status.
  - The latest `<change>/_review/review-<date>.md` shows `PASS` or `PASS (partial: …)` → else «run `/ai-sdd:review-feature <id>` first — e2e scenarios are written against reviewed code».
  - `e2e:` is `off` → say «this project has no e2e suite (`e2e: off`)» and hand over to `/ai-sdd:sync <id>`.
  - `e2e:` absent → §Where the suite lives first.
- **The e2e rows** — `test-plan.md` (or `PRD.md` `## Test plan` for XS/S) §E2E scenarios: each row names the scenario, its AC, the Given / When / Then text and the projects the flow crosses. No rows → write nothing, say «no e2e scenarios in the test plan», hand over to `/ai-sdd:sync <id>`. A bug's rows start with the reproduction scenario (AC «before» → the expected «after»).
- `PRD.md` §5 — the exact AC wording the scenarios assert; `sad.md` §6 — the flow each scenario follows; the API contract (`contracts/api-sync-report.md` names where it lives) — the requests and events the steps use.
- The suite itself: its rules (`e2e.rules`, else the repo's `CLAUDE.md` / `AGENTS.md` / `README`), three existing scenarios and their step definitions in the area the change touches — framework, naming, tags, fixtures, data setup and cleanup are **detected, never assumed**.

## Where the suite lives (only when `e2e:` is absent)

1. **Look for candidates** in the workspace: folders such as `e2e/`, `tests/e2e/`, `test/acceptance/`, `features/` holding scenario files (`*.feature`, `*.spec.*`, `*_e2e_*`), an end-to-end runner config (a browser-automation or BDD-runner config file), a repo in the workspace whose README or name says it holds end-to-end / acceptance tests.
2. **One `AskUserQuestion`, several answers allowed** (multiSelect): each candidate found («use `<repo>/<path>`») · «create a new folder» (proposed: `tests/e2e` in the repo of the project the change touches most, or a new repo the user names) · «no e2e tests in this project». The recommended options are every strong candidate, else «create». Two or more picked → one more question per suite: its name, which levels it takes (e2e / e2e-through-UI) and which projects' flows it covers, proposed from what it drives (an HTTP-level runner → e2e; a browser runner → e2e-through-UI).
3. **Write the answer back** into `.claude/ai-sdd.local.md`: `e2e: { repo, path }` for one suite, a list of suites (§The `e2e:` setting) for several, or `e2e: off`. It is asked once per workspace; adding a suite later is an edit of that file or `/ai-sdd:init --section=e2e`.
4. **A new folder** has no harness yet. Propose one runner that fits the stack the scenarios drive (from `system/services/<project>/architecture.md`: an HTTP-level runner for an API-only chain, a browser runner when the flow goes through a UI) in one question, then create the minimum: the runner config, one smoke scenario that only checks the stack answers, the run command. Record `cmd_run` (and `cmd_up` when the stack needs one) in settings. The harness is committed with this change's scenarios.

## Protocol

Steps 1–4a and 6 run once **per suite** that has rows in the plan's `## E2E scenarios` (its Suite column; a single-suite setting takes every row). The report (step 5) is one file over all of them.

### 1. Settings and branch

- Resolve the suite's `repo` and `path`. The repo must be a git repo; else stop and ask.
- The repo must be on the change's branch, worked in its checkout ([`../_shared/worktrees.md`](../_shared/worktrees.md)): with `worktrees:` listing it, the worktree already is — never switch; otherwise, if `change.md` `branches:` lists it, switch to it (stop and ask if it is missing locally); if not, create the same-named branch from the repo's fresh default branch and add it to `branches:` — with `worktrees: true` as a new worktree, set up and added to `worktrees:` (commit that in the docs repo with step 6). `branch_strategy: current` → use the current branch and record it.
- Unrelated dirty files in that repo are not touched; work only in the files this skill creates or edits.
- `cmd_up` / `cmd_run` empty → detect from the repo (`Makefile` targets, `package.json` scripts, the runner's own command, the README), confirm in one question, write them back to settings.

### 2. Write the scenarios

- One scenario per e2e row, in the suite's format and folder layout, tagged or named so the change and its AC are findable (the suite's own convention for tags; otherwise the AC id in the scenario name).
- **Reuse existing steps.** A new step definition only when no existing one fits; it follows the closest existing step file.
- Data setup and cleanup follow the suite's convention; every scenario leaves the stack as it found it.
- Business wording: the Given / When / Then text from the test plan, not raw HTTP statuses or SQL. Technical detail lives in the step definitions.

### 3. Bring the stack up

Record what already runs, then run `cmd_up` — [`../_shared/local-stack.md`](../_shared/local-stack.md) steps 1–2 — (or the repo's documented way) against the **local** stack built from the change's checkouts of every repo of `branches:` (its worktrees when `change.md` has `worktrees:`; `cd <checkout> && <cmd>`). Only one local stack runs at a time when worktrees share ports — say so if another change's stack is up. Never run against a shared environment unless the user names it. Stack does not come up → report what failed and ask: fix the stack and retry / run it elsewhere (the user runs `cmd_run` and pastes the result) / skip with a reason (→ `SKIPPED`).

### 4. Run and classify

Run `cmd_run` with the new scenarios, then once more with the existing scenarios of the same area (regression). For every red scenario decide, with evidence (the failing step, the response or screen, the log line):

| Class | What it means | What to do |
|---|---|---|
| **test mistake** | wrong selector, step, data setup or expectation that misreads the AC | fix the scenario or step here and re-run |
| **environment** | the stack or a dependency flaked | re-run once; still red → report it, ask: retry later / skip with a reason |
| **product bug** | the code does not do what the AC says | do not touch the scenario. Add a fix task to `tasks.json` (below) |
| **existing scenario broke** | the change broke behaviour another scenario guards | product bug in this change, unless the old scenario asserts behaviour the PRD deliberately replaced — then ask, and update it only on the user's word |

**Fix task.** Append to `<change>/tasks/tasks.json` and `tasks/tracker.md` one task per product bug: `id: E1, E2, …`, `title` (imperative — what the code must do), `project` (where the first wrong output came from), `layer`, `deps: []`, `acs` (the AC the scenario asserts), `dod` («e2e scenario `<name>` passes» plus the lower-level test `implement-tasks` writes first), `files_hint` (from the evidence). `implement-tasks` runs it like any task — test-first at unit or integration level.

### 4a. Bring the stack down

When the run is over — green, red or skipped after the stack came up — stop what step 3 started,
per [`../_shared/local-stack.md`](../_shared/local-stack.md) step 3: `cmd_down` when nothing of the
stack ran before, else only the services this run started. A stack that was running before stays
running.

### 5. Report

Write `<change>/_review/e2e-<YYYY-MM-DD>.md`:

- `Verdict: GREEN` (every e2e row passes in every suite and no existing scenario of the area broke) · `FAIL` (at least one product bug — the fix tasks listed) · `SKIPPED — <reason>` (only on the user's choice in step 3 or 4). One suite `SKIPPED` and the others green → `GREEN (partial: skipped <suite> — <reason>)`, which the gates accept like `SKIPPED`.
- A table per suite: scenario → AC → file in the suite → result → class of the failure, if any.
- The stack it ran on, what it started and stopped (or left running because it ran before), the commands run, the existing scenarios re-run, anything not run and why.

### 6. Commit

- In each suite's repo, on the change's branch: `test(<change-slug>): e2e scenarios` with the trailers `SDLC-Change: <id>` and one `SDLC-AC: <AC>` per AC covered. Never push — `ship-feature` opens the PR for this repo together with the others.
- In the docs repo: the report, any fix tasks and the `branches:` entry — `docs(<id>): e2e report`.
- Settings written in this run (`e2e:`, `cmd_up`, `cmd_down`, `cmd_run`) are local (`.claude/*.local.md` is git-ignored) — say what was written.

### 7. Handoff

**Emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) — *What I did* (the verdict, scenarios written per AC, new steps, the fix tasks if any) + *Review* (the scenario and step files in the suite, `_review/e2e-<date>.md`, `tasks/tasks.json` when tasks were added) + *Run next*:

- `GREEN` or `SKIPPED` → `/ai-sdd:sync <id>`.
- `FAIL` → `/ai-sdd:implement-tasks <id>` (runs the E-tasks), then `/ai-sdd:review-feature <id>` on the changed diff, then `/ai-sdd:e2e <id>` again.

Then the next / `/clear` / other question (handoff §Continue) for that command.

## Definition of Done

- Every e2e row of the test plan has a scenario in the suite it names, or the report says why not (`SKIPPED` with the user's reason).
- The scenarios ran on a local stack built from the change's branches; existing scenarios of the area re-ran.
- Every service this run started is stopped and removed (data kept); a stack that ran before is still running.
- No scenario was weakened, deleted or tagged to skip to get green; every red one is classified with evidence.
- Every product bug is a fix task in `tasks.json`; the verdict is `FAIL` while one is open.
- `_review/e2e-<date>.md` exists with an explicit verdict; commits in each suite's repo and the docs repo, nothing pushed.

## Anti-patterns

- **Leaving the stack up after the run.** Containers pile up across changes; stop what you started (step 4a). Never `down -v`.

- **Writing e2e scenarios inside `implement-tasks`** or before the code exists — they belong to this stage.
- **Weakening a scenario** — loosening an expectation, adding a skip tag, retrying until green — to hide a product bug.
- **Fixing production code here.** The fix goes through a task, test-first, and back through review.
- **Running against a shared environment** nobody named.
- **Inventing scenarios** the test plan does not list. A gap in the plan → say so; the plan is updated by `plan-tests`.
- **Running one suite and calling the change covered** when the plan names rows for another — every suite with rows runs, or the report names the one skipped and why.
- **A new step for every scenario** when existing steps already say it.

## Example invocation

> **User:** `/ai-sdd:e2e 2026-11-05-bug-discount-not-applied`
> **Skill:** review PASS ✓; `e2e: { repo: e2e-tests, path: features }`. Test plan: 1 e2e row — «after a plan change the new discount applies» (AC-07, chain web → api → payments). Branch `PROJ-412-discount-not-applied` created in `e2e-tests`, added to `branches:`. Scenario `features/billing/plan_change_discount.feature`, steps reused (`a customer on plan`, `changes the plan to`), one new step `the invoice shows discount`. `make up` → stack up; `make e2e FILES=…` → green; 6 existing billing scenarios re-run → green. Report `_review/e2e-2026-11-07.md` — `Verdict: GREEN`. Commits `test(discount-not-applied): e2e scenarios` (e2e-tests) and `docs(2026-11-05-bug-discount-not-applied): e2e report` → next: `/ai-sdd:sync 2026-11-05-bug-discount-not-applied`.
