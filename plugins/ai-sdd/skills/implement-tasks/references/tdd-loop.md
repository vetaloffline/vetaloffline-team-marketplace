# TDD loop — the per-task cycle (step 8)

Every task runs `SELECT → RED → GREEN → REFACTOR → GATE → COMMIT` — RED in `ai-sdd:test-author`, GREEN in `ai-sdd:implementer`, REFACTOR in the isolated `ai-sdd:refactor`, GATE + COMMIT on the engine. This is the same cycle whether the runner is the sequential agent, a team, or a Workflow stage. The RED step is the load-bearing one — skip its discipline and the whole method collapses into "write code, write a test that happens to pass".

## SELECT

Pick the next task whose `deps` are all `committed` (or `done`). In sequential mode that's the topo order; in parallel modes the orchestrator hands it out. Read the task body + its `acs` from `<change>/PRD.md §5` + the `test-plan.md` rows of its `acs` in its own project (the Project column — [`./inputs.md`](./inputs.md) §Context the agents read directly). Know, before writing anything, what observable outcome the test will assert. The agents work in the change's checkout of the task's owning repo (or the agent's per-agent worktree) with that repo's resolved commands; their prompt names both directories as absolute paths — see [`./inputs.md`](./inputs.md) §Repos and branches and [`../../_shared/agent-roster.md`](../../_shared/agent-roster.md) §Directories.

The selection set comes from `<change>/tasks/tasks.json` (loaded once in step 1) — honour the `deps` DAG and the serialization lanes (`layer: migration` serialized in ordinal order; overlapping `files_hint` → same lane; `layer: ui` parallelizes unless its `files_hint` overlaps). When a task's commit is on the change's branch, set it to `committed (<sha>)` in `docs/changes/<id>/tasks/tracker.md` (§COMMIT).

### Migration tasks promote first

A `layer: migration` task does its promotion **before** RED: copy each staged `<change>/migrations/[<project>/]<NN>_*` migration — a `.up.sql` / `.down.sql` pair, or a file in the project's format per `.claude/rules/migrations.md` (in ascending ordinal order) — into the live migrations tree of the owning repo's checkout, re-stamping the number/timestamp at promote-time per the repo's convention so the live sequence stays correct (verbatim body — never rewritten). Then the task's RED→GREEN proves «the promoted migration applies and reverts cleanly» against the ephemeral DB. Full rules → [`./inputs.md`](./inputs.md). A migration task with no staged file is a `break-tasks`/`generate-data-model` mismatch — surface it, never invent SQL.

## RED — write the failing test first

1. Write the test(s) for this task's `acs` **before any production code**. Put them where the repo keeps tests for that layer (detected, not assumed).
2. Run the unit command. Capture the output.
3. **Classify the first run** — this is mandatory and must be stated aloud:

   | Class | What it looks like | Action |
   |---|---|---|
   | **GOOD red** | test compiles, runs, fails on an assertion or «not implemented» | proceed to GREEN |
   | **BAD red** | the test itself won't compile / import-errors / references a symbol that the test got wrong | the test is broken, not the code — **fix the test**, re-run, re-classify |
   | **false-pass** | green on the very first run, before any production code | the test is too weak (asserts nothing real) — **strengthen it** until it's GOOD red |
   | **NON-red** | skipped because its dependency is unavailable (e.g. Docker absent for an integration test) | not a pass and not a fail — record NON-red, governed by `require_integration` |

4. **Quote the failing line** (the assertion + expected-vs-actual, or the «undefined: X» line) before writing any production code. This is the proof that the test exercises the right thing.

A task with only a NON-red integration test and no unit coverage cannot be driven by TDD locally — write the unit-level RED too, and let the integration RED land in CI (the proving-run pattern).

## GREEN — minimal code to pass

Write the **least** code that turns the quoted failing assertion green. No speculative generality, no unrelated edits, nothing outside the task's `files_hint`. Re-run the unit command; confirm the previously-quoted failure is now green and nothing else broke.

**One change at a time.** Several places could be at fault (a bug fix, an unexpected failure) → change the one the evidence points to first, re-run the failing test, and stop at green; the other suspects are reported in the handover, not edited. A change that leaves it red is reverted before the next place is tried — changes are never stacked, and each attempt counts towards [`escalation.md`](./escalation.md). A `sleep`, a longer timeout or a retry that hides a race is not green.

## AC gaps — between RED/GREEN and GATE

