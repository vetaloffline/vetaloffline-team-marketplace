---
name: map-architecture
model: inherit
effort: medium
agents: [explorer]
description: >-
  Use to establish the architecture the rest of the pipeline reads, in docs/system/. Two modes: on
  an EXISTING codebase it scans each project once and persists what's there; on an EMPTY/greenfield
  repo it runs a short, level-adaptive foundation session — picks the stack / folder structure /
  data approach / conventions WITH you (defaults-heavy), fixes them as the foundation + foundational
  ADRs, and emits a scaffold tasks.json into the change that implement-tasks materializes into a
  real skeleton. Triggers on "survey the codebase", "map the architecture", "set up a new project",
  "bootstrap the foundation", "/ai-sdd:map-architecture", "вивчи кодову базу", "карта архітектури",
  "новий проєкт", "заклади фундамент". Output: docs/system/architecture.md (how the projects work
  together) + docs/system/services/<project>/architecture.md per project (+ README stubs; + ADRs and
  docs/changes/{id}/tasks/tasks.json on greenfield). Records reflects_commit per project for
  staleness; reads, never overwrites, an authored architecture doc.
triggers:
  - /ai-sdd:map-architecture
  - "survey the codebase"
  - "map the architecture"
  - "set up a new project"
  - "bootstrap the foundation"
  - "вивчи кодову базу"
  - "карта архітектури"
  - "новий проєкт"
  - "заклади фундамент"
