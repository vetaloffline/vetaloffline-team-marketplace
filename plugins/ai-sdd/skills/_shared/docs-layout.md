# Docs layout — `system/` + `changes/` (the path contract)

> **Reference-only.** Not a skill. This is the single source of truth for **where every artifact
> lives** and **how a skill finds the change it works on**. Skills keep a one-line pointer here and
> never hard-code a different path. If a skill and this file disagree, this file wins.

## TL;DR

- `docs/system/` — **how the product works now**. Living, always current, organised by project
  (`system/services/<project>/`) → domain → feature. Updated in the change's branch and merged together with the code.
- `docs/changes/<id>/` — **one folder per task** (feature or bug) with its whole history: brief, PRD,
  design, tasks, review. Written while the task runs; never read to learn how a feature works.
- Every pipeline skill takes a change `<id>`, reads `changes/<id>/change.md` first, and refuses to
  run without it (→ `/ai-sdd:start-change`).
- A feature goes through two stages: the **product stage** (the PM, one docs branch, no technical
  questions) and the **development stage** (`take-task` creates the branches in every repo) — see
  §Product stage and development stage.
- ADRs and glossary terms go **straight into `system/`** (in the change's branch). Everything else
  living reaches `system/` through `/ai-sdd:sync` before the MR.
- With `worktrees: true` a change lives in its own git worktrees (`<repo>/.claude/worktrees/<name>/`)
  instead of branches switched in the main checkouts; every skill works in the change's **checkout**
  of each repo — [`worktrees.md`](./worktrees.md).

## Where `docs/` is

`docs_root` in `.claude/ai-sdd.local.md` (default `docs`), relative to the workspace root — the
folder Claude runs in. Two workspace shapes, same tree:

| Shape | Workspace root | `docs/` | Code |
|---|---|---|---|
| **Single repo** | the repo | a folder in the repo | the same repo |
| **Workspace** | a folder holding several repos | its own git repo (`docs/.git`) | nested repos, each its own `.git` |

With `worktrees: true`, a change that has a docs worktree keeps its folder there — `<change>` is
`<docs worktree>/<docs_root>/changes/<id>/` ([`worktrees.md`](./worktrees.md) §The checkout rule).

Below, every path is relative to `docs_root`. **In every skill, a path written as `docs/…` means `<docs_root>/…`** — with `docs_root: documentation`, `docs/changes/<id>/` is `documentation/changes/<id>/`. `<change>` always means `<docs_root>/changes/<id>/`.

## The tree

```
README.md                      how to read docs/: parts, levels, precedence (code → system/ → changes/) — stub by map-architecture
roadmap.md                     development plans only, one section per product (Now / Next / Later), kept by hand via the roadmap skill
system/                        HOW IT WORKS NOW
  README.md                    map: projects → domains, who owns which data
  architecture.md              how the projects work together (C4 system + containers, interactions)
  CONTEXT.md                   glossary shared by all projects
  design-system.md             UI projects: the shared design system — library repo and version, tokens, components, rules, exceptions per project (created by sync with the first entry; until then §Frontend of a project's architecture.md is the source)
  adr/                         decisions that bind several projects
  services/                    one folder per project (code repo); keeps them apart from system-level files
    <project>/                 always present, even with a single project
      README.md                what the project does, its domains, which projects it talks to
      CONTEXT.md               project glossary
      architecture.md          components, configuration, cross-cutting mechanisms, tech debt
      adr/                     project-wide decisions
      contracts/openapi.yaml   only when the project's API mode is `docs` (see api-forge)
      domains/
        <domain>/              level 2
          README.md, CONTEXT.md
          [<subdomain>/]       level 3, only once the domain has ≥2 groups of features
            <feature>/         level 3 or 4 — a folder holding spec.md is a feature
              README.md        what it does, boundaries, entry points, owned data (≤ ~30 lines)
              spec.md          user stories, AC (Given/When/Then, numbered), limits, NFR, open questions
              architecture.md  sequence flows (happy + error), transactions, external calls, risks
              data-model.md    ownership, invariants, non-obvious indexes, record lifecycle
              contracts/events.md events/messages this feature sends to others
              adr/             decisions local to this feature
              history.md       one row per change that touched the feature
changes/                       THE TASK LOG, flat, one folder per task
  <YYYY-MM-DD>-<type>-<slug>/
    change.md                  the task passport (below)
    .size                      XS…XL
    idea-brief.md              feature only: where the task came from
    PRD.md                     requirements (feature) or investigation + fix decision (bug)
    sad.md                     design of the change, incl. §6 sequence flows
    data-model.md              full design of the data change
    migrations/[<project>/]    staged migrations, promoted into the code repo by implement-tasks
    contracts/[<project>/]     API draft (openapi.yaml), events.md, cli.md, public-api.md; api-sync-report.md at contracts/
                               — the <project>/ level appears when several projects of the change have contracts
    design-spec.md, design/    UI spec, links to mock-ups, a few key screenshots
    tasks/                     _epic.md, <task-slug>.md per task (ids T1…TN; E1… fix tasks from e2e), tasks.json, tracker.md
    test-plan.md               AC → tests, e2e scenario texts (or inline in PRD.md for XS/S)
    _review/                   review reports, verify-ui evidence, e2e-<date>.md, security-review-<date>.md
    _todo/                     what the user put off, one file per item (→ todo.md); close-change moves it to backlog/
    _audit/, _diagrams/        data-model audit, rendered diagrams
    CHANGELOG.md               written by ship-feature (the PR description goes straight into the PR, never into a file)
backlog/                       found but not taken: BL-NNNN-<slug>.md + README.md (format → todo.md)
```

**Never in `system/`:** drafts, alternatives, tasks, reviews (→ `changes/`); a retelling of the code
— file maps, column lists, generated API listings (Claude reads those from the code).

## Feature ids and `touches:`

A feature id is its path from the project **without** `domains/`:
`<project>/<domain>/[<subdomain>/]<feature>` → folder `system/services/<project>/domains/<domain>/…/<feature>/`.
Skills add `services/` and `domains/` themselves — neither is part of the id. Max depth is 4 (project = 1).
Example: `api/billing/invoices` → `system/services/api/domains/billing/invoices/`.

`change.md` `touches:` lists the feature ids the change creates or modifies — across all projects.
A new feature appears in `touches:` before its folder exists; `sync` creates it.

## The change folder

**Id:** `<YYYY-MM-DD>-<type>-<slug>` — start date, `type` ∈ `feature | bug`, kebab-case `slug`
(refactors and small edits are `feature`). Example: `2026-11-05-feature-invoice-csv-export`.

**`change.md`** — written by `start-change`, the first file every pipeline skill reads:

```yaml
---
type: feature              # feature | bug
size:                      # XS…XL — filled by classify-size / write-prd (mirrors .size)
status: draft              # draft → product → ready-for-dev → in-progress → ready-for-mr → merged (bug: draft → in-progress → …)
touches:                   # feature ids, existing or new
  - <project>/<domain>/<feature>
ticket:                    # Jira key (PROJ-123) or GitHub issue (owner/repo#123), optional
epic:                      # tracker key of the parent epic (PROJ-100), optional; empty for a task with no epic
backlog:                   # backlog item id when the change was taken from backlog/ (optional)
branches:                  # repo folder path from the workspace root → branch; the docs repo by its folder path: `.` when it is the workspace root, `docs` only when it is a separate repo in docs/
  .: feature/invoice-csv-export
worktrees:                 # only with worktrees: true — repo path → this change's checkout (worktrees.md); absent = the repo itself
  .: .claude/worktrees/feature-invoice-csv-export
mr:                        # repo → MR/PR URL, filled by ship-feature (with pr_draft: early, a code repo's draft by implement-tasks first)
---
# <Title>

<One paragraph: what changes and why.>

Details: PRD.md, sad.md.

## Updated in system/
- [ ] (filled by sync)
```

**Status lifecycle**

| Status | Set by | Meaning |
|---|---|---|
| `draft` | `start-change` | captured — no branch, nothing committed |
| `product` | `start-change` when the PM starts it (features only) | one branch in the docs repo (`prd/…`); the PM writes the idea brief, PRD and UI spec — no technical questions |
| `ready-for-dev` | `clarify-prd` / `prepare-design-spec` on the PM's «hand over» | the PM branch is pushed and merged into the docs default branch; waiting for a developer |
| `in-progress` | `take-task` | development branches in the docs repo and in every code repo of `touches:` (each in its own worktree with `worktrees: true`) |
| `ready-for-mr` | `sync` | `system/` updated for every `touches:` feature |
| `merged` | `close-change` once every PR in `mr:` is merged (or the user by hand) | done |

## How a skill resolves its `<id>` argument (every pipeline skill, step 0)

0. **Where to look** — `changes/` of the docs checkout; with `worktrees: true` also `changes/` of every
   docs worktree, and a worktree hit wins ([`worktrees.md`](./worktrees.md) §Finding the change).
1. **Full id** (`2026-11-05-feature-invoice-csv-export`) → `changes/<id>/`.
2. **Bare slug** (`invoice-csv-export`) → glob `changes/*-<slug>/`: exactly one match → use it; several →
   `AskUserQuestion` to pick; none → step 4.
3. **No argument** → the change whose branch is checked out (match `branches:` against the current
   branch of the docs repo); none → list `in-progress` changes and ask.
4. **Not found** → refuse: «No change `<arg>`. Start one: `/ai-sdd:start-change <description>`».
5. **Status gate** (§Product stage and development stage):
   - a **product skill** (`interview`, `write-prd`, `clarify-prd`, `prepare-design-spec`) runs on
     `product` or `in-progress`; on `draft` → «Start the product stage: `/ai-sdd:start-change <id>`»;
     on `ready-for-dev` → «Handed over; to change the requirements reopen it: `/ai-sdd:start-change <id>`».
   - a **development skill** (every other pipeline skill) runs on `in-progress` (`sync` also on
     `ready-for-mr`); on `draft`, `product` or `ready-for-dev` → «Take it first: `/ai-sdd:take-task <id>`».
   - utilities (`fix-term`, `classify-size`, `decide-adr`) run on any status but `draft`.
   - `close-change` runs on `ready-for-mr` (with `mr:`) and `merged`, and without an id lists the
     `ready-for-mr` changes whose PRs are all merged instead of asking for one.
6. **Legacy layout** — if `docs/features/` exists, say once: «`docs/features/` is the old layout and
   is not read; this pipeline works in `docs/system/` + `docs/changes/`». Never read or write it.
   Likewise, if a project folder sits directly in `system/` (`system/<name>/domains/` or
   `system/<name>/architecture.md`, not under `services/`), say once: «`system/<name>/` is the
   0.2 layout; projects now live in `system/services/<name>/` — move them with `git mv` and fix the
   links» and **stop**: the skill does not run until no project folder sits directly in `system/`.
   It never writes into the old place and never creates `services/<name>/` next to it. This check
   runs in every skill that reads or writes `system/`, with or without an `<id>`.

Throughout this file and the skills, `<change>` means the resolved folder `changes/<id>/`.

## Where every artifact goes

| Artifact | Path | Written by |
|---|---|---|
| task passport | `<change>/change.md` | start-change (all fields, `product`; greenfield: interview), take-task (`in-progress`, `branches`, `worktrees`), clarify-prd / prepare-design-spec (`ready-for-dev`), fix (`touches`, `size`), classify-size / write-prd (`size`), api-forge / implement-tasks / e2e (`branches` for a repo added later), sync (checklist, `ready-for-mr`), ship-feature (`mr`), close-change (`merged`; removes the worktrees) |
| size | `<change>/.size` + `change.md` `size:` | classify-size, write-prd, fix |
| idea brief | `<change>/idea-brief.md` | interview |
| PRD (feature) | `<change>/PRD.md` | write-prd, clarify-prd |
| PRD (bug: investigation + fix decision) | `<change>/PRD.md` | fix, clarify-prd |
| SAD + sequence flows | `<change>/sad.md` | architecture-design, complete-sequence-diagrams (a bug without a SAD: a §6-only `sad.md`) |
| ADR | `adr/` of the narrowest scope it binds — feature, project or `system/adr/` | architecture-design, decide-adr, map-architecture (foundational) |
| glossary term | `CONTEXT.md` of the narrowest level that uses it — domain, project or `system/` | fix-term |
| data model + migrations | `<change>/data-model.md`, `<change>/migrations/[<project>/]` | generate-data-model |
| API contract | depends on the project's API mode — see `api-forge`; drafts in `<change>/contracts/[<project>/]openapi.yaml` | api-forge |
| events / CLI / library contract | `<change>/contracts/[<project>/]` | api-forge |
| UI spec | `<change>/design-spec.md`, `<change>/design/` | prepare-design-spec |
| tasks | `<change>/tasks/` (`tasks.json` read by implement-tasks) | break-tasks; map-architecture (foundation scaffold plan); e2e (fix tasks `E1…`) |
| test plan | `<change>/test-plan.md` or `PRD.md` `## Test plan` (XS/S) | plan-tests |
| review / UI evidence | `<change>/_review/` (`verify-ui/` screenshots; `security-review-<date>.md`) | review-feature, verify-ui, implement-tasks (verify-ui skip note), ship-feature (security review) |
| what the user put off | `<change>/_todo/<NN>-<slug>.md` → [`todo.md`](./todo.md) | any skill of the change, on the user's «not now» |
| backlog task | `backlog/BL-NNNN-<slug>.md` | close-change (from `_todo/`, without asking); start-change marks it taken |
| end-to-end scenarios | the suite(s) `e2e:` names (`repo` + `path` each), on the change's branch; report `<change>/_review/e2e-<date>.md` | e2e |
| changelog | `<change>/CHANGELOG.md` | ship-feature |
| architecture | `system/architecture.md` + `system/services/<project>/architecture.md` | map-architecture; sync (when a change alters them) |
| docs and level READMEs | `README.md` (docs), `system/README.md`, `system/services/<project>/README.md` | map-architecture (stubs); sync (new domains / features / projects) |
| design system | `system/design-system.md` | sync (from design-spec «New in design system») |
| living feature docs | `system/services/<project>/domains/…/<feature>/*` | sync |
| roadmap | `roadmap.md` — development plans, never written by the pipeline stages | roadmap |

**ADR numbering** — four digits, per `adr/` folder (`0001-<title>.md`). An ADR links back to the
change that accepted it (`Links: changes/<id>`). Accepted ADRs are never edited; a replaced one gets
`Superseded by …`.

## Commits

Every commit a skill makes for a change carries the trailer `SDLC-Change: <id>`, in every repo —
code (`<type>(<change-slug>): …`, plus `SDLC-Task` / `SDLC-AC`) and docs (`docs(<id>): …`) alike.
`ship-feature` and `check-pr` still select a repo's commits by the range `<default branch>..<change branch>`,
so a commit made by hand without the trailer is not lost.

## The foundation change (a new project)

A change with `touches: []` whose job is the project skeleton and its architecture — opened by
`interview` in greenfield mode, or by `start-change`. Two routes:

| Route | When | Stages |
|---|---|---|
| **from a template** | `scaffold` created the repo (a `t0: scaffold …` commit) | `scaffold` → `take-task <id>` → `map-architecture <id>` (scans the scaffolded repo, writes `system/`, foundational ADRs; no tasks) → `sync <id>` → `ship-feature <id>` |
| **from scratch** | an empty repo, no template | `take-task <id>` → `map-architecture <id>` (greenfield: foundation + scaffold `tasks.json`) → `implement-tasks <id>` → `review-feature <id>` (skeleton mode) → `sync <id>` → `ship-feature <id>` |

For a foundation change: tasks may name a project not in `touches:` (it only has to resolve to a repo);
`review-feature` checks the skeleton smoke test and the foundation conventions instead of a PRD trace;
`sync` only closes the change (the `system/` files `map-architecture` wrote go into the checklist);
`sync` and `ship-feature` require a review `PASS` only when the change has `tasks/tasks.json`.

## Product stage and development stage

A feature has two stages; its `status` says which one it is in. A bug has only the development stage
(`fix` investigates in the code).

| Stage | Status | Who | Branches | Skills |
|---|---|---|---|---|
| **product** | `product`, ends as `ready-for-dev` | the PM (product owner, also the designer) | one branch in the docs repo, `prd/<…>` (`start-change`) | `interview` → `write-prd` → `clarify-prd` → `prepare-design-spec` (UI); `fix-term`, `classify-size` |
| **development** | `in-progress` → `ready-for-mr` → `merged` | developers | the development branch in the docs repo and in every code repo of `touches:` (`take-task`; with `worktrees: true` each in its own worktree) | `architecture-design` or `fix` → … → `ship-feature`; after the merge `close-change` |

**No technical question in the product stage.** While `status: product` a skill never asks the user a
technical question: the PM cannot answer it. It records the question instead and moves on:

- in `PRD.md` §8 as `- [ ] <question>? — owner: development, due: architecture-design`;
- in `design-spec.md` §14 Open decisions with `owner: development`.

Technical means: a numeric NFR target and how it is measured; error, authorization and edge behaviour
beyond the business outcome; data, API, performance and security mechanisms; feasibility, effort and
technology; which route, component or code owns a UI element; anything read from the code. Business
questions stay with the PM: who, why, what outcome, what the user sees, what must never happen — in
business words. The PRD still carries AC of every coverage type, written as business outcomes; an NFR
whose number is unknown keeps its business need with `target: TBD — §8 (development)`.

**The development stage asks them first.** `architecture-design` (step 2) opens every `owner:
development` row of PRD §8 and design-spec §14 before any design work, answers it with the developer
and writes the answer where it belongs (§5 AC detail, §6 NFR target + measurement, design-spec §9).
With `status: in-progress` (one person does everything, or a developer re-runs a product skill) the
product skills ask technical questions as usual.

### Handing over to development

The PM's last product skill — `clarify-prd`, or `prepare-design-spec` when the change has UI — ends,
while `status: product`, with one question: «Hand `<id>` over to development?».

- **Yes** → `status: ready-for-dev` in `change.md`; commit `docs(<id>): ready for development` on the PM
  branch (in its docs worktree with `worktrees: true`); propose `git push -u origin <PM branch>` and a PR into the docs repo's default branch (forge
  detection as in `ship-feature` step 5; the description lists the artifacts and the open
  `owner: development` questions). Push and open it only on the user's yes; never merge. Once it is
  merged, a developer runs `/ai-sdd:take-task <id>`.