RED or GREEN may meet a case whose business outcome no AC decides (empty or boundary input, a duplicate, a missing related object, a failing dependency, two actors at once). The agent does not choose the outcome: it finishes its own AC and lists the case under `AC_GAP:` in its handover. Before GATE the engine asks the user one question per gap; «Add AC» writes the AC (PRD §5, the test plan, the task's `acs`, a docs commit) and the task runs RED → GREEN once more for that AC. Full rules → [`../../_shared/ac-gap.md`](../../_shared/ac-gap.md).

## REFACTOR — clean while staying green

Delegated to the isolated `ai-sdd:refactor` agent (GREEN is `ai-sdd:implementer`'s). Tidy names, extract helpers, remove duplication — re-running the unit command after each change. If a refactor goes red and isn't trivially fixable, **revert it**; the task's job is the GREEN, not the cleanup. No new behaviour, never touch a test.

## Existing behaviour — a task with `existing: true`

`review-feature` adds such a task when the user marks a finding «By design»: the code already does
what the task's `acs` say, and the task only pins it with a test. Its cycle is
`SELECT → PIN → GATE → COMMIT` — no GREEN, no REFACTOR, no production code.

**PIN** runs in `ai-sdd:test-author` with `Existing: true` in its prompt. It writes the test(s) for
the `acs` and runs them; the first run is classified differently:

| Class | What it looks like | Action |
|---|---|---|
| **GOOD green** | the test passes, **and** it fails when its expected outcome is flipped (the agent changes the expected value in the test, runs it, sees the assertion fail, restores it) | proceed to GATE |
| **weak green** | passes, but still passes with the expectation flipped — it asserts nothing real | strengthen the test, re-classify |
| **red** | fails on the assertion — the code does **not** do what the AC says | stop the task; the «By design» claim was wrong → ask the user: make it a normal task (drop `existing`, GREEN follows) or change the AC (a PRD change with its owner) |
| **BAD / NON-red** | as in RED above | as in RED above |

The agent quotes the flipped run's failing line as the proof. Commit type `test`, the same trailers.

## GATE — the task isn't done until this is clean

Run, per the detected commands + settings:

- **unit** — must be green.
- **integration** — green if available; NON-red recorded if Docker is absent under `require_integration: auto`; BLOCK was already enforced for `always`.
- **lint** (if `gate_lint` and a linter resolved) — clean.
- **vet/typecheck** (if `gate_vet` and a command resolved) — clean.

The gate runs in the change's checkout of the task's owning repo (`cd <checkout> && <command>`) with that repo's commands; it must be clean.

### The task's DoD — checked by the means it needs

The commands above are the floor, not the finish. The task is done when its `dod` holds, checked
with evidence by whatever means that DoD needs:

- **The gate already proves it** — the DoD is «these tests pass», «the migration applies and
  reverts» (proved in RED → GREEN) → nothing more to check.
- **It names an outcome the tests do not show** — how a page looks or behaves, a generated file,
  image or video, a running service's answer, a number from a load run, a design matched → a
  **DoD check**: an `ai-sdd:reviewer` with `DoD check: <task id>` in its prompt, never the agent
  that wrote the code. It gets the task, its `dod`, its `acs` and the checkout; it chooses how to
  see the result — run the app, open it in a browser, open the produced file, play the video, call
  the service, whatever tools the session has — and returns `DOD_MET`, `DOD_NOT_MET` or
  `DOD_CANNOT_CHECK` with what it ran and what it saw.

`DOD_NOT_MET` → the task is not done: back to `ai-sdd:implementer` with the finding, like a red gate
(then [`escalation.md`](./escalation.md)). `DOD_CANNOT_CHECK` (no browser, no access, nothing to run
it on) → ask the user: check it yourself and tell me / give me the access / accept it unchecked with
a reason (written into `tasks/tracker.md`). Never commit a task as done on an unchecked DoD.

Any hard-gate failure (unit red, or integration red when it ran, or lint/vet errors, or `DOD_NOT_MET`) → the task is not done. Fix, or escalate (see [`escalation.md`](./escalation.md)).

## COMMIT — task-scoped, traceable

When `auto_commit: per_task`, commit only this task's files with a message like:

```
<type>(<change-slug>): <task title>

<one-line what + why>

SDLC-Change: <id>
SDLC-Task: T3
SDLC-AC: AC-02
SDLC-AC: AC-04
```

`<change-slug>` in the subject is the change's slug (the id without its date and type). One `SDLC-AC` trailer per AC the task satisfied; `SDLC-Change` + `SDLC-Task` tie the commit to `docs/changes/<id>/tasks/tasks.json` — `ship-feature` and `check-pr` find the change's commits in every repo by them (and by the branch range). Then — and only once the commit is on the change's branch (in parallel modes: after the lead brought it into the change's checkout) — set the task to `committed (<sha>)` in `tasks/tracker.md`, the SHA as it is on that branch. Never write the tracker before the code: a run cut off between the two would skip a task whose code is not there. `done (<PR link>)` is written by `ship-feature` when it opens the pull request that carries the task. (`per_phase` batches a phase's tasks into one commit; `off` leaves committing to the user but still updates the tracker.)

**Owning repo.** The commit happens in the task's project repo, in the change's checkout of it — `git -C <checkout> add <this task's files>` + `git -C <checkout> commit` — on the change's branch, never in the docs repo unless the project *is* the docs repo (single repo). `per_phase`: one commit per repo per phase, same trailers. The `tracker.md` update stays in the docs repo → [`./inputs.md`](./inputs.md) §Repos and branches.

In parallel modes the **lead serializes commits in dependency order** even though the work happened concurrently — the history stays linear and bisectable.
