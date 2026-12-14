---
name: api-forge
description: >
  Use to derive the API contract for a change — an OpenAPI 3.1 contract written where the
  project's API actually lives (its own spec file or fragments, the comments a separate API
  project generates from, a generator script, or docs/changes/{id}/contracts/openapi.yaml when
  the docs hold it — set per project in settings or env AI_SDD_API_*) plus a drift/sync report
  (api-sync-report.md with an explicit Verdict: PASS | PASS (with deferrals) | FAIL
  and a 5-point drift checklist), the right contract artifact per surface
  (events.md for async, cli.md for CLI, public-api.md for library/SDK), and — on the
  HTTP path, when the project has no API rules of its own — a baseline .claude/rules/openapi.md so
  later code follows the same API conventions. Triggers on "api for {id}", "openapi for {id}",
  "API contract for {id}", "lock the interface for {id}", "events for {id}",
  "/ai-sdd:api-forge {id}", "контракт API для {id}", "OpenAPI для {id}", "опиши ендпоінти".
  The contract is never hand-written: it is a derived function of data-model.md (typed
  fields + constraints), sad.md §6 sequence diagrams (error branches, async actors), and
  PRD.md acceptance criteria.
  Hard gate: docs/changes/{id}/PRD.md. data-model.md is recommended but optional —
  without it the skill runs in scenario B (PRD + sequences only) and fills
  unresolved_origins in the sync report.
triggers:
  - /ai-sdd:api-forge
stage: "10"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: api-forge

Projects the upstream artifacts into one **interface contract**. By default that's an HTTP/OpenAPI contract; this skill is **interface-kind aware** — and the kind comes from the surface(s) `architecture-design` declared in `sad.md` frontmatter `target_surfaces`, **read here, not re-derived** (→ [`../_shared/surfaces.md`](../_shared/surfaces.md)). For a non-HTTP project it produces the matching contract form:

