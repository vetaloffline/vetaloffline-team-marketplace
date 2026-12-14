# Flow inventory — how the list of flows is built, classified and frozen

> Protocol for step 4 of the skill. The output is the ONLY input the manifest builder uses;
> after the user confirms it, the list is frozen for the whole run.

## Scoped run: a change or a feature — flows from user stories

With `--change <id>`, `--feature <id>` or a flow named in words (SKILL.md Inputs), the flows come
from **user stories**, not from routes:

1. **Stories.** A change: PRD.md §4 (`### US-NN`), each story's feature from the AC that cover it
   (`Feature: <id>` lines in §5), only features in `touches:`. A feature: `spec.md` §User stories of
   that feature. In words: grep `docs/system/**/spec.md` user stories for the words; take the best
   match (its feature + story) and name the runners-up in the report.
2. **One flow per story the reader does in the UI.** A story of a role that never opens the UI (a
   scheduler, another service, an API client) gets no flow. Two stories that are one sequence of
   clicks may share a flow — say which stories it covers.
3. **Existing guide.** Which guide a story or a request is — an existing one (`mode: update`, same
   slug) or a new case or variant (`mode: new`) — is decided by [`layout.md`](layout.md) §Which guide
   a request is: case first among the existing ones, then the variant. A story with no guide → a new
   case with the variant `basic`. In a change, a manifest
   flow whose story the PRD removes → proposed for removal (update.md §Removed flows).
4. **Start URL and scope** from the live app: open it signed in, find where the story starts
   (navigation, `snapshot`), and write the scope as «start → … → outcome; not: …».
5. The AC of the story travel with the flow to the agent — for coverage, not as steps.

Then classify (below) and confirm. The app-wide sources that follow are used only without a scope.

## Unscoped run: three sources, merged

1. **`--flows a,b,c` (explicit).** If the user passed flows, they are the primary list — the
   other two sources only enrich metadata (start URLs, types), never add flows.
2. **Repo scan — dispatch `ai-sdd:explorer`** (fallback: the generic `Explore` agent) with a
   prompt naming the absolute repo root (the change's checkout when it has a worktree —
   [`../../_shared/agent-roster.md`](../../_shared/agent-roster.md) §Directories) and asking for: the route table (router config, page
   components), the navigation components (sidebar/menu items and where they lead), and any
   obvious CRUD surfaces. Explorer returns route → page-component pairs with `file:line`
   anchors; it does not decide what a "flow" is.
3. **Live snapshot.** The parent opens the app itself (`playwright-cli open` → `snapshot` on
   the landing page after auth) and reads the real navigation: menu items, dashboard cards,
   visible actions. The live app wins over the repo when they disagree (feature-flagged routes,
   dead code).

Merge rule: one candidate flow per **user goal**, not per route. "Create a session" is one
flow even though it touches three routes; "Settings" is several flows (members, roles,
danger zone) even though it is one route.

## Granularity heuristics

- A flow ≈ 5–15 journal actions and 1–10 screenshots. Bigger → split; a flow with 1 action
  and 1 screenshot → probably a step of a neighbour flow.
- Name flows by the goal: the case `create-session`, variant `basic`, title «Create a mentorship
  session»; the title is in the guide's language (`Створення категорії`), every folder name ASCII
  kebab-case (layout.md §Names).
- Every product usually has: one `auth` flow, one dashboard/landing overview, one flow per
  primary CRUD object, plus reference docs for role/status matrices.

## Classification (per flow, before anything runs)

| Field | Values | Rule of thumb |
|-------|--------|---------------|
| `doc_type` | `task-flow` | "how do I do X" — a step chain with a beginning and an end |
| | `state-reference` | "what do the states look like" — badge on/off, status matrix, role views |
| | `auth` | the login flow; gets the OAuth special-case treatment |
| `mutates` | `true` | walking it creates/edits/deletes data (submits a form, toggles a flag) |
| | `false` | pure navigation and reading |

When unsure about `mutates` — mark `true`; the cost is serialization, the alternative is
corrupted parallel screenshots. Note that a `state-reference` flow becomes `mutates: true`
the moment the needed states must be created through the UI.

## Confirmation gate (AskUserQuestion; default — the list as proposed)

Present the merged list as a table — slug (`<feature>/<case>/<variant>`), new or update, proposed
title, `doc_type`, `mutates`, start URL, one-line scope — and ask the user to confirm/trim. A request
that could be a variant of an existing case or a case of its own shows both; default: the variant. Multi-select which flows to run when the
list is long. Explain in the question what `mutates` implies (those run sequentially, they
will create `Docgen:`-prefixed records in the app's data).

**After confirmation the list is frozen**: no agent may add, split or merge flows mid-run.
A discovered gap goes into the final report as "candidate for the next run", not into this
run's manifest.
