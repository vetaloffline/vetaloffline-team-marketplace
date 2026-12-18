---
name: break-tasks
description: >
  Use to break a designed feature into atomic, ≤1-day tasks with a dependency graph, a
  per-task Definition of Done, and a machine-readable tasks.json that the implement-tasks engine
  consumes. Triggers on "task breakdown for {id}", "break down tasks for {id}",
  "tasks for {id}", "plan the work for {id}", "sprint plan for {id}", "stage 13 for {id}",
  "/ai-sdd:break-tasks {id}". Reads PRD.md + sad.md + the change's Accepted ADRs (+ data-model + the API contract if present),
  writes docs/changes/{id}/tasks/{_epic,tracker,<task>}.md AND docs/changes/{id}/tasks/tasks.json; every
  task names the project (and so the repo) it runs in. For a bug the first task is the test that reproduces it.
  Tracker export to any issue tracker is optional and tool-neutral. Hard-refuses if PRD.md, or (for a feature) sad.md, is missing, or an ADR listed in sad §9 is missing or not Accepted. Stories LINK to upstream artefacts (PRD AC §, SAD §6, data-model,
  openapi), they do not duplicate them.
triggers:
  - /ai-sdd:break-tasks
  - "task breakdown for"
  - "break down tasks for"
  - "tasks for"
  - "plan the work for"
stage: "13"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: break-tasks (SDLC stage 13)

Task-breakdown generator: atomic tasks ≤1 day, each a separately reviewable change (≤~500 LOC preferred), with a visible dependency graph and a Definition of Done per task. One task = one focused Claude session = one PR. "Build the feature" is not a task — break it down.

Task files **link** to upstream artefacts (`PRD.md §AC-N`, `sad.md §6 UC-N`, `data-model.md`, the API contract api-forge produced, ADR paths in `docs/system/…/adr/`) — they do not duplicate them. Alongside the human-facing markdown, this skill emits **`tasks.json`**, the contract the `implement-tasks` engine reads to build its dependency DAG.

This is the **stage 13 runner** and the keystone that closes the cycle: the markdown is for humans, the `tasks.json` is the machine handoff to `implement-tasks`.

**«Not now».** When the user puts off something this skill raised, it goes to `<change>/_todo/` and the skill carries on → [`../_shared/todo.md`](../_shared/todo.md).

## Owner

Tech Lead.

## When to use

- "task breakdown for <id>", "break down tasks for <feature>", "sprint plan for <feature>", "run stage 13".
- User has PRD + sad.md (+ the ADRs it lists) and is about to start implementation (or create tickets in Jira / Linear / Issues).
- `/ai-sdd:break-tasks <id>` as explicit invocation.
- Skip if the task-breakdown already exists and `implement-tasks` is mid-run.

## Inputs

- `<id>` — the change, resolved per [`../_shared/docs-layout.md`](../_shared/docs-layout.md). `<change>` = `docs/changes/<id>/` — or the same path in the change's **docs worktree** when it has one: look there first (`git -C <docs repo> worktree list`; [`worktrees.md`](../_shared/worktrees.md) §Finding the change).
- **Gate (hard refuse):**
  - **feature:** `<change>/PRD.md` + `<change>/sad.md`, and every ADR listed in sad §9 exists in `docs/system/**/adr/` with `status: Accepted`. Zero ADRs is valid — a §9 `<!-- N/A … -->` means no decision crossed the blast-radius gate. Missing → STOP and point at the producing skill (`write-prd` / `architecture-design` / `decide-adr`).
  - **bug:** `<change>/PRD.md` (from `fix`); `sad.md` and ADRs only if `architecture-design` ran because the fix changes the structure.
- Read directly (not via an index): PRD §5 AC + §6 NFR (bug: §4 cause and fix decision, §5 AC before→after, §6 regression guard), sad §5 module boundaries + §6 runtime + §9 ADR index, each Accepted ADR, and — if present — `data-model.md`, `<change>/migrations/` and the API contract (`<change>/contracts/api-sync-report.md` names where it lives).
- `change.md` `touches:` + `projects:` in settings — which project (and repo) each piece of work belongs to.

## Protocol