- **HTTP / REST** (default) → an OpenAPI 3.1 contract **in the project's API source** (§API source below) + `api-sync-report.md`.
- **gRPC / RPC** → a `.proto` (or the repo's IDL) with the same derive-and-drift discipline.
- **CLI** → `<change>/contracts/[<project>/]cli.md` — the command/flag/exit-code surface derived from the AC.
- **Library / SDK** → `<change>/contracts/[<project>/]public-api.md` — the public signatures/types the feature exposes.
- **Event-only / worker** → just `<change>/contracts/[<project>/]events.md` (no request/response surface; `sync` moves it into the feature's `contracts/events.md` in `docs/system/`).
- **No external interface** (pure internal logic) → **skip** with a one-line note in the report; go straight to `break-tasks`.

Whatever the form, the contract is **derived from `data-model.md` + the sad.md §6 sequences + the PRD's AC, never typed by hand** — generation that diverges from the model or the sequences is the bug this skill exists to catch. The rest of this file details the HTTP path (the common case); the same derive → drift-check → reconcile loop applies to the other forms with the form-appropriate artifact.

This skill keeps only its own machinery. Depth (events doc only when async; one resource vs full surface) follows the **size matrix** → [`../_shared/size-matrix.md`](../_shared/size-matrix.md).

**«Not now».** When the user puts off something this skill raised, it goes to `<change>/_todo/` and the skill carries on → [`../_shared/todo.md`](../_shared/todo.md).

**External facts.** A library, framework, protocol or service API, syntax, version or default comes from its current docs, not from memory: Context7 when installed, otherwise the vendor's official docs via WebSearch / WebFetch; when Context7 is missing and `docs_lookup` is `ask`, offer it once before dispatching agents; cite the source → [`../_shared/external-facts.md`](../_shared/external-facts.md).

## Owner

Backend Lead (drives the interface). The PM confirms each endpoint maps to a real user story; a frontend / consumer engineer is the first reader — the contract is locked before they start integration.

## Inputs

- `<id>` — the change, resolved per [`../_shared/docs-layout.md`](../_shared/docs-layout.md). `<change>` = `docs/changes/<id>/` — or the same path in the change's **docs worktree** when it has one: look there first (`git -C <docs repo> worktree list`; [`worktrees.md`](../_shared/worktrees.md) §Finding the change). Every project in `touches:` that exposes an interface gets its own contract pass. When more than one project of the change has a contract, each project's drafts go to `<change>/contracts/<project>/` (one project: straight into `<change>/contracts/`); `api-sync-report.md` stays at `<change>/contracts/` with one section per project.
- **Gate (hard-refuse if missing):** `<change>/PRD.md`. It is the source of user stories and acceptance criteria; without it the endpoint list would be invented. If absent → STOP and point: feature → «run `/ai-sdd:write-prd <id>` first», bug → «run `/ai-sdd:fix <id>` first».
- **The project's API source** — mode, path, repo, generator, rules — resolved per §API source below.
- **Recommended (presence determines scenario A vs B):**
  - `<change>/data-model.md` — strongest source of typed fields and constraints. Presence triggers scenario A (typed contract). Absence triggers scenario B (PRD/sequence-derived contract with `unresolved_origins` block).
  - `<change>/sad.md` §6 — the Mermaid `sequenceDiagram` blocks. Their `alt`/`else` branches become error `responses`; an async participant (`<message-bus>` / `<external-system>`) on a mutating flow marks its endpoint `Idempotency-Key`-required and seeds `events.md`. Absent → note the gap and still generate.
- **Optional (auto-detected, enrich when present):**
  - The Accepted ADRs listed in sad §9 (in `docs/system/…/adr/`) — architecture decisions that override defaults (versioning, error format, auth scheme).
  - The glossary (`docs/system/CONTEXT.md` → project → domain) — terms become schema names verbatim.
  - **The existing contract** — the project's current API source (or `docs/system/services/<project>/contracts/openapi.yaml` in `docs` mode) and the touched features' `contracts/events.md`: diff and update in place, never overwrite whole-cloth.
  - `<change>/.size` — depth hint. Absent → default to M (full surface).

If any recommended/optional input is missing, the skill still generates a usable contract. The `api-sync-report.md` flags which enrichment was skipped and why it would have helped.

## API source — where the contract lives (per project)

Projects keep their API in different ways: a hand-written OpenAPI file or a folder of fragments, comments/attributes in code that a tool turns into OpenAPI (sometimes in a **separate API project** whose only job is those comments), a script that generates it from the code, or nowhere but the docs. This skill never assumes one — it reads the project's **API source** and writes the contract there.

**Resolution, per project — first hit wins:**

1. **Environment** — `AI_SDD_API_MODE`, `AI_SDD_API_PATH`, `AI_SDD_API_REPO`, `AI_SDD_API_GENERATE`, `AI_SDD_API_RULES`. They apply to every project in this run (CI, a one-off override); a project-specific override uses the suffix `__<PROJECT>` in upper case (`AI_SDD_API_MODE__CONSOLE=spec`).
2. **Settings** — `projects.<project>.api` in `.claude/ai-sdd.local.md` ([`../implement-tasks/references/settings.md`](../implement-tasks/references/settings.md)):
   ```yaml
   api:
     mode: spec            # spec | annotations | generated | docs | none
     path: api/openapi.yaml   # spec: the file or fragments folder; annotations: where the annotated sources live
     repo: ""              # a separate repo holding the API source (path from the workspace root); empty = the project repo
     generate: ""          # the command that builds OpenAPI from the source (bundle for spec; the generator for annotations/generated)
     generated: ""         # where `generate` writes its OpenAPI output (annotations/generated) — read for the drift check
     rules: ""             # the project's own API rules file(s); empty → .claude/rules/openapi.md
   ```
3. **Detection** (nothing configured) — look in the project repo (and `api.repo` candidates the user names): an `openapi.{yaml,yml,json}` / `swagger.*` file or a `paths/` + `components/` fragment tree → `spec`; OpenAPI annotations in code (`@OA\`, `#[OA\`, `@openapi`, `swagger:route`, `@Operation(`, `@ApiOperation`, framework route decorators that feed a generator) → `annotations`; a build script that emits OpenAPI (`openapi`/`swagger` targets in `Makefile`, `package.json` scripts, a `generate` task) with no hand-edited spec → `generated`; nothing → `docs`. Propose the result in one `AskUserQuestion` (option: «a separate repo — give the path»), then **write it into `projects.<project>.api`** so the question is asked once.

**What each mode means for this skill:**

| Mode | The API's source of truth | Where api-forge writes | Drift check compares | After implementation |
|---|---|---|---|---|
| `spec` | a hand-written OpenAPI file / fragments in `path` (in `repo` if set) | edits `path` in place on the change's branch; runs `generate` (bundle, lint) if set | the edited spec vs data-model / sequences / PRD | handlers follow the spec |
| `annotations` | comments/attributes the generator reads | `<change>/contracts/[<project>/]openapi.yaml` = the **target draft**; in a separate API project (`repo` set) also edits the comments there now and runs `generate` | draft vs data-model / sequences / PRD; and, once `generate` ran, the `generated` output vs the draft | in the project's own code the new comments come with the handlers (`break-tasks` puts «`generate` output matches the draft» in the ports tasks' DoD) |
| `generated` | the code itself, via `generate` | `<change>/contracts/[<project>/]openapi.yaml` = the target draft only | draft vs data-model / sequences / PRD | ports tasks' DoD: `generate` output matches the draft; `review-feature` re-checks |
| `docs` | `docs/system/services/<project>/contracts/openapi.yaml` | `<change>/contracts/[<project>/]openapi.yaml` = the **whole** contract after the change (started from the `system/` copy) | that file vs data-model / sequences / PRD | `sync` replaces the `system/` copy with it |
| `none` | — no HTTP API | skip the HTTP path; events / CLI / library contracts still go to `<change>/contracts/` | — | — |

**Repos and branches.** Writing into the project repo or a separate `api.repo` happens on the change's branch, in the change's checkout of that repo (its worktree when `change.md` has `worktrees:` — [`../_shared/worktrees.md`](../_shared/worktrees.md)): if that repo is not yet in `change.md` `branches:`, create the same-named branch there from its fresh default branch (with `worktrees: true` as a new worktree, added to `worktrees:`), add it to `branches:`, and say so — `ship-feature` then opens its PR with the others. Commit there as `docs(<change-slug>): API contract` with an `SDLC-Change: <id>` trailer; never push.

**Rules and conventions.** `api.rules` (or rules files found in the API repo — its `CLAUDE.md` API section, a rules/spec-edit doc, a lint config) **win over the Defaults table below**: casing, versioning, filters, error shape — whatever the project already does. In `spec` / `annotations` / `generated` modes the conventions of the **existing** API win too (read three existing operations first and match them). The plugin's Defaults and the baseline `.claude/rules/openapi.md` apply only when the project has no rules and no existing API. The report lists every deviation from the Defaults and where it came from.

## Scenarios A vs B

The skill detects scenario from inputs and tells the user which one it is running.

### Scenario A — data-model.md exists (preferred)

Contract is **derived** from the model. Every field has an `origin` in a typed entity. Constraints (`maxLength`, `pattern`, `enum`) trace back to DDL (`varchar(N)`, `CHECK`, ENUM type). Error codes derive from constraints (`UNIQUE (a, b)` → `<entity>.duplicate_<field>`). `unresolved_origins` is **empty**.

Drift check verifies field-by-field alignment. Drift in scenario A means model and contract disagree on form — human resolves which artifact is right. Only scenario A can reach a plain `PASS` verdict.

### Scenario B — data-model.md missing (fallback)

Contract is **inferred** from PRD §5 acceptance criteria + sequence diagrams + SAD §6 namespacing. Types are less precise (`string` without `maxLength`, no enum patterns yet). Error codes derive from `alt`-blocks in sequences, not from constraints.

`unresolved_origins` lists every field whose origin is "inferred from PRD/sequence, needs confirmation when data-model.md arrives". This is **not an error** — it is **declared incompleteness**, visible to the team. Because something is always parked, a scenario-B report reads `PASS (with deferrals)` at best, never plain `PASS`.

### Reconcile (`--reconcile` flag)

When `data-model.md` arrives after a scenario-B run, re-run with `--reconcile`. It:

1. Re-reads all inputs.
2. Switches scenario B → A.
3. Tightens types: `string` becomes `string` + `maxLength` where DDL exists.
4. Promotes low-confidence origins to high.
5. Empties `unresolved_origins`.
6. Surfaces any field that **had** an inferred origin but **now disagrees** with the model — that is real drift, not stale incompleteness.

`info.version` is never bumped silently; the user bumps semver explicitly with a CHANGELOG line.

## Defaults

Fixed minimum for a project **with no API rules and no existing API** (§API source → Rules and conventions); an Accepted ADR overrides any of them and the report records "deviation by ADR-NNNN". The same defaults are written once into the repo as `.claude/rules/openapi.md` (protocol step 2, from [`./templates/rules-openapi-baseline.md`](./templates/rules-openapi-baseline.md)) so that the handlers, clients and tests written later follow the contract's conventions, not only the contract itself.

| Topic | Default | Rationale |
|---|---|---|
| OpenAPI version | `3.1.0` | JSON Schema 2020-12 reused by JSON validators; native webhooks; `nullable` via `type: [string, null]`. |
| Error response shape | `{code, message, details?}` snake_case | Homogeneous FE handling; `code` gives machine rule "retry vs change request". |
| Error `code` namespacing | `<module>.<error_name>` | `lesson.duplicate_slug`, `lesson.module_not_found` — domain-readable, neutral convention. |
| Pagination for list endpoints | Cursor (UUID v7), not offset | Stable pages under concurrent writes; stable context for AI consumer. |
| URL versioning | `/api/v1/...` | Simpler than header versioning; cacheable; version is visible in the path. |
| Authentication | `BearerAuth` global | Global default; public endpoints declare explicit `security: []`. |
| Schema reuse | `$ref` mandatory; inline schemas forbidden | Single source of truth per type — less drift between endpoints. |
| Forbidden | `nullable: true` (3.0 style), real PII in `example`, `additionalProperties: true` on response shapes, `?v=2` query versioning, offset pagination | Well-known anti-patterns. |

## Protocol

1. **Gate + interface kind + API source + read.** `test -f <change>/PRD.md` → fail = refuse with the pointer above. **Resolve each touched project's API source** (§API source: env → settings → detection, writing a detected mode back to settings) and print it per project: `mode / path / repo / generate / rules`. **Determine the interface kind — read `sad.md` frontmatter `target_surfaces` FIRST** (architecture-design already declared it; the surface picks the contract form per [`../_shared/surfaces.md`](../_shared/surfaces.md): `backend-service` → OpenAPI / gRPC / events per its sub-kind; `cli` → `contracts/cli.md`; `worker` → `contracts/events.md`; `library-sdk` → `contracts/public-api.md`; a UI surface — `web-frontend` / `mobile-app` / `desktop-app` — *consumes* the backend contract, it does not author one). **Fall back to deriving the kind** from `docs/system/services/<project>/architecture.md` + the PRD's capabilities **only if the SAD or the field is absent** (a greenfield run where `architecture-design` was skipped). HTTP/REST → the OpenAPI path below (default); gRPC/CLI/library/event-only → produce the matching contract form with this same derive→drift→reconcile loop; **no external interface** (pure internal logic) → skip to `break-tasks` with a one-line note in the report. Then detect scenario (A if `data-model.md` exists, B otherwise). Surface a one-line "found / missing" note for sad.md and data-model.md.

2. **Rules (HTTP path only).** If the project has its own API rules (`api.rules`, or rules found in the API repo), read them — they are the conventions; **do not bootstrap the baseline**. Otherwise, if `.claude/rules/openapi.md` is absent in the repo root, copy [`./templates/rules-openapi-baseline.md`](./templates/rules-openapi-baseline.md) → `.claude/rules/openapi.md` and tell the user «I wrote a baseline API rules file; edit it if your team disagrees with any default.» Reporting this bootstrap is mandatory (same mechanism as `generate-data-model` → `.claude/rules/migrations.md`). If the file already exists, read it — a team edit there overrides the Defaults table below the same way an ADR does, and the report records the deviation. Skip this step for CLI / library / event-only surfaces.

3. **Open the target.** Per the project's API mode: `spec` → open the existing spec file / fragment tree at `path` (on the change's branch in its repo) and add or edit operations there in its own structure; `annotations` / `generated` → start `<change>/contracts/[<project>/]openapi.yaml` from the generated output if one exists, else from [`./templates/openapi.yaml`](./templates/openapi.yaml); `docs` → copy `docs/system/services/<project>/contracts/openapi.yaml` (or the template when absent) → `<change>/contracts/[<project>/]openapi.yaml`. If async flows exist, also [`./templates/events.md`](./templates/events.md) → `<change>/contracts/[<project>/]events.md` (start from the touched features' `contracts/events.md` when they exist). If CLI surface, [`./templates/cli.md`](./templates/cli.md) → `<change>/contracts/[<project>/]cli.md`. If library-sdk surface, [`./templates/public-api.md`](./templates/public-api.md) → `<change>/contracts/[<project>/]public-api.md`. A new document gets `info.description` from PRD §1 (why this API exists).

4. **Derive endpoints + schemas.** One endpoint (or more) per PRD §4 user story. In scenario A, every request/response field traces to a `data-model.md` entity column — copy its constraints across (`maxLength`/`pattern`/`enum` from the model's bounded types). In scenario B, schemas are derived from PRD field names + sequence message names; `unresolved_origins` is populated. **Never invent a field with no origin in any input** — ask the user where it comes from. `$ref` every shared schema; no inline duplication. Lists paginate by cursor (`?after=&before=&limit=`), wrapped in `{items, has_next, has_prev, next_cursor}`.

5. **Derive error responses from the sequences.** Each endpoint covered by a §6 flow: turn every `alt … else … end` branch into a `responses` entry. The error body is the unified envelope **`{code, message, details?}`**; `code` follows the **neutral** convention `module.error_name` (snake_case, e.g. `lesson.not_owned`, `lesson.invalid_state`). Map status by class (4xx client / 5xx server). This closes the PRD's usual blind spot — PRD lists the happy path + a couple of errors; the sequences enumerate the authorization and concurrent-state branches the PRD omits.

6. **Async + idempotency.** A mutating endpoint whose §6 flow shows a retry note or an async actor is marked `Idempotency-Key`-required (state the TTL). For each async message, fill an `events.md` entry: event name `module.action.vN`, payload schema, producer, consumers, retry / dead-letter behaviour.

7. **Examples + placeholder data.** Every operation carries a request example + a success example + an error example, using placeholder values only (`<...>@example.test`, `+380 00 000 00 00`, `Test User`) — never real PII.

8. **Inline DRIFT CHECK (bidirectional) + write the report.** Compare the generated contract against the read artifacts and write `<change>/contracts/api-sync-report.md` (it names, per project, the mode and the exact files the contract lives in — downstream skills find the contract through it) — see [`./references/drift-check.md`](./references/drift-check.md). It opens with a **`**Verdict:**` line** (`PASS` | `PASS (with deferrals)` | `FAIL`, rules in the reference), then holds a field-origins table (one row per `operation.field`: `path | origin | confidence`), the **5-point drift checklist**, `unresolved_origins`, and a `Deferrals` list. Each point is marked ✓, ✓ (deferred: one line) or ✗ (one-line diagnostic). The check runs **both directions**:
   - **forward** (contract derived correctly) — points 1–3, *core*: endpoint↔model, error-code↔repo, validation↔constraint.
   - **back-feed (coverage cross-check)** — points 4–5, *supporting*: **4** every `data-model.md` entity is surfaced by ≥1 operation or marked intentionally internal, every PRD §5 AC maps to ≥1 operation/response, every operation maps to a §4 user story + ≥1 AC; **5** OpenAPI↔sequence — every `sad.md` §6 `alt`-branch has a response, and any error/authorization response the contract needs but no §6 flow shows is a **sequence gap**. A gap here is not an api bug — it's a hole upstream: surface it and offer **Fix-the-source-first**, which re-opens `write-prd <id>` (feature) / `clarify-prd <id>` (bug) to add the missing AC, or `complete-sequence-diagrams <id>` to draw the missing branch before the contract is finalized.
   A **core** finding failing (or ≥3 flags total) pauses the run — resolve each via the 4-state actions: Accept-as-is / Fix-the-contract / Save-as-OQ / Fix-the-source-first. Never silently edit the sources — surface the mismatch and let the human pick the right artifact (the contract, the PRD's AC, or the sequence). Then set the verdict from what is left: all 5 ✓ and nothing parked → `PASS`; core 1–3 ✓ but something consciously parked (scenario B, a deferred supporting point, a Save-as-OQ, a sequence gap) → `PASS (with deferrals)`; a core point still ✗, ≥3 open flags, or a field with no origin → `FAIL`. **The report is written on every run, FAIL included** — a FAIL that lives only in the chat is lost by the next `/clear`.

9. **Generate + lint + write + commit.** Run the project's `generate` command when the mode has one (`spec`: bundle/lint; `annotations` with a separate API repo: regenerate and drift-check the output against the draft) — a failing generator or lint means no commit: fix and repeat. Otherwise suggest `spectral lint <contract file>` (add it to the project's check target if not yet wired). Commit the API-source edits in their repo on the change's branch (§API source → Repos and branches) and the `<change>/contracts/` files in the docs repo: `docs(<id>): API contract`. Then **emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) — *What I did* (incl. the verdict and whether `.claude/rules/openapi.md` was bootstrapped) + *Review* (the contract files per project as the report lists them, `api-sync-report.md`, + `events.md` if async, + `cli.md` if CLI, + `public-api.md` if library) + *Run next*: on `PASS` / `PASS (with deferrals)` → `/ai-sdd:break-tasks <id>`; on `FAIL` → the fix-the-source command the report names — a PRD gap: feature `/ai-sdd:write-prd <id>` or `/ai-sdd:clarify-prd <id>`, bug `/ai-sdd:clarify-prd <id>`; a missing flow: `/ai-sdd:complete-sequence-diagrams <id>`; a model gap: `/ai-sdd:generate-data-model <id>` — then `/ai-sdd:api-forge <id> --reconcile`. A `FAIL` never hands off to `break-tasks`. Then the next / `/clear` / other question (handoff §Continue) for that command.

### Reconcile mode

`/ai-sdd:api-forge <id> --reconcile`. Re-derives after an upstream artifact changed (typically `data-model.md` arrived or was tightened after a thinner first pass). It re-reads inputs, tightens loose types where the model now has a constraint, refreshes the field-origins confidence column, and — the load-bearing part — surfaces any field that **had** an inferred origin but **now disagrees** with the model. That disagreement is real drift, not stale incompleteness.

## Definition of Done

- Each touched project's API source was resolved (env → settings → detection) and recorded in settings when detected.
- The contract is written where the project's mode says (§API source): the spec edited in place (`spec`), the target draft in `<change>/contracts/[<project>/]openapi.yaml` (+ the comments in a separate API project) (`annotations`), the draft (`generated`), or the whole contract in `<change>/contracts/[<project>/]openapi.yaml` (`docs`) — OpenAPI 3.1, `BearerAuth` global with public endpoints declaring explicit `security: []`, every error response the `{code, message, details?}` envelope, every operation with examples, all shared types via `$ref`.
- `api-sync-report.md` written alongside: `**Verdict:**` line first, field-origins table, the 5-point drift checklist (1–3 core, 4–5 supporting), scenario recorded, every core finding ✓ or explicitly resolved, `unresolved_origins` empty (A) or listed (B), `Deferrals` listed with a next step (or "none").
- Verdict is `PASS` or `PASS (with deferrals)`. A `FAIL` report is a valid artifact but the stage is **not done** — the report names what to fix and the run is repeated with `--reconcile`.
- On the HTTP path, the conventions came from the project's own rules / existing API when it has them; otherwise `.claude/rules/openapi.md` exists in the repo root (bootstrapped from the baseline on first run and reported, or already there and read).
- Every endpoint maps to a PRD §4 user story; every field traces to a `data-model.md` column (scenario A) or has an explicit inferred origin noted (scenario B); every error `code` exists in the repo's error definitions.
- `contracts/events.md` present iff the feature has async flows; each event has a payload schema, producer, consumers, retry / DLQ note.
- `contracts/cli.md` present iff the surface is `cli`; `contracts/public-api.md` present iff the surface is `library-sdk`.

## Conflicts — human in the loop

| Conflict | Skill action |
|---|---|
| Field in `data-model.md` with no story in PRD covering it | Add it to the schema with a `# unused-in-prd` note in the report; ask the user. |
| A §6 sequence references a flow that maps to no endpoint | Flag `# orphan-sequence` in the report; ask (forgotten endpoint? internal job?). |
| PRD §5 constraint contradicts a `data-model.md` constraint | Take the stricter value; flag both; the human resolves which artifact is wrong. |
| Existing `openapi.yaml` has a field absent from every source | Keep it with a `# manual-addition` note; flag in the report. |
| A field disappeared from `data-model.md` | Keep it in the YAML with a `# stale` note; surface it — the human removes from the contract or restores in the model. |

If ≥3 flags appear in one run, pause, list them, and ask whether to continue or fix the sources first.

## Anti-patterns

- **Contract written by hand**, then the model/sequences bent to fit it. The arrow is one-way: model + sequences + PRD → contract.
- **Skipping the drift check** because "it was just generated, of course it matches". Generation can match the PRD-as-read while diverging from the model or the sequences — different files, different authors. A clean 5/5 ✓ is cheap; a silent ✗ in prod is not.
- **Writing `PASS` over an open finding.** A core ✗ that was not resolved through the 4-state actions is a `FAIL`; a parked item without a `Deferrals` entry is a hidden deferral. The verdict is derived from the checklist, never typed from a feeling.
- **Assuming the API lives in `docs/`.** Write where the project's API source is; a contract in the change folder that nobody's generator reads is a second, drifting truth.
- **Plugin defaults over the project's conventions.** An existing API in camelCase with `/v2` stays camelCase with `/v2`.
- **Bootstrapping `.claude/rules/openapi.md` and forgetting to tell the user.** Report it when it happens — the user owns that file from then on.
- **Error responses from the PRD only.** PRD lists happy + a couple of errors; the §6 sequences hold the authorization and concurrent-state branches. Skipping them leaves blind spots.
- **Inventing a field** with no origin in any input, or **silently dropping** one that left `data-model.md` (keep it with a `# stale` note and surface it — the human decides).
- **Stack-specific schema or error names.** Schemas use the domain language from `data-model.md`; error codes are the neutral `module.error_name` convention — not a Go/TS/Python idiom and not tied to any driver's error type.
- **Free-text errors** (`{"error": "failed"}`), `?v=2` query versioning, `nullable: true` (3.0 style — use `type: [string, null]`), offset pagination, or real PII in examples.
- **Re-deriving the interface kind when `architecture-design` already declared it.** `target_surfaces` in `sad.md` is the primary signal — read it; the `system/` architecture derivation is the **fallback only** when the SAD/field is absent. Silently re-inferring HTTP-vs-events on every run is the double-derivation this skill's surface-awareness removes.
- **Hiding scenario B as if it were complete.** Scenario B is a valid state, not a half-baked one. `unresolved_origins` must be visible. Pretending the contract is fully typed when it isn't sets the team up for silent drift when the model arrives.

## Sources of best practices

- **Microsoft REST API Guidelines** — https://github.com/microsoft/api-guidelines. Error shape with machine-readable `code`, URL versioning, `BearerAuth` default.
- **Google AIP (API Improvement Proposals)** — https://google.aip.dev/. Resource-oriented paths, snake_case field names, domain-namespaced error codes.
- **Zalando RESTful API Guidelines** — https://opensource.zalando.com/restful-api-guidelines/. Cursor pagination via next-link, JSON-only responses, snake_case JSON.
- **OpenAPI 3.1 specification** — https://spec.openapis.org/oas/v3.1.0. Full JSON Schema 2020-12 compatibility.

## References & templates

- [`../_shared/surfaces.md`](../_shared/surfaces.md) — the declared `target_surfaces` (read from `sad.md`) pick the contract form; this skill reads, never re-derives.
- [`../_shared/size-matrix.md`](../_shared/size-matrix.md) — MVP (one resource, events only if async) vs Full surface depth.
- [`../_shared/handoff.md`](../_shared/handoff.md) — stage-handoff block format.
- [`./references/drift-check.md`](./references/drift-check.md) — report shape: verdict rules, field-origins table, 5-point drift checklist, deferrals, reconcile semantics, conflict table.
- [`./templates/rules-openapi-baseline.md`](./templates/rules-openapi-baseline.md) — baseline `.claude/rules/openapi.md` copied at step 2 when missing (HTTP path).
- [`./templates/openapi.yaml`](./templates/openapi.yaml) — OpenAPI 3.1 scaffold: `BearerAuth`, cursor page wrapper, `{code, message, details?}` Error schema.
- [`./templates/events.md`](./templates/events.md) — async event-contract scaffold (producer / consumers / payload / retry / DLQ).
- [`./templates/cli.md`](./templates/cli.md) — CLI surface contract scaffold (commands / flags / exit codes).
- [`./templates/public-api.md`](./templates/public-api.md) — library/SDK public-API contract scaffold (public signatures / types).
