---
name: plan-tests
model: inherit
effort: medium
agents: []
description: >
  Use to turn a feature's acceptance criteria into a test plan before any test is written — a
  table that maps every PRD.md §5 acceptance criterion to at least one test in every project its
  flow crosses (adding a tests task where that project has none), names the test levels (unit /
  integration / e2e / contract / load) without binding to a language or framework, and fixes the integration and data strategy. Triggers on "plan tests for {id}",
  "test plan for {id}", "how do we test {id}", "test strategy for {id}",
  "/ai-sdd:plan-tests {id}", "план тестів для {id}", "як тестувати {id}", "тест-план".
  Output: docs/changes/{id}/test-plan.md (separate file for M+), or inline in PRD.md for
  XS/S per the size matrix. Hard-refuse if PRD.md is missing → run `/ai-sdd:write-prd {id}` first.
triggers:
  - /ai-sdd:plan-tests
stage: "15"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: plan-tests

Turns an already-specified feature into a **test plan**: a table that ties every acceptance criterion in `PRD.md §5` to at least one named test, the levels those tests live at (unit / integration / e2e / contract / load), the integration strategy (a real dependency, spun up throwaway), and the test-data + cleanup approach. The plan is written *before* a single test exists — the next stage, `implement-tasks`, reads this map and writes the red tests against it, not "however it seems". This file is the spine; the output scaffold lives in `templates/test-plan.md`.

This skill keeps only its own machinery. Question phrasing is **shared** → [`../_shared/ask-style.md`](../_shared/ask-style.md). Depth (inline in the PRD vs a separate file) follows the **size matrix** → [`../_shared/size-matrix.md`](../_shared/size-matrix.md). It names test *levels*, never test *tools* — the concrete commands are detected by `implement-tasks` against the repo, not hard-coded here.

**«Not now».** When the user puts off something this skill raised, it goes to `<change>/_todo/` and the skill carries on → [`../_shared/todo.md`](../_shared/todo.md).

## Owner

QA + the engineer who will implement the feature (co-authors). QA drives the level breakdown and the edge/error cases; the implementing engineer confirms each acceptance criterion has a reachable test and that the integration strategy fits the repo. The Tech Lead signs off that no acceptance criterion is left uncovered.

## Inputs

- `<id>` — the change, resolved per [`../_shared/docs-layout.md`](../_shared/docs-layout.md). `<change>` = `docs/changes/<id>/` — or the same path in the change's **docs worktree** when it has one: look there first (`git -C <docs repo> worktree list`; [`worktrees.md`](../_shared/worktrees.md) §Finding the change).
- **Gate (hard-refuse if missing):** `docs/changes/<id>/PRD.md`. Its §5 acceptance criteria are the entire reason this plan exists — each one must map to a test. If `PRD.md` is absent → STOP and point: feature → «run `/ai-sdd:write-prd <id>` first», bug → «run `/ai-sdd:fix <id>` first» — the test plan maps its acceptance criteria to tests.
- **Bug:** the bug PRD's AC carry a *before* and an *after*. The plan's first row is the **reproduction test** — it encodes the *before* (fails today for the reported reason) and turns green with the fix; then one row per changed AC.
- For every existing `touches:` feature: its `docs/system/…/spec.md` — AC the change does not replace still have to hold; list the existing tests that guard them as **regression** rows (no new test unless none exists).
- (Optional) `docs/changes/<id>/data-model.md` — the entity shapes tell you what test data to build and what to seed/clean per suite. Read it if present.
- (Optional) `docs/changes/<id>/sad.md` §6 sequence diagrams — each drawn flow is an e2e candidate; each cross-participant boundary is a contract-test candidate.
- (Optional) `docs/changes/<id>/.size` — depth hint. Absent → default to M (separate `test-plan.md` file).
- `<change>/tasks/tasks.json` (from `break-tasks`, which runs before this skill) — which project each task runs in and which `acs` it covers; with `projects:` in settings it tells which projects an AC's flow crosses. Absent → the projects come from `touches:` and the PRD, and step 4c only reports the rows that will need a task.
- `e2e:` in `.claude/ai-sdd.local.md` — whether the project has an end-to-end suite (→ [`../e2e/SKILL.md`](../e2e/SKILL.md) §The `e2e:` setting): set (one suite or a list of suites, each with the `levels` and `projects` it covers) → e2e rows are planned here, each naming its suite, and written by `/ai-sdd:e2e` after review; `off` → no e2e levels at all; absent → step 3b asks once.