1. **Prereq check (hard).** Per the gate above for the change's `type` — `test -f <change>/PRD.md`, `test -f <change>/sad.md`, and every ADR path in sad §9 exists with `status: Accepted` → any miss = refuse with the missing artefact named.
2. **Read upstream directly.** PRD §5 AC + §6 NFR (what to deliver), sad.md §5 module boundaries (task scope) + §6 runtime flows + §9 ADR index, each Accepted ADR (constraints), data-model.md (invariants if DB), the API contract (where api-forge put it). No intermediate index — each task links back to the section it derives from.
3. **Scaffold output.** `mkdir -p <change>/tasks/` → create `tasks/_epic.md` (summary + links + the DAG `flowchart`), `tasks/tracker.md` (status table), one `tasks/<task-slug>.md` per task. Templates → [`./templates/_epic.md`](./templates/_epic.md), [`./templates/tracker.md`](./templates/tracker.md), [`./templates/task.md`](./templates/task.md). **Validate the `_epic.md` `flowchart` per [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md)** (render-parse with `mmdc` if available, else the structural lint; fix before committing).
4. **Identify work-items by layer.** Generic, stack-agnostic layers: `migration` (DB) · `domain` (entities/invariants) · `infra` (repo/persistence) · `app` (service/use-case) · `ports` (handler/API) · `ui` (UI components / screens / view-state — only when a UI surface is declared) · `tests` · `wiring` (composition/DI) · `docs`. **`sad.md` frontmatter `target_surfaces` gates which layers appear** (a bug without `sad.md`: take the surface from the bug PRD's §3 Chain and the touched project's `architecture.md` §Frontend — a fix in a UI project gets `ui` tasks) (→ [`../_shared/surfaces.md`](../_shared/surfaces.md)): a `web-frontend` / `mobile-app` / `desktop-app` surface adds `ui` tasks; a backend-only feature emits domain/infra/app/ports (no `ui`); a `cli` feature app/ports; a `worker` domain/infra. Each `ui` task **names the existing components / tokens / styling it reuses** (from `system/services/<project>/architecture.md` §Frontend) — a *new* component is listed only when no existing primitive fits. List 8–20 items by size (see [`../_shared/size-matrix.md`](../_shared/size-matrix.md)). **No task writes end-to-end tests** (levels e2e / e2e-through-UI): `/ai-sdd:e2e` writes them after `review-feature`, in the suite set by `e2e:` in settings. A `tests` task is for unit / integration / contract work that has no production task of its own (a bug's reproduction test, a shared fixture) — and for a test-plan row in a project where no task covers its AC, which `plan-tests` appends itself after this skill (its step 4c).
4b. **Project per task.** Every task belongs to exactly one project from `touches:` (`project:` in the markdown and in `tasks.json`); its `files_hint` paths are relative to that project's repo. Work that spans two repos is two tasks with a `deps` edge — one commit never spans repos.
4c. **Bug: reproduction first.** For `type: bug` the first task (`T1`, `layer: tests`) writes the test that reproduces the bug (Reproduction + AC «before» from the bug PRD) and must fail for the reported reason; every fix task depends on it.
5. **Atomic check.** Each task ≤1 working day. More → split. A change >~500 LOC is a smell that the task is too wide.
6. **Dependency graph.** For each task, `deps: [...]`. Identify parallel branches (e.g. the migration and a pure-domain task can start together). This graph IS the DAG `implement-tasks` will topologically sort into phases.
7. **Per-task DoD.** Each task is checkable — by a test, or by a stated look at the result when tests cannot show it («out/preview.mp4 plays 5 s with no black frames», «the form fits a 375 px screen»): «unit tests for the new validation pass», «migration applies and reverts cleanly», «handler returns the PRD'd outcome for AC-03». No subjective «done when I say so». **API generated from code** (the project's API mode is `annotations` or `generated`, per `api-sync-report.md`): every `ports` task that adds or changes an operation also carries «`<generate command>` output matches the draft in `<change>/contracts/[<project>/]openapi.yaml` for <operations>» — the annotations are written with the handler, and the generated contract is the proof.
8. **AC refs + files hint.** Each task lists the `acs` it satisfies (PRD §5 IDs) and a `files_hint` — the directories/files it will touch. `files_hint` lets `implement-tasks` serialize tasks whose file sets overlap, and `layer: migration` is always serialized (ordered migration sequence); `layer: ui` is **not** auto-serialized — UI tasks parallelize unless their `files_hint` overlaps. A migration task's `files_hint` names the project repo's **live** migrations directory (where `implement-tasks` writes the promoted file); its `staged` field lists the staged files `<change>/migrations/[<project>/]<NN>_*` it promotes.
9. **Estimate + owner.** S/M/L or hours; a named owner (or `<TBD lead>`). Adapt to the team's sizing if any (S = 2h, M = half-day, L = day, otherwise split).
10. **Emit `tasks.json`** (step contract below) — the same model the markdown reflects, in machine form, at `<change>/tasks/tasks.json`.
11. **Optional tracker export.** If an issue-tracker MCP is connected (Jira / Linear / GitHub Issues / Redmine — whichever the repo uses), offer to create tickets from `_epic.md` + the task files. Otherwise provide copy-paste-ready bodies. Never hard-bind to one tracker.
12. **Self-check.** Every task ≤1 day; DAG acyclic with ≥1 parallel branch where the work allows; DoD per task; `acs` cover every PRD §5 AC; `tasks.json` validates against the contract.
13. **Propose commit + handoff.** `docs(<id>): task breakdown + tasks.json` on the change's docs branch. Then **emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) — *What I did* + *Review* (`tasks/`, `tasks/tasks.json`) + *Run next* (`/ai-sdd:plan-tests <id>`, then `/ai-sdd:implement-tasks <id>`), then the next / `/clear` / other question (handoff §Continue).

