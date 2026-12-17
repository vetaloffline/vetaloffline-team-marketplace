---
name: sync
model: opus
effort: high
agents: []
description: >-
  Use after review-feature passed and before ship-feature: it brings docs/system/ up to date with
  what the change actually built, in the change's branch, so the living docs merge together with
  the code — and, for a change with a user interface, offers to update the user guide
  (user-documentation --change). For every feature in change.md touches: it creates the feature folder or updates it —
  AC into spec.md (new, replaced in place, removed), flows into architecture.md, ownership and
  invariants into data-model.md, events into contracts/events.md, a row in history.md — then the
  READMEs up the tree, the project and system architecture when the change altered them, the
  design system, and the API contract when the docs hold it. Writes only what the change's
  artifacts say; fills the change.md checklist «Updated in system/» and sets status: ready-for-mr.
  Triggers on "sync {id}", "update system docs for {id}", "finalize docs for {id}",
  "/ai-sdd:sync {id}", "онови system для {id}", "синхронізуй доки {id}", "фіналізуй документацію".
  Output: docs/system/… files + change.md (checklist, status) committed on the change's docs branch.
triggers:
  - /ai-sdd:sync
  - "sync"
  - "update system docs"
  - "finalize docs"
  - "онови system"
  - "синхронізуй доки"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: sync (living docs before the MR)

`docs/changes/<id>/` records how the change was planned; `docs/system/` must describe how the product
works **after** it. `sync` closes that gap at the end of the change, in the same branch, so the docs
and the code merge together and `system/` never describes behaviour that isn't merged.

It moves **only the living parts** of the change's artifacts — current behaviour, current flows,
current invariants — and leaves the rest (ideas, alternatives, tasks, reviews) in the change folder.
It writes nothing the change's artifacts don't say. ADRs and glossary terms are already in `system/`
(written in-flow by `architecture-design` / `decide-adr` / `fix-term`); `sync` only checks them.

Layout, feature ids, the file set of a feature and `change.md` →
[`../_shared/docs-layout.md`](../_shared/docs-layout.md). Templates for new files →
[`./templates/`](./templates/).

**«Not now».** When the user puts off something this skill raised, it goes to `<change>/_todo/` and the skill carries on → [`../_shared/todo.md`](../_shared/todo.md).

## Inputs

- `<id>` — the change, resolved per docs-layout §How a skill resolves its `<id>`. `<change>` = `docs/changes/<id>/` — or the same path in the change's **docs worktree** when it has one: look there first (`git -C <docs repo> worktree list`; [`worktrees.md`](../_shared/worktrees.md) §Finding the change).
- **Gate (hard refuse):**
  - `<change>/_review/review-<date>.md` (latest) shows `PASS` or `PASS (partial: …)` → else «run `/ai-sdd:review-feature <id>` first — sync documents what passed review». **Foundation change from a template** (`touches: []`, no `tasks/tasks.json` — nothing was implemented): no review is needed.
  - **End-to-end** — when `e2e:` is set and the test plan has e2e rows: the latest `<change>/_review/e2e-<date>.md` shows `GREEN` (or `GREEN (partial: …)`) or `SKIPPED — <reason>` and is not older than the latest review → else «run `/ai-sdd:e2e <id>` first». `FAIL` → refuse: its fix tasks go through `implement-tasks` → `review-feature` → `e2e` again.
  - `change.md` `status: in-progress` or `ready-for-mr` (a re-run after more fixes) → else refuse with the status.
  - The docs repo is on the change's branch (`change.md` `branches:`) → else stop and ask. With `worktrees:` this is the docs worktree: `sync` reads and writes `docs/system/` and `<change>` there ([`../_shared/worktrees.md`](../_shared/worktrees.md)); never switch the main docs checkout.
- **Sources** (read whichever exist): `PRD.md` (§4 user stories, §5 AC with their `Feature:` / `Changes:` lines, §6 NFR as limits; a bug: AC before→after, cause), `sad.md` (§5 building blocks, §6 flows with their `Changes:` notes, §7 deployment, §8 cross-cutting, §11 risks), `data-model.md`, `contracts/` (`events.md`; `openapi.yaml` in `docs` API mode), `design-spec.md` (`New in design system`), the ADRs listed in sad §9, `tasks/tasks.json` (which project each piece landed in), the merged diff summary in `_review/`, the «By design» convention lines of every `_review/review-<date>.md`.
- **Targets:** for each `touches:` feature its folder under `docs/system/services/<project>/domains/…/<feature>/`, plus the levels above it.

## Protocol

