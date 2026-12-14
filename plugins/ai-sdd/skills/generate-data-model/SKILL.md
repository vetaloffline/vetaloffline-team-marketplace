---
name: generate-data-model
model: inherit
effort: medium
agents: [explorer]
description: >-
  Use to design the data model AND generate the actual forward + rollback
  migrations in one pass — shippable migrations, not a plan. Greenfield-first: reads
  PRD §5 (entity acceptance criteria) + sad.md §5 building blocks + the §6 sequence diagrams,
  then writes docs/changes/{id}/data-model.md plus forward + rollback migrations
  (paired *.up.sql / *.down.sql by default, or the format .claude/rules/migrations.md
  sets) STAGED under docs/changes/{id}/migrations/ (NOT the live migrations/
  tree — implement-tasks promotes them when the feature is actually built) and an
  audit report. Brownfield delta via --mode brownfield; drift-only via --drift-only.
  Keeps opinionated DB conventions (created_at-only audit, hard delete,
  no CHECK/TRIGGER/business-default, SQL-first, timestamp-named idempotent migrations,
  "DB as dumb storage") unless the project's .claude/rules/migrations.md overrides them
  (read on every run). Hard-refuse if PRD.md or sad.md is missing. Triggers on
  "data model for {id}", "schema for {id}", "generate migrations for {id}",
  "DB design + migration", "/ai-sdd:generate-data-model {id}", "модель даних для {id}",
  "схема для {id}", "згенеруй міграції".
  Triggers: /ai-sdd:generate-data-model {id}. Output: docs/changes/{id}/data-model.md
  + staged docs/changes/{id}/migrations/.
triggers:
  - /ai-sdd:generate-data-model
  - "data model for"
  - "schema for"
  - "generate migrations for"
  - "DB design + migration"
  - "модель даних для"
  - "схема для"
  - "згенеруй міграції"
stage: "07"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: generate-data-model