## `tasks.json` contract (read by `implement-tasks`)

```json
{
  "change": "<id>",
  "tasks": [
    {
      "id": "T1",
      "title": "imperative, specific",
      "project": "<project key — the first segment of a touches: id (e.g. api); selects the repo via projects:>",
      "layer": "migration|domain|infra|app|ports|ui|tests|wiring|docs",
      "deps": ["T0"],
      "acs": ["AC-01", "AC-02"],
      "dod": "one checkable sentence",
      "files_hint": ["path/or/dir/the/task/touches"],
      "staged": ["docs/changes/<id>/migrations/<NN>_create_x.up.sql"],  // layer: migration only
      "existing": true   // optional: the code already does what the acs say; the task only pins it with a test
    }
  ]
}
```

- The markdown task files and `tasks.json` use the **same field names** (`deps`, `acs`) — this skill emits both from one model, so there's no translation layer to drift.
- `project` is required on every task and must be a project of `touches:`; `files_hint` is relative to that project's repo (`projects.<name>.repo`). A single-project change still names its project.
- `deps` must form a **DAG** (no cycles) and reference only ids present in the file. The DAG edges are the `deps` arrows; the `_epic.md` `flowchart` renders the same edges.
- **Serialization lanes** (how `implement-tasks` reads the DAG): `layer: migration` tasks are serialized into the ordered migration sequence; `layer: ui` is **not** auto-serialized (UI tasks parallelize); tasks with overlapping `files_hint` are serialized into the same lane regardless of layer. Everything else with no shared lane and satisfied `deps` runs in parallel within a phase.
- Which layers are present is gated by `sad.md` frontmatter `target_surfaces` (a UI surface adds `ui`; a backend-only feature has none) → [`../_shared/surfaces.md`](../_shared/surfaces.md).
- Ids are `T1…TN`. Fix tasks are appended later in the same shape: `/ai-sdd:review-feature` — `R1, R2, …` (a review finding the user chose to fix now; extra field `review: <date>`), `/ai-sdd:ship-feature` — the same `R…` numbering for a `/security-review` finding (`review: security-review-<date>`), and `/ai-sdd:e2e` — `E1, E2, …` (a product bug an end-to-end scenario found). `implement-tasks` runs them like any task. `existing: true` marks a task that only adds a test for behaviour the code already has (a «By design» AC from `review-feature`); `break-tasks` itself never sets it.

## Questions for discussion

- Dependencies between tasks (the DAG)?
- What parallelizes — which branches start together?
- DoD per task?
- Who is the owner?
- Estimate (S/M/L or hours)?

## Definition of Done

- `tasks/_epic.md` + `tasks/tracker.md` + one `tasks/<task>.md` per task exist, linking (not duplicating) upstream.
- `tasks/tasks.json` exists and validates: `change` = the change id, acyclic `deps`, every `acs` entry is a real PRD §5 AC, every task has a `project` from `touches:`, a `dod` and a `files_hint`.
- Bug: `T1` is the reproduction test and every fix task depends on it.
- Every task ≤1 day with an owner; the DAG shows ≥1 parallel branch where the work allows.
- Every PRD §5 AC is covered by ≥1 task's `acs`.
- Each task = reviewable PR (≤~500 LOC preferred).

## Anti-patterns