- **Not yet** → stay `product` (the PM continues: UI spec, more edits).

## Reading `system/` before writing (existing features)

For every `touches:` feature whose folder exists, a skill reads what it needs **before** drafting:

| Skill | Reads |
|---|---|
| write-prd, fix | feature `README.md` + `spec.md` — the PRD states the delta against `spec.md` |
| architecture-design, complete-sequence-diagrams | feature `architecture.md` + `adr/`, project `architecture.md`, `system/architecture.md` |
| generate-data-model | feature `data-model.md` (brownfield) |
| api-forge | feature `contracts/`, the project's API source |
| prepare-design-spec | `system/design-system.md` when present, else project `architecture.md` §Frontend / UI foundation |
| review-feature | feature `spec.md` (AC numbering, untouched AC must still hold) |

The glossary is read top-down: `system/CONTEXT.md` → project → domain; a narrower definition wins.

## Projects and repos

`projects:` in `.claude/ai-sdd.local.md` maps each `system/services/<project>` to its code repo (path from the
workspace root; `.` = the single repo) plus optional per-project commands and API source:

```yaml
projects:
  web:
    repo: web
    cmd_test_unit: "npm test"
    api: { mode: spec, path: api/openapi.yaml }
```

Missing key → one project, named after the workspace folder, `repo: .`. When the user names a project that is not in `projects:`, `start-change` writes it there (`repo: .` in a single repo, or the repo path the user gives) so every later skill resolves it. A task in `tasks.json`
carries `project:`; `implement-tasks` runs and commits it in that project's repo, on the branch
recorded in `change.md` `branches:` — in the change's checkout of that repo (`worktrees:` when set,
[`worktrees.md`](./worktrees.md)). Two optional keys per project serve worktrees: `worktree_setup`
(run inside a new worktree — dependencies, local config, a per-worktree database) and
`worktree_teardown` (run when `close-change` removes it, `{name}` / `{path}` = the worktree's name /
absolute path). Absent → the repo's own `scripts/worktree.sh` when it has one
([`worktrees.md`](./worktrees.md) §The repo's worktree script).

## End-to-end suite

`e2e:` in `.claude/ai-sdd.local.md` says where end-to-end scenarios live — `{ repo, path, cmd_up, cmd_run, rules }`, a separate repo or a folder of a project repo, or a list of such suites with a `name`, `levels` and `projects` each; `off` = the project has none; absent = `plan-tests` (or `e2e`) asks once and writes the answer back. Owned by [`../e2e/SKILL.md`](../e2e/SKILL.md). E2E scenarios are the only tests written after the code: planned as text in `plan-tests`, written and run by `e2e` after `review-feature`; `sync` and `ship-feature` then require its `GREEN` or `SKIPPED` report.

## Branch names

**Development branch** — created by `take-task`, the same name in every repo of the change:

- with a Jira key: `<KEY>-<slug>` — the slug comes from the ticket title (read it through the
  tracker's MCP when one is connected; otherwise from the description, confirmed by the user);
- with a GitHub issue: `<type>/<n>-<slug>`;
- without: `<type>/<slug>`.

**PM branch** — created by `start-change` for the product stage, in the docs repo only: the same name
with a `prd/` prefix (`prd/<KEY>-<slug>`, `prd/<n>-<slug>`, `prd/<slug>`), so it never collides with
the development branch.

**Worktree name** (`worktrees: true`) — the branch lowercased, `/` → `-`: the folder
`<repo>/.claude/worktrees/<name>/` ([`worktrees.md`](./worktrees.md)).

`branch_strategy: current` in settings → no new branch; the current one is recorded.