### 1. Map every living item to a feature

Build one table — item → feature id → target file → action — before writing anything:

| Item (source) | Goes to | Action |
|---|---|---|
| PRD §5 AC with `Feature: <id>` | that feature's `spec.md` | `new` → append · `replaces <id> AC-NN` → rewrite that AC in place · `removes …` → delete it |
| PRD §4 user story behind a kept AC | `spec.md` §User stories | add / keep |
| PRD §6 NFR that binds the feature | `spec.md` §Limits & NFR | add / update |
| sad §6 flow (its `Feature:` line names the feature) | that feature's `architecture.md` | new flow → add · `Changes: <feature> flow «X»` → replace flow X |
| sad transactions / external calls / §11 risks of the feature | `architecture.md` | add / update; risks link backlog ids when they exist |
| `data-model.md` ownership, invariants, index rationale, lifecycle | the owning feature's `data-model.md` | add / update — **never** column lists |
| `contracts/events.md` events a feature sends | its `contracts/events.md` | add / update |
| `design-spec.md` «New in design system» | `system/design-system.md` | add (create the file with the first entry, seeded from the project's `architecture.md` §Frontend; a difference only one project has goes under its exceptions; an older `system/services/<project>/design-system.md` is folded in and removed) |
| `contracts/[<project>/]openapi.yaml` (project API mode `docs` only) | `system/services/<project>/contracts/openapi.yaml` | replace with that project's whole contract |
| sad §5/§7/§8 changes to a project's components, config or cross-cutting mechanisms | `system/services/<project>/architecture.md` | update the affected section |
| a changed interaction between projects (sad §3/§5 relations across projects) | `system/architecture.md` | update §Interactions / C4 / data ownership |
| a «By design» convention line of a review record (the rule, why, a cited `file:line`) | `system/services/<project>/architecture.md` §Conventions | add (one bullet with its reason and example); one that contradicts a bullet there → ask which holds |

An item whose feature is unclear (no `Feature:` line, a flow spanning features) → one `AskUserQuestion` naming the candidates. An item with no living part (a parked approach, a rejected option, task notes) is not moved.

**Bug changes:** the AC «after» replaces the AC the bug showed was wrong or missing (`spec.md` gets the corrected AC; a gap becomes a new AC). The cause goes to `history.md`, not to `spec.md`.

### 2. Show the plan, confirm

Print the table grouped by target file (one line per item, before → after for a replaced AC or flow). One `AskUserQuestion`: `Apply` / `Adjust` (which rows) / `Stop`. Nothing is written before `Apply`.

### 3. Write the feature folders

For each touched feature:

- **New feature** → create the folder with [`./templates/feature-readme.md`](./templates/feature-readme.md), [`./templates/spec.md`](./templates/spec.md), [`./templates/feature-architecture.md`](./templates/feature-architecture.md), [`./templates/history.md`](./templates/history.md); `data-model.md` ([`./templates/feature-data-model.md`](./templates/feature-data-model.md)) only if the feature owns data, `contracts/events.md` only if it sends events. An `adr/` folder already created by `architecture-design` stays as is.
- **`spec.md`** — AC are numbered **per feature** (`AC-01`, `AC-02`, … continuing after the highest existing number); a new AC gets the next number, a replaced AC keeps its number and is rewritten in place, a removed AC is deleted (never renumber the rest). Each AC that came from this change carries `_(from <id>)_` after its title.
- **`architecture.md`** — add new flows, replace changed ones whole; validate every Mermaid block per [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md).
- **`data-model.md`**, **`contracts/events.md`** — update the affected entries only.
- **`README.md`** — touch only when boundaries, entry points, owned data or the one-paragraph «what it does» changed; ≤ ~30 lines.
- **`history.md`** — append one row: `| <date> | <type> | <id> | <what changed, one line> |`. A re-run never adds a second row for the same change (update it).

### 4. Write the levels above

- The domain (and subdomain) `README.md` lists its features — add a new feature line; create the domain folder with `README.md` when the domain is new. A subdomain is created only when a domain gains a second group of features, after one question.
- The project `README.md` lists its domains; `system/README.md` lists projects and domains — add new lines.
- Project / system `architecture.md`, `design-system.md`, the `docs`-mode API contract — per the table in step 1.

### 5. Check what is already in `system/`

- Every ADR in sad §9 exists at its path, `status: Accepted`, its Links name this change. A replaced ADR is `Superseded by …`.
- Every domain term used in a new or rewritten `spec.md` AC is in a glossary level on the path (`system/CONTEXT.md` → project → domain). A missing term → stop and hand over to `/ai-sdd:fix-term <id>`, then continue.

### 5b. Foundation change (`touches: []`)

There are no features to update: skip steps 1–5 except the README check. The checklist lists the `system/` files `map-architecture` wrote (architecture, READMEs, foundational ADRs).

### 6. User guide (a change with a user interface)

The user guide is a living doc like `system/`: it is updated in the same branch so it merges with the
code and is ready before the release.

- Skip when the change has no web UI (sad `target_surfaces` without a web slice —
  [`../_shared/surfaces.md`](../_shared/surfaces.md)) or no user story of a role that uses the UI.
- Otherwise one `AskUserQuestion`: `Update the user guide now` (Recommended) / `Later` / `Not for
  this change`. Now → run `/ai-sdd:user-documentation --change <id>` (it needs the app running; it
  brings it up per its gate) — it writes or updates the guide of each story, only what changed,
  and commits on this branch. Later → a `_todo/` item «user guide for <stories>» (→
  [`../_shared/todo.md`](../_shared/todo.md)). Not for this change → a line in the handoff.
- Its per-flow lines («<title>: step 3 changed, video re-recorded») go into *What I did* and the
  MR description; its failures do not block `ready-for-mr` — they are listed.
- With nobody to answer, the default is `Later`.

### 7. Close the change

- Fill `change.md` `## Updated in system/` — one checked line per file written: `- [x] system/<path> — <what>`.
- Set `status: ready-for-mr`.
- Commit in the docs repo on the change's branch: `docs(<id>): sync system/` with the `SDLC-Change: <id>` trailer. Do not push.
- **Emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) — *What I did* (features created / updated, AC added / replaced / removed per feature) + *Review* (every `docs/system/…` file written + `change.md`) + *Run next* (`/ai-sdd:ship-feature <id>`), then the next / `/clear` / other question (handoff §Continue).