- **«Build the feature»** as one task. Break into ≥8 atomic ones.
- **5-day monster tasks** → unreviewable. Split.
- **No dependencies** → parallel starts that block each other the next day.
- **No per-task DoD** → «done when I decide».
- **No owner** → nobody starts, or everyone assumes the other will.
- **Sizing without reference (S/M/L).** If the team has no calibration — S = 2h, M = half-day, L = day, otherwise split.
- **Hard-binding to one tracker** (Jira-only language). Export is optional and tool-neutral.
- **Task body duplicates PRD AC / sad §6 / data-model verbatim** — link, don't paste.
- **`tasks.json` out of sync with the markdown** — they must reflect the same model.
- **A task that violates a Hard Rule** from PRD §6 NFR / sad §11 (e.g. «edit another module» when the architecture forbids it).
- **A `ui` task that recreates an existing primitive** (Button/Card/modal) or introduces a second styling system instead of composing `system/services/<project>/architecture.md` §Frontend.

## References & template

- [`./templates/_epic.md`](./templates/_epic.md) · [`./templates/tracker.md`](./templates/tracker.md) · [`./templates/task.md`](./templates/task.md)
- [`../_shared/size-matrix.md`](../_shared/size-matrix.md) — how many tasks for the feature size.
- [`../_shared/surfaces.md`](../_shared/surfaces.md) — `target_surfaces` (read from `sad.md`) gates which layers appear; a UI surface adds the `ui` layer (not auto-serialized).
- [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md) — validate the `_epic.md` DAG `flowchart` before committing.
- [`../_shared/handoff.md`](../_shared/handoff.md) — the stage-handoff block emitted as the final output.

## Example invocation

> **User:** `/ai-sdd:break-tasks 2026-05-21-feature-rate-limiting-per-user`
>
> **Skill behavior:**
> 1. `test -f` PRD + sad.md; sad §9 → `services/api/domains/limits/per-user/adr/0001-token-bucket-in-gateway.md` Accepted → OK. `touches: [api/limits/per-user]` → every task has `project: api`.
> 2. Reads PRD §5 AC, sad.md §5 (module `middleware/rate-limit/*`, `internal/quota-config/*`), `target_surfaces: [backend-service]` (no `ui` layer), data-model (staged migration `<NN>_quota_config`), ADR-0001.
> 3. `mkdir -p docs/changes/2026-05-21-feature-rate-limiting-per-user/tasks/` → writes `_epic.md` (with the DAG `flowchart`, validated per `mermaid-check.md`), `tracker.md`, 10 `<task-slug>.md` stories that LINK to PRD §AC-3 / sad.md §6 UC-1 / ADR-0001 instead of duplicating their content, and `tasks.json`.
> 4. Tasks: (T1) staged migration `<NN>_quota_config` + down; (T2) entity `RateLimitTier` + `QuotaConfig` domain; (T3) repo for quota-config; (T4) service `QuotaConfigService`; (T5) handler `POST /v1/quota-configs` + tests; (T6) handler `GET/PATCH/DELETE` + tests; (T7) middleware (token-bucket); (T8) wiring in composition root; (T9) metrics + event `rate_limit.exceeded.v1`; (T10) E2E test on happy + 429.
> 5. Each ≤1 day. T5/T6 split because together >500 LOC.
> 6. Deps: T2→T3→T4→T5→T6; T1 parallel with T2; T4→T7→T8; T9→T8; T8→T10. `layer: migration` (T1) serialized; T5/T6 share a `files_hint` lane → serialized.
> 7. DoD: T1 — staged migration promoted to live then applies + reverts cleanly; T5 — handler tests pass + openapi example valid for AC-03; T10 — E2E green.
> 8. Estimate: T1=S, T2=M, T7=L, … total ~9 person-days.
> 9. Owners: T1–T4 — @alice; T5–T8 — @bob; T9–T10 — @charlie.
> 10. Self-check → atomic ✅, DAG acyclic with ≥1 parallel branch ✅, DoD per task ✅, every PRD §5 AC covered by ≥1 `acs` ✅, `tasks.json` validates ✅.
> 11. Commit: `docs(2026-05-21-feature-rate-limiting-per-user): task breakdown + tasks.json`.
> 12. Handoff block → *Run next* `/ai-sdd:plan-tests 2026-05-21-feature-rate-limiting-per-user` → `/ai-sdd:implement-tasks 2026-05-21-feature-rate-limiting-per-user`.