## Protocol

1. **Gate.** `test -f docs/changes/<id>/PRD.md` → fail = refuse with the pointer above. Then read §5 (acceptance criteria — the rows of the coverage table; bug: AC before→after) and, for a feature, §6 (NFRs — which drive load tests); for a bug, §6 Regression guard (existing AC → regression rows). Read `data-model.md` / `sad.md` §6 if present.
2. **Pick the output target.** Per the size matrix: **XS/S → write the plan inline in `PRD.md`** as a short `## Test plan` section (a coverage table is enough — no separate file); **M+ → a separate `docs/changes/<id>/test-plan.md`** from the template. Confirm the target with one `AskUserQuestion` (phrasing per [`../_shared/ask-style.md`](../_shared/ask-style.md)) when `.size` is absent.
3. **Map levels — generic only.** Name test levels from a fixed vocabulary, never a tool or language: **unit** (pure logic — a rule, a calculation, a validator, no I/O), **integration** (the module against a real dependency it owns — DB, cache, queue), **e2e** (a full flow end to end, one per critical user story), **contract** (a boundary between two participants — an API shape or an event schema agreed by both sides), **load** (only when an NFR carries a number — throughput, p95 latency). **When `sad.md` frontmatter `target_surfaces` declares a UI surface** (`web-frontend` / `mobile-app` / `desktop-app`), add the frontend tiers — **component** (a UI component exercised in isolation), **visual-regression** (web — the rendered UI diffed against a baseline), **e2e-through-UI** (the flow driven through the real UI, not just the API). These are the **"testing trophy"**, the dominant frontend testing vocabulary (web.dev / Kent C. Dodds) — a vocabulary, not a mandate (→ [`../_shared/surfaces.md`](../_shared/surfaces.md)). Do not write tool names — `implement-tasks` detects what the repo already uses. **The e2e and e2e-through-UI levels exist only when `e2e:` is set** — rows at level e2e / e2e-through-UI are written by `/ai-sdd:e2e` after `review-feature`, never test-first (they are heavy and need the whole flow to exist). With `e2e: off` an AC that would want a full flow gets integration + contract rows instead.
3b. **E2E decision (only when `e2e:` is absent).** The plan is the first place that needs it, so ask here, once per workspace, exactly as [`../e2e/SKILL.md`](../e2e/SKILL.md) §Where the suite lives steps 1–3: look for an existing suite (folders and repos with end-to-end scenarios), one `AskUserQuestion` — use a found one / create a new folder (proposed path) / no e2e tests — and write the answer back to settings (`e2e: { repo, path }` or `e2e: off`). A new folder is only recorded here; `/ai-sdd:e2e` creates its harness when it writes the first scenario.
4. **Core mapping (the contract of this skill) — user chooses the level per AC.** Build the AC→test table: **every acceptance criterion in §5 maps to ≥1 test.** For each AC, **propose a default level** from a heuristic (pure logic/rule/validator → unit; behaviour against a real dependency the module owns → integration; a full user-story flow → e2e; a cross-participant API/event shape → contract; and — when a UI surface is declared — a UI piece → component, a user-facing flow → e2e-through-UI), then **confirm the level(s) with the user** via one `AskUserQuestion` (multiSelect — an AC may fan out to several levels, e.g. unit for the rule + e2e for the flow), phrased per [`../_shared/ask-style.md`](../_shared/ask-style.md). The user's choice is authoritative and is recorded in the table's Level column; `implement-tasks` reads it to write the test at the right level (it does not re-decide). A criterion with zero tests is the cardinal anti-pattern. Name each test descriptively from the criterion's intent (e.g. `over-quota request is rejected`), not from any framework convention. **One row per project.** Every row that is not e2e names the **Project** its test lives in (a key of `projects:`; with none set, the single project). An AC whose flow crosses several projects — the projects of the tasks whose `acs` hold it, the `Feature:` lines of PRD §5, the sad §6 flows, a bug's §3 Chain — gets a row in **each** of them, at the level that project tests that kind of behaviour (a service: unit / integration / contract; a UI client: component, or a screen tested in isolation), proposed per project and confirmed in the same level question. A project the user leaves out of an AC is written under the table with the reason. e2e rows have no Project — they go to a suite (4b).
4b. **E2E scenarios (only when `e2e:` is set).** Every row at level e2e / e2e-through-UI also goes into the plan's `## E2E scenarios` table with the full scenario text — Given / When / Then in business words, taken from the AC — the projects the flow crosses, and the suite it goes to. With a list of suites, propose a row in **every** suite whose `levels` hold the row's level and whose `projects` include a project the flow crosses — an API suite and a UI suite both, when both cover it — and confirm in the same level question; a suite the user leaves out of an AC is written under the table with the reason. This is the test-first part of e2e: *what* is checked is fixed now, before the code; `/ai-sdd:e2e` turns the text into a runnable scenario after review. **Bug:** an e2e row only when the bug PRD's §3 Chain crosses more than one project — then the first scenario reproduces the bug (AC «before» → the expected «after»); a bug inside one project is covered by the reproduction test alone.
4c. **Every row has a task in its project.** For each row that is not e2e, find a task in `tasks.json` whose `project` is the row's Project and whose `acs` hold the row's AC. Missing pairs → one question for all of them: add a `tests`-layer task per pair (next free `T` id, `project` = the row's Project, `acs` = the AC, `deps` = the tasks that build the behaviour it tests, `files_hint` = that project's test folder, DoD «the test-plan rows for <AC> in <project> pass») / leave the row without a task — with the reason, written under the table. Added tasks go into `tasks.json`, `tasks/<task>.md`, `tasks/tracker.md` and the `_epic.md` DAG, and are committed with the plan. Without them `implement-tasks` builds only the projects `break-tasks` named, and the row stays unwritten.
5. **Edge cases & error paths.** Every error/authorization acceptance criterion gets its own dedicated test row — never folded into the happy path. List the boundary and failure cases the PRD implies (missing identifier, malformed input, dependency unavailable → the PRD's fallback behaviour) as explicit rows with their expected outcome named in plain words (no status numbers, no error-code strings).
6. **Integration strategy — real, ephemeral dependency.** For integration tests, the default is **an ephemeral real dependency** (e.g. a throwaway container) spun up for the suite and torn down after. Mocking the datastore is an anti-pattern — a passing mock is not a passing production. State the seed strategy (factories/fixtures for the data shape) and the cleanup boundary (per-test vs per-suite); without cleanup the suite goes flaky and blocks CI.
7. **NFR → load (feature PRD only — a bug PRD's §6 is the regression guard, whose rows become regression tests, not load).** For each §6 NFR that carries a number, write one concrete load scenario (target rate, duration, the metric and its threshold) and name the tool generically: **the load tool already in your repo, or e.g. a load-testing tool**. If no NFR carries a number, mark the load section `<!-- N/A: no numeric NFR -->` — do not invent a load test.
8. **CI placement.** Note which suites run where: fast suites (unit, contract) on every PR; the heavier ones (e2e, load) on a schedule or pre-release. The split is advice, not a pipeline config — `implement-tasks` and the repo's CI own the actual wiring.
9. **Socratic walk + write + commit.** Walk the coverage table and the strategy choices with the 4-state actions from [`../_shared/socratic-loop.md`](../_shared/socratic-loop.md) (Accept / Fix / Save-as-OQ / Drop); on Fix, regenerate that one row (one round, second answer final). Maintain a short edits-log. On pass, write the plan to its target (separate file for M+, inline `## Test plan` for XS/S) and propose commit `docs(<id>): test plan` on the change's docs branch. Then **emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) — *What I did* + *Review* (`test-plan.md`, or `PRD.md` `## Test plan` for XS/S) + *Run next* (`/ai-sdd:implement-tasks <id>`, which consumes this map to write the red tests), then the next / `/clear` / other question (handoff §Continue).

## Definition of Done

- The plan exists at its size-correct target: a separate `docs/changes/<id>/test-plan.md` for M+, or an inline `## Test plan` section in `PRD.md` for XS/S.
- **Every acceptance criterion in PRD.md §5 maps to ≥1 named test** — zero uncovered criteria.
- Each error / authorization criterion has its own dedicated test row, not folded into a happy path.
- Every row that is not e2e names its Project; every project an AC's flow crosses has a row for that AC or a written reason; every such row has a task in its project in `tasks.json` (step 4c) or a written reason.
- Test levels are generic (unit / integration / e2e / contract / load; + component / visual-regression / e2e-through-UI when a UI surface is declared in `target_surfaces`) — **no test-runner, broker, visual-regression, or load-tool name is hard-coded**.
- Integration tests use an ephemeral real dependency (throwaway container), with the seed and cleanup boundary stated; no mocked datastore.
- Every numeric §6 NFR has a load scenario (rate + duration + metric + threshold), or the load section is explicitly `<!-- N/A -->`.
- `e2e:` is decided (set or `off`) in settings; with it set, every e2e / e2e-through-UI row has its Given / When / Then text and its suite in `## E2E scenarios`, and every suite that covers a flow the change touches has its rows or a written reason for none; with `off`, no row uses an e2e level.

## Anti-patterns

- **An acceptance criterion with no test.** The whole point of the map is that §5 is verifiable; an uncovered criterion means it isn't.
- **Naming a concrete tool or language** — a specific runner, broker, or load tool. Use generic tier names; `implement-tasks` detects the real commands from the repo.
- **Mocking the datastore.** A passing mock is not a passing production — use a throwaway real dependency for integration.
- **e2e without a cleanup boundary.** Leftover state makes the suite flaky and every flaky run blocks CI.
- **"100 % coverage" as the goal.** The target is critical paths + happy + error paths mapped to acceptance criteria, not a line-count number.
- **A wishlist plan** — "would be nice to add". A test plan is a commitment the next stage executes, not a backlog.
- **Inventing a load test with no numeric NFR.** No number → `<!-- N/A -->`, not a fabricated throughput target.
- **Covering an AC in one project only** when its flow crosses several — the service is tested and the client screen that shows the result (or a second client) is not, and nothing flags it because the AC «has a test».
- **A row in a project with no task.** `implement-tasks` runs tasks, not rows: a row whose project has no task covering its AC is never written (step 4c).
- **Planning e2e in one suite only** when the settings list another that covers the same flow — the API suite drops out silently while the UI scenarios look like full coverage.
- **Planning e2e as a test-first task** or leaving an e2e row without its scenario text — `/ai-sdd:e2e` writes it after review from the text fixed here.

## References & template

- [`../_shared/ask-style.md`](../_shared/ask-style.md) — canonical question/option phrasing for steps 2 and 9.
- [`../_shared/size-matrix.md`](../_shared/size-matrix.md) — inline-in-PRD (XS/S) vs separate file (M+) depth.
- [`../_shared/socratic-loop.md`](../_shared/socratic-loop.md) — 4-state machine (Accept / Fix / Save-as-OQ / Drop) + edits-log discipline for the Socratic walk.
- [`../_shared/surfaces.md`](../_shared/surfaces.md) — a declared UI surface adds the component / visual-regression / e2e-through-UI tiers (testing-trophy vocabulary); read from `sad.md` `target_surfaces`.
- [`./templates/test-plan.md`](./templates/test-plan.md) — output scaffold: AC→test mapping table, generic test levels, ephemeral-dependency integration strategy, stack-agnostic load section.