## Definition of Done

- Every `touches:` feature has its folder with at least `README.md`, `spec.md`, `architecture.md`, `history.md`, reflecting the behaviour after the change.
- Every PRD AC is in exactly one feature's `spec.md` (new / replaced in place) or recorded as removed; no AC was renumbered.
- Changed flows are replaced whole in the feature's `architecture.md`; every Mermaid block parses.
- `history.md` of every touched feature has exactly one row for this change.
- READMEs up the tree list the new features / domains / projects.
- No column lists, file maps, task notes or rejected alternatives landed in `system/`.
- `change.md` checklist is filled, `status: ready-for-mr`, one commit on the docs branch (plus the
  user guide's own commit when step 6 ran), nothing pushed.
- A change with a user interface: its user guide is updated, put off as a `_todo/` item, or declined
  — never silently skipped.

## Anti-patterns

- **Inventing behaviour** the change's artifacts don't state — `sync` transcribes, it doesn't design.
- **Copying the PRD into `spec.md`** — ideas, goals, KPIs, rationale and non-goals stay in the change.
- **Renumbering AC** — tests and reviews reference `AC-NN`; a removed AC leaves a gap.
- **Appending a changed flow next to the old one** — the old one is replaced, `history.md` keeps the trail.
- **Column lists in `data-model.md`** — the schema is in the code; `system/` keeps ownership and invariants.
- **Syncing before review PASS**, or **pushing to the default branch** — `system/` changes ride in the change's branch.
- **Editing an Accepted ADR** — only `Superseded by` is allowed.

## Example invocation

> **User:** `/ai-sdd:sync 2026-11-05-feature-invoice-csv-export`
> **Skill:** review PASS (2026-11-12), status in-progress, docs branch `feature/invoice-csv-export` → OK. `touches:` `web/billing/invoices` (exists), `api/billing/invoices/list` (exists), `api/billing/invoices/csv-export` (new). Plan: web spec AC-03 replaced, AC-06 new; api `invoices/list` flow «list invoices» replaced (adds the export link); new feature `csv-export` (README, spec AC-01…AC-04, architecture with 2 flows, data-model: owner of the export-job table + invariant «one running export per account», history); `system/services/api/architecture.md` §Background jobs. User: Apply → files written, Mermaid validated, ADR `services/api/domains/billing/invoices/csv-export/adr/0001-stream-csv-from-a-job.md` Accepted ✓, term «export job» in `system/services/api/domains/billing/CONTEXT.md` ✓ → checklist filled, `status: ready-for-mr`, commit `docs(2026-11-05-feature-invoice-csv-export): sync system/` → next: `/ai-sdd:ship-feature 2026-11-05-feature-invoice-csv-export`.
