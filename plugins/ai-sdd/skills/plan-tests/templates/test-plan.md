<!-- Template for `plan-tests`. -->
<!-- M+: write to docs/changes/<id>/test-plan.md (this whole file). -->
<!-- XS/S: paste only the "## AC coverage" + "## Edge cases / error paths" blocks inline into -->
<!--       PRD.md under a `## Test plan` heading — no frontmatter, no separate file. -->
<!-- The plan is written BEFORE tests exist; `implement-tasks` reads the AC→test map and writes -->
<!-- the red tests against it. Stay STACK-AGNOSTIC: name test LEVELS, never a runner / broker / -->
<!-- load tool. The real commands are detected by `implement-tasks` against the repo, not fixed here. -->

---
status: Draft
owner: "<QA owner>"
reviewers: ["<implementing engineer>", "<Tech Lead>"]
updated_at: "<YYYY-MM-DD>"
feature_size: "<XS|S|M|L|XL>"
---

# Test plan — <feature>

<!-- One-line restatement of what this feature must do, so the coverage below has a frame. -->

## Levels

<!-- The only allowed levels — generic, no tool names. Drop a row that doesn't apply to this -->
<!-- feature; mark it <!-- N/A: reason -->  rather than padding it. `implement-tasks` picks the actual -->
<!-- runner/tool for each level from what the repo already uses. -->
<!-- The Component / Visual-regression / E2E-through-UI rows apply ONLY when sad.md frontmatter -->
<!-- target_surfaces declares a UI surface (web-frontend / mobile-app / desktop-app) — the -->
<!-- "testing trophy" vocabulary (_shared/surfaces.md). Drop them for a backend-only feature. -->

| Level | Scope | Strategy (generic — no tool names) |
|---|---|---|
| Unit | Pure logic: a rule, a calculation, a validator — no I/O. | In-memory, no external dependency. |
| Integration | The module against a real dependency it owns (store / cache / queue). | An ephemeral real dependency (e.g. a throwaway container) spun up per suite. |
| Contract | A boundary between two participants — an API shape or event schema both sides agree on. | Validate the real shape against the agreed contract; no hand-rolled stubs. |
| E2E *(only when `e2e:` is set)* | One full flow end to end (one per critical user story). | Written by `/ai-sdd:e2e` after review, in the configured suite, from the scenario text below. |
| Load | NFR validation — only when an NFR carries a number. | The load tool already in your repo, or a load-testing tool appropriate for the stack. |
| Component *(UI surface only)* | A UI component exercised in isolation — props/state → rendered output + interactions. | Render in a component harness; assert output + behaviour, no full app boot. |
| Visual-regression *(web UI only)* | The rendered UI diffed against an approved baseline image. | Snapshot the render; fail on an unintended visual diff; update the baseline deliberately. |
| E2E-through-UI *(UI surface, `e2e:` set)* | A user-story flow driven through the real UI, not just the API. | Written by `/ai-sdd:e2e` after review, driven through the rendered UI. |

## AC coverage

<!-- THE CORE OF THIS PLAN: every acceptance criterion in PRD.md §5 → at least one test row. -->
<!-- One AC may fan out to several rows (a unit test for the rule + an e2e test for the flow). -->
<!-- Zero uncovered ACs allowed. Name the test from the AC's intent, not a framework convention. -->
<!-- Expected outcome in plain words — NO status numbers, NO error-code strings, NO SQL. -->
<!-- Project: where the test lives (a key of `projects:` in settings). An AC whose flow crosses -->
<!-- several projects gets a row in EACH (e.g. the service and every client that shows the result). -->
<!-- Each (AC, Project) pair needs a task in that project in tasks.json — step 4c adds it. -->
<!-- e2e levels are listed here for the map, but are written per suite in «E2E scenarios» below. -->

| AC (PRD.md §5) | Test name (intent-based) | Project | Level | Expected outcome |
|---|---|---|---|---|
| AC-01 <happy path> | <e.g. request within limit is served> | <api> | unit | <served normally> |
| AC-01 <happy path> | <e.g. the screen shows the served result> | <web> | component | <result shown> |
| AC-02 <error path> | <e.g. request over limit is rejected> | <api> | unit + e2e | <rejected, caller told the limit was hit> |
| AC-03 <authorization> | <e.g. caller without rights is refused> | <api> | integration | <refused, action not performed> |
| AC-04 <domain invariant> | <e.g. invariant holds after the operation> | <api> | integration | <invariant still true> |

<!-- A project the flow crosses but left without a row for an AC, or a row left without a task: -->
<!-- - AC-0N / <project>: <reason> -->

## E2E scenarios

<!-- Only when `e2e:` is set in .claude/ai-sdd.local.md; with `e2e: off` drop this section. -->
<!-- One row per e2e / e2e-through-UI row above. The text is fixed NOW (before code); -->
<!-- /ai-sdd:e2e turns it into a runnable scenario after review-feature. Business words only. -->
<!-- Bug: only when the bug crosses projects; the first scenario reproduces it. -->
<!-- Suite: the `name` of the e2e suite in settings (`e2e` when only one is set). With several suites, -->
<!-- one row per suite that covers the flow; a suite left out gets a line below with the reason. -->

| Scenario | AC | Given / When / Then | Projects the flow crosses | Suite |
|---|---|---|---|---|
| <e.g. over-limit request is rejected end to end> | AC-02 | Given <state> · When <action> · Then <business outcome> | <web → api> | <api> |

## Edge cases / error paths

<!-- Each error / authorization AC gets its OWN dedicated row — never folded into a happy path. -->
<!-- Add the boundary & failure cases the PRD implies. Outcome named in plain words. -->

- <missing required identifier> → expected: <named outcome>
- <malformed input> → expected: <named outcome>
- <dependency unavailable> → expected: <the PRD's fallback behaviour, e.g. fail-open / fail-closed>

## Test data

<!-- How test data is built and torn down. Seed = factories/fixtures for the entity shape -->
<!-- (read data-model.md if present). Cleanup boundary matters: no cleanup → flaky suite → CI block. -->

- Seed strategy: <factories / fixtures matching data-model.md entities>.
- Integration dependency: an ephemeral real dependency (throwaway container), NOT a mocked store.
- Cleanup boundary: <per-test | per-suite> — reset state so runs are independent.

## NFR validation (load)

<!-- One scenario per NUMERIC NFR from PRD.md §6. If no NFR carries a number → N/A, do NOT invent one. -->
<!-- Tool stays generic: the load tool already in your repo, or one appropriate for the stack. -->

- <NFR: p95 latency ≤ N ms> → scenario: <target rate> for <duration>, assert <metric> ≤ <threshold>.
- <NFR: throughput ≥ N req/s> → scenario: sustain <rate> for <duration>, assert no error-rate regression.

<!-- If PRD.md §6 has no numeric NFR: -->
<!-- N/A: no numeric NFR to load-test. -->

## CI placement

<!-- Advice, not pipeline config — `implement-tasks` and the repo's CI own the real wiring. -->

- On every PR: <unit, contract — the fast suites>.
- On schedule / pre-release: <e2e, load — the heavier suites>. The e2e suite's own CI decides; this plan only names the scenarios.