stage: "00"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: map-architecture (SDLC stage 00 — the pipeline's anchor)

The pipeline's anchor on architecture. It writes the architecture part of `docs/system/` — the single
source of "what the system is" that `write-prd` (constraints), `architecture-design` (matches against
it), `generate-data-model`, and `implement-tasks` all read instead of re-discovering the code:

| File | Holds | Template |
|---|---|---|
| `docs/system/architecture.md` | how the projects work together: C4 context + projects as containers, interactions, data ownership, shared infra | [`./templates/system-architecture.md`](./templates/system-architecture.md) |
| `docs/system/services/<project>/architecture.md` | one project's insides: stack, modules, cited conventions, datastores, §Frontend / UI foundation, precedents, constraints | [`./templates/project-architecture.md`](./templates/project-architecture.md) |
| `docs/system/README.md`, `docs/system/services/<project>/README.md` | the map (projects → domains) — created as stubs only when absent | — |

Layout and the project → repo mapping → [`../_shared/docs-layout.md`](../_shared/docs-layout.md).
It runs in one of **two modes**, auto-detected per project:

- **Brownfield** (the project repo has source) → scan it once and persist the **current** architecture.
- **Greenfield** (empty / near-empty repo) → run a short, **level-adaptive foundation session**: pick the stack / structure / data approach / conventions *with* the user (defaults-heavy), fix them as the **foundation** + foundational ADRs, and emit a **scaffold `tasks.json`** into the change that `implement-tasks` turns into a real skeleton. Greenfield detail → [`./references/foundation.md`](./references/foundation.md).

Workspace-level utility (one architecture serves every change). The scan is delegated to the `ai-sdd:explorer` agent — read-only brownfield scout per [`../_shared/agent-roster.md`](../_shared/agent-roster.md). Question phrasing → [`../_shared/ask-style.md`](../_shared/ask-style.md).

## How to read this (short intro)

This is Step 0 of the SDLC cycle — the first step before any change. It scans each project **once** and saves the result in `docs/system/`, so every later step (`write-prd`, `architecture-design`, `implement-tasks`) reads those files instead of re-scanning the repo each time. On **brownfield** (code exists) it scans the real state. On **greenfield** (an empty repo) it picks the stack and conventions together with you, saves them as the foundation, and generates a scaffold `tasks.json`.

**Glossary:**
- *brownfield* — a repo with existing code (there is something to scan).
- *greenfield* — a new/empty repo (the foundation is set from scratch).
- *reflects_commit* — the git sha of the project repo that its `architecture.md` reflects (to track freshness).
- *scaffold tasks.json* — a set of tasks that `implement-tasks` materializes into the project skeleton.
- *§Frontend / UI foundation* — the section of a project's `architecture.md` that describes the design system, components and tokens, so that `architecture-design` / `break-tasks` / `implement-tasks` **reuse** the UI instead of reinventing it.

## Owner

Architect / Tech Lead — they own the architecture (brownfield: confirm it reflects reality; greenfield: decide the foundation).

## Inputs

- (Optional) `<id>` — a change, resolved per [`../_shared/docs-layout.md`](../_shared/docs-layout.md). **Required on greenfield** (the scaffold plan goes into `docs/changes/<id>/tasks/`). On brownfield it only tells which branch the `system/` edits ride in.
- (Optional) a project name — map only that project; default: every project in `projects:` (settings), or the single project at repo `.`.
- (Read, never overwrite) an authored architecture doc if present in a project repo (`ARCHITECTURE.md`, an architecture section of its `CLAUDE.md`, an architecture folder) and the ADRs already in `docs/system/**/adr/` — strong inputs the files reconcile with, never clobber.

## Protocol

1. **Projects, branch, mode + freshness.**
   - **Layout:** a project folder directly in `system/` (`system/<name>/architecture.md` or `system/<name>/domains/`, outside `services/`) is the 0.2 layout → print the docs-layout warning and stop, with or without an `<id>`; never write `system/services/<name>/` next to it.
   - **Projects:** from `projects:` in `.claude/ai-sdd.local.md` (each `system/services/<project>` → its `repo`); absent → one project named after the workspace folder, `repo: .`. Confirm the list in one question when there is more than one.
   - **Branch:** `system/` edits ride in a change's branch — in its docs checkout (the docs worktree when `change.md` has `worktrees:`, [`../_shared/worktrees.md`](../_shared/worktrees.md)). If the docs repo is on its default branch and no `<id>` was given, say so and ask: name a change / continue anyway / stop.
   - **Freshness, per project:** if `system/services/<project>/architecture.md` exists and its `reflects_commit` ≈ the project repo's current HEAD → «`<project>` is fresh (reflects `<commit>`). Reuse or refresh?». Reuse skips that project.
   - **Mode, per project:** **brownfield** if the repo has source (modules/packages beyond config) — this includes a repo `scaffold` just created from a template (its `t0: scaffold …` commit), where the skeleton already exists; else **greenfield** (empty or only scaffolding like a bare `go.mod` / `package.json`).

### Brownfield path (existing code)

2. **Read authored docs first.** Any hand-maintained architecture doc / `CLAUDE.md` / ADRs in the project repo, and existing `docs/system/` files → authoritative input; reconcile with them, never overwrite.
3. **Scan via explorer — one dispatch per project.** Dispatch the `ai-sdd:explorer` agent (`subagent_type: "ai-sdd:explorer"` — `haiku`/`low`, clean-isolated per [`../_shared/agent-roster.md`](../_shared/agent-roster.md)) on the project repo — its prompt names the absolute directory to scan: the change's checkout of the repo when an `<id>` with `worktrees:` is given, else the repo: «Report (a) language + frameworks + versions, (b) top-level module layout + per-module layers, (c) layering / wiring conventions, (d) datastores + access, (e) inter-module comms **and calls to other projects / external systems**, (f) cross-cutting conventions (errors, IDs, tests, migrations) with one cited example each, (g) 2–3 representative features as precedents, (h) **if a frontend exists** — the component library / design system, design tokens (colors/spacing/typography), styling approach (Tailwind / CSS-modules / styled-components / …), shared UI primitives, and a representative screen/component as the UI precedent to reuse.» Large repo → fan out per subtree. (Fallback `subagent_type: "Explore"` if `ai-sdd:explorer` is unavailable.) Read the agent's HANDOVER before you use its result ([`../_shared/agent-roster.md`](../_shared/agent-roster.md) §Reading a handover): `confidence` 6 or lower, an `UNKNOWN` or an `(inferred)` claim is settled first — never written into an artifact as a fact.
   *Pattern check:* a project too big for one scan (many top-level modules, or the explorer's HANDOVER lists parts under `not checked:`) → dispatch one explorer per area of that project in one message instead and merge their reports; it is cheap, so do it and say so in one line → [`../_shared/agent-patterns.md`](../_shared/agent-patterns.md).
4. **Synthesize + stamp + validate + write.**
   - Per project: fill [`./templates/project-architecture.md`](./templates/project-architecture.md) → `docs/system/services/<project>/architecture.md` (C4 of what exists, module inventory, cited conventions, datastores, **the Frontend / UI foundation if a frontend exists**, precedent guide, constraints) with real `file:line` anchors. Record `updated_at` + `reflects_commit: <short HEAD of that repo>`.
   - Once: fill [`./templates/system-architecture.md`](./templates/system-architecture.md) → `docs/system/architecture.md` from the per-project reports (projects as containers, the interactions the scans found, data ownership, shared infra).
   - Stubs, only when absent: `docs/system/README.md` (one line per project) and `docs/system/services/<project>/README.md` (what the project does, its repo, «domains: not mapped yet»). Domains and features are **not** invented here — they appear as changes create them (`sync`).
   - **Validate every C4 Mermaid block per [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md)** (render-parse with `mmdc` if available, else the structural lint; fix before committing).
   - **Foundation change from a template** (the `<id>` has `touches: []` and the repo was scaffolded): also write the **foundational ADRs** for the stack, module style and persistence the template fixed (`docs/system/services/<project>/adr/`, `change: <id>`) — no scaffold `tasks.json`, the skeleton exists.
   - Commit in the docs repo: `docs: architecture (reflects <project>@<commit>, …)` (inside a change: `docs(<id>): architecture`, with the `SDLC-Change: <id>` trailer). Then **emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) — *What I did* + *Review* (`docs/system/architecture.md`, each `docs/system/services/<project>/architecture.md`, the ADRs) + *Run next*: no change → `/ai-sdd:start-change <description>`; foundation change from a template → `/ai-sdd:sync <id>` (it closes the change), then `/ai-sdd:ship-feature <id>`; inside another change → its next missing stage. Then the next / `/clear` / other question (handoff §Continue).

### Greenfield path (empty repo) → [`./references/foundation.md`](./references/foundation.md)

G1. **Change.** Greenfield (an empty repo, no template) needs the foundation change: the one `interview` opened in greenfield mode (`<date>-feature-<product>`), taken into development by `take-task` once the repo exists. No `<id>` → refuse: «start the foundation change first: `/ai-sdd:start-change <product> foundation`». A repo created by `scaffold` is not greenfield — see step 1.
G2. **Calibrate to the person.** One opening `AskUserQuestion` to gauge how the user wants to engage — «pick good defaults, I'll confirm» / «walk me through each choice with explanations» / «let me choose each piece, keep it terse». This sets the dialogue's depth + phrasing (junior → defaults + glossed explanations per [`../_shared/ask-style.md`](../_shared/ask-style.md); senior → terser, more control). Not a product brief.
G3. **Intent (short).** 1–3 questions: what the project is + the kind of capabilities it'll have (e.g. «HTTP API» / «CLI» / «web app»). Enough to choose an architecture — deliberately NOT the feature briefing (that's `write-prd`'s job, per change). If the change has a greenfield `idea-brief.md`, read it first and ask only what it leaves open.
G4. **Pick the foundation, defaults-heavy.** At the calibrated depth, choose: stack (language/framework/datastore), architectural style (e.g. hexagonal modules), folder/module structure, data/persistence approach (migration tool, ID strategy), core conventions (errors, tests, CI). Recommend a coherent default set; the user confirms or adjusts. Choice menus + defaults → [`./references/foundation.md`](./references/foundation.md).
G5. **Fix the foundation.** Write `docs/system/services/<project>/architecture.md` as the **established foundation** (`mode: greenfield-bootstrap`; the C4 is the *target* baseline), `docs/system/architecture.md` (one container until a second project appears) and the README stubs + spawn **foundational ADRs** in `docs/system/services/<project>/adr/` (or `docs/system/adr/` for a pick binding several projects) for the irreversible picks (stack, module style, persistence), each with `change: <id>`. Record `reflects_commit`. **Validate the C4 Mermaid per [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md)** before committing.
G6. **Emit the scaffold + hand off.** Write the scaffold `tasks.json` at `docs/changes/<id>/tasks/tasks.json` — the same `tasks/tasks.json` location `break-tasks` uses, so `implement-tasks <id>` finds it (the skeleton: folder/module structure, a baseline module, the test harness, migration tooling, CI, a `CLAUDE.md`/rules doc) per the contract in [`./references/foundation.md`](./references/foundation.md). Each task's DoD anchors on the **skeleton smoke test** — «the project builds + boots + the empty test suite runs + the migration tool runs». Commit `docs(<id>): greenfield foundation + scaffold plan` on the change's docs branch. Then **emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) — *What I did* (foundation fixed + the scaffold plan) + *Review* (`docs/system/services/<project>/architecture.md`, the ADRs, `docs/changes/<id>/tasks/tasks.json`) + *Run next* (`/ai-sdd:implement-tasks <id>` to materialize the skeleton), then the next / `/clear` / other question (handoff §Continue).