End-to-end runner for the persistence cut: data model + migrations + drift check in one pass. Greenfield-first by default; brownfield delta as `--mode brownfield`. Output is **shippable** — full forward + rollback migrations (`.up.sql` + `.down.sql` by default, or the project's format per `.claude/rules/migrations.md`), not a plan — but **staged under `docs/changes/<id>/migrations/`, never written into the live `migrations/` tree.** `implement-tasks` **promotes** the staged migrations into the repo's live `migrations/` (with the real timestamp / sequence value the convention assigns at promote-time) only when the feature is actually being built. This is deliberate: `generate-data-model` is a design stage several steps before `implement-tasks`, so a stray `migrate up` (a teammate's loop, CI, a deploy) must not be able to apply a half-designed schema to a real database.

**«Not now».** When the user puts off something this skill raised, it goes to `<change>/_todo/` and the skill carries on → [`../_shared/todo.md`](../_shared/todo.md).

**External facts.** A library, framework, protocol or service API, syntax, version or default comes from its current docs, not from memory: Context7 when installed, otherwise the vendor's official docs via WebSearch / WebFetch; when Context7 is missing and `docs_lookup` is `ask`, offer it once before dispatching agents; cite the source → [`../_shared/external-facts.md`](../_shared/external-facts.md).

## Why this differs from a pure mirror

Unlike the rest of the SDLC toolkit, `generate-data-model` is a **deliberate partial mirror**. It **keeps an opinionated set of DB defaults** — `created_at`-only audit columns, hard delete, no `CHECK` / `TRIGGER` / business `DEFAULT`, SQL-first migrations, timestamp-prefixed idempotent filenames, "DB as dumb storage" — and does **not** adopt the upstream stack-agnostic "detect-and-follow the repo's DB philosophy" stance: it never *infers* an override from the existing code. A project states its own conventions explicitly in `.claude/rules/migrations.md`, which the skill reads on every run and which overrides any default it covers (the same mechanism `api-forge` uses for `.claude/rules/openapi.md`). From the upstream pipeline it borrows only **three** mechanisms: (1) **staged migrations** written to the change folder (`<change>/migrations/[<project>/]`) and promoted later by `implement-tasks`; (2) a **drift-check** that keeps the data model in sync with PRD + SAD; (3) **reading `docs/system/services/<project>/architecture.md`** as the convention source for where persistence + migrations live.

## Owner

Backend Lead.

## When to use

- "data model for <id>", "schema for <id>", "generate migrations for <id>".
- After PRD + sad.md (§5 building blocks) + at least the critical sequences exist. Run after `complete-sequence-diagrams` so the skill knows every table the runtime needs.
- `/ai-sdd:generate-data-model <id>` — explicit invocation.
- `/ai-sdd:generate-data-model <id> --mode brownfield` — analyze existing `migrations/` and propose a delta.
- `/ai-sdd:generate-data-model <id> --drift-only` — just compare the domain layer against the current schema; no generation.
- Skip if `data-model.md` exists AND every entity in it has a corresponding staged migration (pair, or file in the project's format).

## Inputs

- `<id>` — the change, resolved per [`../_shared/docs-layout.md`](../_shared/docs-layout.md). `<change>` = `docs/changes/<id>/` — or the same path in the change's **docs worktree** when it has one: look there first (`git -C <docs repo> worktree list`; [`worktrees.md`](../_shared/worktrees.md) §Finding the change).
- **Gate (hard refuse if missing):**
  - `<change>/PRD.md` — entities live in §4 user-story acceptance criteria (a bug PRD: the fix decision and its AC).
  - `<change>/sad.md` — §5 building blocks (which component owns which data) and §8 cross-cutting concepts give the initial entities and relationships. **Bug exception:** a bug whose fix changed no structure has no `sad.md` — then the PRD's fix decision is the only source and the run is brownfield.
  - If a required one is missing: STOP, suggest `ai-sdd:write-prd <id>` / `ai-sdd:fix <id>` or `ai-sdd:architecture-design <id>`.
- For every **existing** `touches:` feature: its `docs/system/…/data-model.md` — which tables it owns, its invariants, why its indexes exist, record lifecycle. An existing feature makes the run **brownfield** for its tables (ALTERs only), and a change must not break an invariant written there without saying so in `data-model.md` §Invariants.
- **Which project's database.** Each entity belongs to one `touches:` project; its live migrations tree is in that project's repo (`projects.<name>.repo`, [`../_shared/docs-layout.md`](../_shared/docs-layout.md) §Projects and repos) — read in the change's checkout of it (its worktree when `change.md` has `worktrees:`, [`../_shared/worktrees.md`](../_shared/worktrees.md)). An `explorer` dispatch names that checkout as an absolute path ([`../_shared/agent-roster.md`](../_shared/agent-roster.md) §Directories). A change with schema work in several projects stages each project's migrations in its own subfolder (`<change>/migrations/<project>/`).
- Optional: the sequence diagrams in `sad.md §6` — each `writes/reads <entity>` note is an index candidate (one index per query, justified).
- Optional: the domain layer (`internal/modules/<...>/domain/*` or stack-equivalent) — drift detection only.
- **Convention source (borrowed mechanism):** `docs/system/services/<project>/architecture.md` of the owning project (from `ai-sdd:map-architecture`) — read its §Conventions → Migrations bullet and §Datastores to learn **where** the live `migrations/` tree lives and **which migration tool** the repo uses, instead of re-scanning from scratch. The map gives module layout + migration location; it does not override the DB defaults below — only `.claude/rules/migrations.md` does (protocol step 2). For **drift detection** specifically, `explorer` still reads the **actual domain layer** (the map gives layout; drift needs the real struct/field source). Re-scan only if the map is absent or stale.

## Defaults (the opinionated default set — NOT auto-detected; `.claude/rules/migrations.md` overrides)

These defaults are baked into the skill and into the baseline `.claude/rules/migrations.md` the skill writes on first run. They are **opinionated and intentional** — the skill does not infer a different DB philosophy from the existing code. **If `.claude/rules/migrations.md` exists, it is read on every run and any rule it states overrides the matching row below** — including the migration tool / file format (e.g. framework migration classes instead of raw `.up.sql` / `.down.sql`), filenames, PK strategy, audit columns, the `CHECK` / `TRIGGER` policy, delete strategy, and the form of seeds / fixtures; rows the file doesn't cover keep the default. The audit report records every override. The **effective rules** used by every step below = these defaults, overridden row by row by the rules file. A divergence between the effective rules and the repo's existing code is flagged in the report so the team can decide (and, if the code is right, write it into the rules file).

| Topic | Default | Why |
|---|---|---|
| Migration filename | `YYYYMMDDhhmmss_<verb>_<entity>.up.sql` (timestamp-prefixed) | Two parallel feature branches won't collide on `000034_`. |
| Idempotency in DDL | `CREATE TABLE IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS`, `ON CONFLICT DO NOTHING` for seeds | Re-running a partially-applied migration does not error. |
| Audit columns | `created_at TIMESTAMPTZ NOT NULL DEFAULT now()` only — **no `updated_at`** | Immutable-first: `updated_at` is opt-in per entity, only when the entity is genuinely mutable AND the PRD requires it. Otherwise changes go through an audit table or event log. |
| Delete strategy | Hard delete (+ audit table if business requires history) | No `deleted_at`, no status-column for delete. DB stays simple; history is a separate concern. |
| PK | UUID v7, generated app-side | Cursor pagination, no insert-sequence contention. |
| Naming | `plural snake_case` (`users`, `goal_progress`) | Postgres community standard. |
| Indexes | One per real query (from the sequences). Existing-table → `CREATE INDEX CONCURRENTLY` always. | Each index has a write cost; `CONCURRENTLY` avoids long write locks. |
| Migration authoring | **SQL-first** — raw `.up.sql` / `.down.sql`, no ORM / no migration DSL | The migration is the contract; it reads as plain SQL. |
| Breaking changes | Auto-decompose to 3-step expand → backfill → contract | Zero-downtime by default. |
| New NOT NULL on existing table | Auto-decompose: add nullable → backfill → set NOT NULL | Default zero-downtime path. |
| String columns | `VARCHAR(N)` bounded; `TEXT` only for URLs / long descriptions | Schema-as-documentation; bounds drive validation. |
| JSONB | Only for semantically opaque payload (settings, metadata, polymorphic `block.payload`) | Structured fields → first-class columns. |
| Forbidden | `CHECK`, `TRIGGER`, `DEFAULT '<business value>'`, sequence-as-PK | "DB as dumb storage" — business logic lives in code, only UNIQUE / NOT NULL / FK / indexes / `DEFAULT now()` for timestamps. |
| Multi-DB (replica, sharding) | Out of scope | Single-DB only. |
| Partitioning, materialized views | Out of scope | Perf optimization, not contract. |

## Protocol

1. **Prereq check (hard).** `test -f <change>/PRD.md && test -f <change>/sad.md` (bug without a structure change: PRD only) → exit ≠ 0 = refuse with a pointer to which prereq is missing.

2. **Rules: read or bootstrap.** Look for `.claude/rules/migrations.md` in the repo root — and, when the live migrations tree sits in a nested code repo with its own `.git` (location per the project's `docs/system/services/<project>/architecture.md` and `projects.<name>.repo`, step 3), in that repo too. If none exists, copy [`./templates/rules-migrations-baseline.md`](./templates/rules-migrations-baseline.md) → `.claude/rules/migrations.md` (repo root) and tell the user «I wrote a baseline rules file; edit it if your team disagrees with any default.» Reporting this bootstrap is mandatory. If a file exists, read it — a team edit there overrides the Defaults table above (migration tool / file format, filenames, PK, audit columns, `CHECK` / `TRIGGER` policy, delete strategy, seeds / fixtures form, …), and the audit report records each deviation; when both exist, the code repo's file wins on any row both cover. Steps 6–14 apply the resulting **effective rules**.

3. **Read the architecture map for migration location (borrowed mechanism — read-only).** Read the owning project's `docs/system/services/<project>/architecture.md` (from `ai-sdd:map-architecture`) **first** — its §Conventions → Migrations bullet and §Datastores tell you **where the live `migrations/` tree lives** and **which migration tool** the repo uses (e.g. golang-migrate's transaction-per-file wrapper). This is a **promote-time hint** for `implement-tasks`, not a license to write into the live tree here. The map also gives module layout, saving a re-scan. **The map does not override the effective rules from step 2** — if the repo's existing convention differs from them (e.g. it uses sequential filenames or `updated_at` and the rules file doesn't say so), apply the effective rules and **flag the divergence in the audit report** so the team can decide. Re-scan with `explorer` only if the map is absent or stale.

4. **Read prereqs in this order:**
   a. PRD §5 — extract entity candidates from acceptance criteria (a bug PRD: §4 fix decision + §5 AC).
   b. sad.md §5 / §8 — which building block owns which data, relationships named there (may be thin).
   c. `sad.md §6` sequences — each `Note over API, DB: writes <table.column>` becomes a query requirement → an index candidate.
   d. (Optional) the domain layer (`internal/modules/<...>/domain/*` or stack-equivalent) — if present, build a struct-vs-DDL map for drift detection (the `explorer` agent reads the real source).
   e. (Brownfield only) the live migrations (`migrations/*.up.sql`, or the project's migration files per the rules file) — parse the current schema **offline** (no live DB connection).

5. **Aggregate roots.** Ask the user (or infer from PRD acceptance criteria): which aggregate roots own what? Lessons aggregate ContentBlocks; Tenant aggregates QuotaConfig. Without explicit aggregates the FK graph turns into a hairball.

6. **PK strategy.** UUID v7 app-side by default (the default), or the PK strategy the rules file sets. Confirm with the user only if a PRD acceptance criterion demands a different PK (e.g. a lookup slug as PK).

7. **Columns + constraints** per entity, applying the effective rules (the defaults below, unless the rules file says otherwise):
   - `VARCHAR(N)` for bounded strings (choose N from PRD validation, e.g. `title: maxLength: 200` → `VARCHAR(200)`); `TEXT` only for long descriptions / URLs.
   - `JSONB` only for opaque payloads (one-line justification in the `Notes` column).
   - `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`. **No `updated_at`** unless the entity is genuinely mutable AND the PRD requires it (surface this explicitly — never add `updated_at` silently).
   - **No `CHECK`, no `TRIGGER`, no business `DEFAULT`** — UNIQUE / NOT NULL / FK / `DEFAULT now()` only.
   - `<!-- TBD -->` where honestly undecided.

8. **Indexes per query.** Each sequence note `writes/reads <table.column>` becomes one index candidate; discard candidates with no concrete query; print a "Query it serves" justification column. No "just in case" indexes.

9. **Write `docs/changes/<id>/data-model.md`** from [`./templates/data-model.md`](./templates/data-model.md):
   - ER Mermaid diagram (manual layout — a clean ordered block, not auto-generated).
   - One entity table per aggregate.
   - Indexes table with `Query it serves` filled.
   **Validate the `erDiagram` per [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md)** (render-parse with `mmdc` if available, else the structural lint — valid cardinality glyphs + `type name` attribute lines; fix before continuing — never commit a broken diagram).

10. **Generate migration files — STAGED in the change folder, never the live tree (borrowed mechanism).** Write them into **`<change>/migrations/`** (**`<change>/migrations/<project>/`** when several projects get schema work) in the **project's migration format** — by default a `.up.sql` + `.down.sql` pair with a **feature-local timestamp-prefixed** name (`<YYYYMMDDhhmmss>_create_<entity>.up.sql` + matching `.down.sql`); if the rules file sets another tool / format (e.g. one framework migration class per change with both directions in it), use that format, its file extension and its naming, keeping a feature-local timestamp prefix (or the format's own ordering) that preserves intra-feature order. Each migration — a pair, or one file carrying both directions — is full and shippable and follows the effective rules; only the **location** differs from a live migration. **Never write into the repo's live `migrations/` tree here.** `implement-tasks` **promotes** these staged migrations into the live tree (re-stamping the timestamp at promote-time so the live sequence stays correct, in feature-local order) when it runs the migration task. The content rules (defaults shown; the rules file overrides):
    - **Greenfield (default):** one create-`<entity>` migration (`.up.sql` + `.down.sql`, or the project format) per entity (or per small aggregate). `CREATE TABLE IF NOT EXISTS` / `CREATE INDEX IF NOT EXISTS` everywhere; `ON CONFLICT DO NOTHING` on seeds.
    - **Brownfield (`--mode brownfield`):** diff vs the parsed existing schema; produce ALTERs only.
    - **Existing-table `CREATE INDEX`:** use `CONCURRENTLY` AND warn that the file must contain only that one statement if your migration tool wraps each file in a transaction (e.g. golang-migrate).
    - **New NOT NULL on existing table / rename / drop:** emit the 3-step expand → backfill → contract sequence (separate timestamp-named files); the user reviews the backfill SQL.

11. **Seeds (3 buckets)** — defaults below; if the rules file sets another form for seeds / fixtures (e.g. seeder classes, factories in a given place), follow it.
    - **Bootstrap** (admin user, default org) → first migration `<timestamp>_bootstrap_<thing>.up.sql`, deterministic hardcoded UUID v7 (e.g. `00000000-0000-7000-8000-000000000001`).
    - **Lookup data** (statuses, currencies, rating scales) → separate migration `<timestamp>_seed_<table>.up.sql` with `INSERT ... ON CONFLICT DO NOTHING` (idempotent — re-runs are safe).
    - **Test fixtures** → **NOT** in `migrations/`. Generate them in the form the repo uses (factory functions in `internal/testfixtures/<entity>` or stack-equivalent), documented under "Test fixtures" in `data-model.md`.
    - **PII guard (hard):** no real-looking email / name / phone in any seed — use `admin@example.test`, `user-<uuid>@example.test`, `Test User`.

12. **Drift detection (always; `--drift-only` short-circuits to here) — borrowed mechanism, keeping the model in sync with PRD + SAD.** Two checks:
    - **Schema-vs-source drift:** if the domain layer exists, map each field to a column and report `field-without-column` / `column-without-field` / `type-mismatch` / `nullability-mismatch`; **auto-propose fix migrations** under `docs/changes/<id>/migrations/[<project>/]_drift/` (never promoted by `implement-tasks`) (staged, in the same project format as step 10, for the user to review — same staging discipline as the main migrations).
    - **Model-vs-spec drift:** cross-check `data-model.md` against PRD §5 entity acceptance criteria + `sad.md` §5 building blocks — flag any entity/relationship in the PRD/SAD with no table, and any table with no PRD/SAD origin. Record both in the audit report.

13. **Breaking changes — 3-step decomposition.** If a rename / drop / re-type is described:
    - Phase 1: add the new column nullable + dual-write from **app code** (not a DB trigger — DB stays dumb).
    - Phase 2: batched backfill script (ETA + resumability — write a one-page `backfill-<column>.md` companion).
    - Phase 3: drop the old column. Each phase = separate staged migration file = separate PR = separate deploy.

14. **Self-check (4 mandatory, against the effective rules).** For every staged file:
    - **Naming.** `plural snake_case` tables, `<timestamp>_<verb>_<entity>` filenames (or the naming the rules file sets).
    - **Rollback reversibility.** The down direction (`.down.sql`, or the format's down part) reverses the up: every CREATE has a matching DROP; every ADD COLUMN a DROP COLUMN; every CREATE INDEX a DROP INDEX.
    - **FK indexes.** Every `REFERENCES other_table(id)` (or the format's FK declaration) has an index on the FK column — unless the rules file says the tool / DB creates it.
    - **Forbidden features.** Grep for `CHECK (`, `CREATE TRIGGER`, `DEFAULT '` followed by a non-`now()` business literal (or their equivalents in the project format) — minus whatever the rules file explicitly allows. Fail with line numbers.
    Any failure → fix or surface to the user (no silent commit).

15. **Audit report** `docs/changes/<id>/_audit/data-model-<date>.md`:
    - **Rules file:** `.claude/rules/migrations.md` bootstrapped | already present — read, with the list of Defaults rows it overrides (or «no overrides»).
    - **Generated files:** the **staged** migration paths (their `docs/changes/<id>/migrations/<timestamp>_*` paths) + `data-model.md`. State plainly: «migrations are **staged** — not yet in the live `migrations/` tree; `implement-tasks` promotes them (re-stamping the timestamp at promote-time)».
    - **Convention divergences:** where the effective rules differ from the repo's existing convention (e.g. «your repo uses sequential `000003_*` naming; I wrote timestamps per the default — see the Defaults table; if sequential is intended, say so in `.claude/rules/migrations.md`» or «repo has `updated_at` elsewhere; this feature is immutable so I omitted it»).
    - **Drift findings:** schema-vs-source (with `_drift/` proposals) + model-vs-spec.
    - **Breaking changes decomposed:** any 3-step sequence generated.
    - **TBDs:** every `<!-- TBD -->` in `data-model.md` with file:line.

16. **Propose commit + handoff.** Commit `docs(<id>): data model + staged migrations` on the change's docs branch. Then **emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) — *What I did* (the design doc + the staged migrations, plus the staged-not-live note) + *Review* (`docs/changes/<id>/data-model.md`, staged `docs/changes/<id>/migrations/`) + *Run next* (`/ai-sdd:api-forge <id>`; a bug whose PRD §4 route impact says «Contract: no» → `/ai-sdd:break-tasks <id>`), then the next / `/clear` / other question (handoff §Continue).

## Questions for discussion

- Aggregate roots — what owns what?
- Where does the user explicitly want `updated_at` (overriding the immutable-first default)? Surfacing this is mandatory; the skill never adds `updated_at` silently.
- Soft delete or hard delete + audit? Hard delete is the default; the skill needs an explicit override.
- Indexes — any "just in case" the user wants despite no concrete query?
- JSONB usage — confirm each candidate column.
- For breaking changes — does the user accept 3-step decomposition, or is there a maintenance window?

## Definition of Done

- `data-model.md` exists with ER + every entity + every index carrying a query justification; the `erDiagram` parses.
- For every entity/change, a migration with both directions exists **under `docs/changes/<id>/migrations/`** (staged; a `.up.sql` + `.down.sql` pair with timestamp-prefixed names by default, or the project's format) — **nothing was written into the live `migrations/` tree** (that's `implement-tasks`'s promotion step). It follows the effective rules: the defaults (SQL-first, idempotent, `created_at`-only, hard delete, no `CHECK`/`TRIGGER`/business-`DEFAULT`) as overridden by `.claude/rules/migrations.md`.
- `.claude/rules/migrations.md` exists (bootstrapped and reported, or already there and read); the audit report lists the rows it overrides.
- All 4 self-checks pass (naming, down reversibility, FK indexes, forbidden features).
- Audit report written (with the staged paths + the promote-time note); drift report (schema-vs-source under `_drift/`, plus model-vs-spec) if drift was detected.

## Anti-patterns

The DB-convention items below restate the defaults; a rule in `.claude/rules/migrations.md` that explicitly allows one of them takes precedence.

- **Writing the migration into the live `migrations/` tree at design time.** That drops a half-designed, runnable schema where a stray `migrate up` (CI, a teammate's loop, a deploy) can apply it before the feature is built or reviewed — and grabs a sequence slot early. Stage under `docs/changes/<id>/migrations/`; `implement-tasks` promotes it (re-stamped) when the code that needs it is actually being written.
- **Business defaults in DB** (`DEFAULT 'pending'`). Only `DEFAULT now()` for timestamps; the rest in app code.
- **CHECK constraints on business invariants / triggers / stored procedures.** Business logic lives in code; DB stays dumb.
- **Index "just in case" without a concrete query.** Each index costs write performance.
- **TEXT for everything.** Bounded strings → `VARCHAR(N)`.
- **PK from a DB sequence.** Default UUID v7 from app — no blocking on insert sequence.
- **Adding `updated_at` silently.** Immutable-first; `updated_at` is opt-in per entity, surfaced and justified.
- **One mega-migration with 5 ALTERs.** Rollback becomes all-or-nothing. Split.
- **DROP COLUMN before deploying new code.** Breaks running pods between phases. Always 3-step.
- **Real-looking PII in seeds** (Gmail / .ua emails). Use `example.test`.
- **Sequential migration filenames** (unless the rules file sets them). Two parallel feature branches collide on `000034_`. Use timestamps.
- **Switching to an ORM / migration DSL on your own.** SQL-first — the `.up.sql` / `.down.sql` is the contract, unless `.claude/rules/migrations.md` names another tool / format; then that format is the contract.
- **Ignoring an existing `.claude/rules/migrations.md`.** It is the team's override of the Defaults table — read it on every run, apply it, and list the overrides in the audit report.
- **Live DB introspection without an offline parse fallback.** CI has no DB credentials; parse the migration files.
- **Bootstrapping `rules/migrations.md` and forgetting to tell the user.** Report it when it happens.

## Templates

→ [`./templates/data-model.md`](./templates/data-model.md) — output structure for the design doc.
→ [`./templates/rules-migrations-baseline.md`](./templates/rules-migrations-baseline.md) — baseline `.claude/rules/migrations.md` copied at step 2 when missing (an existing file is read instead).
→ [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md) — validate the `erDiagram` after writing it.
→ [`../_shared/handoff.md`](../_shared/handoff.md) — the stage-handoff block emitted at the end (step 16).

## Example invocation

> **User:** "data model for course-lesson-mvp"
>
> **Skill behavior:**
> 1. `test -f docs/changes/2026-05-23-feature-course-lesson-mvp/PRD.md && test -f …/sad.md` → OK. `touches: [lessons/content/lesson]` is a new feature → greenfield; project `lessons` → repo `api` (from `projects:`).
> 2. `.claude/rules/migrations.md` missing → bootstrapped from baseline. Reported to user.
> 3. Reads `docs/system/services/lessons/architecture.md` §Conventions → Migrations → live tree is `api/migrations/`, tool is golang-migrate (transaction-per-file). Records this as a promote-time hint; does NOT write there.
> 4. Reads PRD §5 (entities: Lesson, ContentBlock, MediaBlob, AuditEvent), sad.md §5 (content service owns Lesson ||--o{ ContentBlock), §6 sequences (5 flows — index on `lessons.course_id` for listLessons; on `content_blocks.lesson_id` for getLesson with blocks).
> 5. Aggregate roots: Lesson aggregates ContentBlock; MediaBlob is referenced (signed URL in `block.payload`).
> 6. PK: UUID v7 app-side.
> 7. Types: `title VARCHAR(200)` (from PRD AC `maxLength: 200`), `slug VARCHAR(120) UNIQUE(course_id, slug)`, `status VARCHAR(32)` (enum-in-app), `block.payload JSONB` (polymorphic — ADR-0001), `published_at TIMESTAMPTZ NULL`, all `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`. No `updated_at`. No `CHECK`/`TRIGGER`.
> 8. Indexes: `idx_lessons_course_id` (listLessons), `idx_blocks_lesson_id` (getLesson), `idx_lessons_published_per_course WHERE status='published'` (partial — listPublishedLessons from US-4).
> 9. Writes `docs/changes/2026-05-23-feature-course-lesson-mvp/data-model.md` (ER + 3 entity tables + indexes table). `erDiagram` validated per mermaid-check.
> 10. Writes 4 staged migration pairs under `docs/changes/2026-05-23-feature-course-lesson-mvp/migrations/`: `20260523120000_create_lessons.up.sql`/`.down.sql`, `20260523120001_create_content_blocks.{up,down}.sql`, `20260523120002_create_media_blobs.{up,down}.sql`, `20260523120003_create_audit_events.{up,down}.sql`. All idempotent. **Nothing written into `api/migrations/`** — `implement-tasks` promotes these later.
> 11. Seeds: none required. Test fixtures: writes `api/internal/testfixtures/lesson.go` with `NewLesson`, `NewContentBlock` factories. PII guard satisfied.
> 12. Drift: domain structs not yet written → schema-vs-source skipped; model-vs-spec → all 4 PRD entities have a table, no orphan tables.
> 13. No breaking changes (greenfield).
> 14. Self-check: 4/4 pass — naming OK, every `.down` reverses its `.up`, FK indexes present (`idx_blocks_lesson_id`), no forbidden features.
> 15. Audit report `_audit/data-model-2026-05-23.md`: lists the **staged** migration paths; notes «staged, not live — `implement-tasks` promotes»; flags «timestamp naming differs from the repo's existing sequential `000003_seed_admin.up.sql` — the default, see Defaults table»; no drift; 1 TBD (`block.payload` marked `<!-- TBD: lock with ADR-0001 -->`).
> 16. Commit `docs(2026-05-23-feature-course-lesson-mvp): data model + staged migrations`; emits the stage-handoff block → next `/ai-sdd:api-forge 2026-05-23-feature-course-lesson-mvp`.
>
> **Variant — rules file present.** Had `.claude/rules/migrations.md` already said «framework migration classes, one file per change with `up()` / `down()`; `updated_at` on every table», step 2 reads it and reports both overrides; step 7 adds `updated_at`; step 10 stages `<timestamp>_create_lessons.<ext>` files in that format instead of `.up.sql` / `.down.sql` pairs; step 14 checks each `down()` against its `up()`; step 15 lists the two overrides under «Rules file».