## Definition of Done

- `docs/system/services/<project>/architecture.md` exists for every mapped project with `updated_at` + `reflects_commit`; `docs/system/architecture.md` describes how they work together; an authored doc (if any) was reconciled, never overwritten.
- **Brownfield:** C4 of what exists + module inventory + cited conventions + precedent guide, real `file:line` anchors (no placeholders).
- **Greenfield:** foundation fixed (stack/structure/data/conventions) at the user's calibrated level + foundational ADRs in `docs/system/…/adr/` + a scaffold `tasks.json` at `docs/changes/<id>/tasks/tasks.json` whose tasks carry the skeleton smoke-test DoD, ready for `implement-tasks`.
- No domain or feature folder was invented — only README stubs where a level was missing.

## Anti-patterns

- **Re-scanning the repo in every downstream skill** — the point is to scan once; others read `docs/system/` (drift detection is the only re-read, of real domain files).
- **Overwriting a hand-maintained architecture doc** — `map-architecture` writes its own files and reconciles.
- **An `architecture.md` with no `reflects_commit`** — it silently rots; nobody knows it's stale.
- **Mixing levels** — a project's module inventory in `system/architecture.md`, or cross-project interactions buried in one project's file. Each level holds only its own picture.
- **Inventing domains/features** to fill the tree — they come from real changes via `sync`.
- **Greenfield: a full product brief.** The foundation session picks the *architecture*, not the features — the idea/briefing is `interview` / `write-prd`'s job. Keep it to intent + foundation choices.
- **Greenfield: ignoring the person's level.** A junior gets defaults + plain-language explanations; a senior gets control + terseness. One calibration question sets this — don't fire a senior-level wall of choices at a first-timer.
- **Placeholders / guessed layout** — cited or `UNKNOWN`; a fictional map is worse than none.
- **Skipping the §Frontend / UI foundation.** If a project has a frontend, the design system / component library / tokens / closest UI precedent must be captured in its `architecture.md` — so `architecture-design`, `break-tasks`, and `implement-tasks` compose the existing system instead of reinventing it.

## References & template

- [`./references/foundation.md`](./references/foundation.md) — greenfield: the calibration question, level-adaptive depth, the stack/structure/convention choice menus + defaults, foundational-ADR list, and the scaffold `tasks.json` contract.
- [`./templates/project-architecture.md`](./templates/project-architecture.md) — one project's architecture (current OR foundation; a `mode:` marker distinguishes).
- [`./templates/system-architecture.md`](./templates/system-architecture.md) — how the projects work together.
- [`../_shared/docs-layout.md`](../_shared/docs-layout.md) — where these files live, projects and repos.
- [`../_shared/agent-roster.md`](../_shared/agent-roster.md) — the `ai-sdd:explorer` agent contract (`haiku`/`low`, read-only).
- [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md) — validate the C4 Mermaid blocks after writing them.
- [`../_shared/handoff.md`](../_shared/handoff.md) — the stage-handoff block format (printed as the final output).
- [`../_shared/ask-style.md`](../_shared/ask-style.md) — question phrasing + depth (used in greenfield calibration).
- [`../_shared/surfaces.md`](../_shared/surfaces.md) — §Frontend / UI foundation is the source `architecture-design` / `break-tasks` / `implement-tasks` / `review-feature` read to reuse the existing design system instead of reinventing it.
