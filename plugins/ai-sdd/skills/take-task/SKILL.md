---
name: take-task
model: sonnet
effort: medium
agents: []
description: >-
  Use when a developer takes a change into development — usually one the PM handed over
  (status: ready-for-dev), or a fresh draft when one person does everything. It updates every repo
  the change needs — the docs repo and the repo of every project in touches: — to the latest
  default branch (switch to main, pull), creates the development branch there (named after the
  Jira key, the GitHub issue or <type>/<slug>), sets status: in-progress, records the branches in
  change.md and commits it. It asks nothing technical and decides nothing about the design: the
  next skill (architecture-design, or fix for a bug) starts the development stage by answering the
  questions the PM left for development. With worktrees: true (the default) it creates a git
  worktree per repo instead (<repo>/.claude/worktrees/<name>, set up per project) and never switches
  a main checkout.
  Never stashes, resets or discards anyone's work; never pushes. Triggers on "take {id}", "take task {id}", "I take PROJ-123", "start development of {id}",
  "/ai-sdd:take-task {id}", "беру задачу {id}", "беру PROJ-123", "візьми в роботу {id}",
  "беремо в роботу {id}". Output: development branches in every repo of the change + change.md
  (status in-progress, branches) committed on the docs branch.
triggers:
  - /ai-sdd:take-task
  - take task
  - беру задачу
  - візьми в роботу
  - беремо в роботу
owner: vitalii.motylevskyi@webpros.com
---

# Skill: take-task

The developer's entry point. The PM's product stage ends with the change on the docs repo's default
branch as `ready-for-dev`; this skill turns it into development work: fresh default branches, one
development branch per repo, `status: in-progress`. It writes no design and asks no technical
question — that starts in the next skill.

Paths, statuses, branch names and the two stages → [`../_shared/docs-layout.md`](../_shared/docs-layout.md).
With `worktrees: true` → [`../_shared/worktrees.md`](../_shared/worktrees.md): steps 1, 4 and 5 below
have a worktree branch, and no main checkout is switched, pulled or checked for dirt.

## Inputs

- The change: an id, a slug, a Jira key or a GitHub issue (`<owner>/<repo>#<n>` or its URL). A key or
  issue is matched against `ticket:` of the changes in `changes/`.
- `.claude/ai-sdd.local.md` — `docs_root`, `projects` (repo per project, `worktree_setup`), `branch_strategy`, `worktrees`.

## Protocol

### 1. Fresh docs repo, then find the change

**`worktrees: true`** — do not touch the main docs checkout. `git -C <docs repo> fetch origin`, find the
change (docs-layout step 0 — the main docs checkout, its docs worktrees, and `origin/<default>` via
`git -C <docs repo> show origin/<default>:<docs_root>/changes/<id>/change.md`) and go to step 2; the
docs worktree itself is created in step 4. A draft folder that `start-change` left in the main docs
checkout is moved into the docs worktree in step 5.

**`worktrees: false`:**

1. In the docs repo (the git repo holding `docs_root`): uncommitted changes → stop and ask the user to
   commit or stash them (never do it for them). Exception: a draft `change.md` that `start-change`
   just left in the working tree for this very change («Development takes it now»).
2. `git fetch origin`, find the default branch (`git symbolic-ref --short refs/remotes/origin/HEAD`,
   fallback `main` then `master`), `git switch <default>`, `git pull --ff-only`. A pull that is not a
   fast-forward → stop and ask.
3. Resolve the change on that fresh default branch (docs-layout §How a skill resolves its `<id>`; a
   ticket matches `ticket:`). Not found → «No change for `<arg>` on `<default>`. If the PM has not
   merged the hand-over PR yet, it is not here — ask them, or start one with `/ai-sdd:start-change`.»

### 2. Status gate

| Status | What happens |
|---|---|
| `ready-for-dev` | the normal case → step 3 |
| `draft` | one person does everything (or a bug) → confirm «Take `<id>` into development now?» → step 3 |
| `product` | the PM has not handed it over → say so (the PM branch from `branches:`) and ask: `Take it anyway` / `Stop`. Taking it anyway → step 3; the PRD may be incomplete, say that in the handoff |
| `in-progress` | already taken → show `branches:` (and `worktrees:`); offer to switch every repo to its recorded branch — with `worktrees: true`, to re-create a recorded worktree that is missing instead; change nothing else |
| `ready-for-mr`, `merged` | refuse with the status |

### 3. Repos and the branch name

1. **Repos**: the docs repo + the repo of every project in `touches:` (`projects.<name>.repo`,
   default `.`). De-duplicate — in a single repo it is one repo. A bug's `touches:` may grow during
   `fix`; `implement-tasks` creates the same branch in a repo added later.
2. **Branch name** (the same in every repo, docs-layout §Branch names): Jira key → `<KEY>-<slug>`;
   GitHub issue → `<type>/<n>-<slug>`; none → `<type>/<slug>` (`slug` = the change id without its
   date and type). `branch_strategy: current` → record each repo's current branch, create nothing,
   skip to step 5.

### 4. Per repo: fresh default branch, then the development branch

For every repo of step 3, **pre-flight first, for all repos, before creating anything** — stop and ask
on any failure, change nothing:

- not a git repo → ask: fix the `projects:` path / drop that project from `touches:`;
- uncommitted changes → ask the user to commit or stash them; never stash, reset or discard for them;
- the development branch already exists locally or on the remote → ask: use it / another name / stop.

Then, per repo: `git -C <repo> fetch origin` → `git switch <default>` → `git pull --ff-only` (not a
fast-forward → stop and ask) → `git switch -c <branch>`. No remote → branch from the local default.

**`worktrees: true`** (the default) — instead of all of the above, per [`worktrees.md`](../_shared/worktrees.md)
§Creating worktrees (including its one-time question for a code repo whose project has no
`worktree_setup` and no `scripts/worktree.sh`, asked in the pre-flight, before anything is created): its pre-flight for every repo first (a dirty main checkout does **not** block — it
is not touched; an existing branch or worktree path does), then per repo, the docs repo included:
`fetch` → `git -C <repo> worktree add --no-track -b <branch> <abs repo>/.claude/worktrees/<name>
origin/<default>` → the setup, **in this order** (worktrees.md §Creating worktrees step 3): first copy
the gitignored files the repo's `.worktreeinclude` lists — every repo, **the docs repo included**
(usually `.claude/ai-sdd.local.md`) — then, when the repo's project sets
`projects.<project>.worktree_setup` — or, with the key absent, has its own `scripts/worktree.sh` — run
it inside the worktree (it usually needs the copied `.env`).
A setup command that fails → stop and show its output; the worktree stays for the user to fix or
remove. Code repo whose branch does not ignore `.claude/worktrees/` → say so once (worktrees.md §Names).

### 5. Record and commit

1. `change.md`: `status: in-progress`; `branches:` = every repo → its development branch (the PM's
   `prd/…` entry is replaced — that branch is merged and done). With `worktrees: true` also
   `worktrees:` = every repo → its worktree path, and `change.md` is written in the docs worktree
   (`<change>` there); a draft folder from the main docs checkout is moved there first (copy, then
   delete the untracked draft in the main checkout). A worktree of the PM branch that is merged and
   clean → offer to remove it (worktrees.md §Removing).
2. Commit in the docs repo (its checkout — the docs worktree with `worktrees: true`), on the development branch: `change.md` (+ the draft folder if it came
   straight from `start-change`), with the `SDLC-Change: <id>` trailer — `chore(changes): take <id>`.
   Do not push.
3. If a tracker MCP is connected and the change has a Jira `ticket:`, offer once to move the issue to
   «In Progress»; do it only on yes.

### 6. Handoff

Emit the stage-handoff block per [`../_shared/handoff.md`](../_shared/handoff.md) — *What I did* (the
branch per repo — and its worktree path with `worktrees: true`, the setup each ran — the commit, the status before → after) + *Review* (`docs/changes/<id>/change.md`) +
*Run next*, then the next / `/clear` / other question (handoff §Continue):

| Change | Next |
|---|---|
| feature | `/ai-sdd:architecture-design <id>` — it first answers the PRD's open questions marked for development |
| bug | `/ai-sdd:fix <id>` |
| foundation (`touches: []`) | `/ai-sdd:map-architecture <id>` |

If the change was taken from `product` (not handed over), say that the PRD may still change.

## Definition of Done

- Every repo of the change was on its fresh default branch (fetched, fast-forwarded) when the
  development branch was created; the same branch name in every repo. With `worktrees: true`: every
  branch was created from `origin/<default>` in its own worktree, each worktree was set up, the paths
  are in `worktrees:`, and no main checkout changed branch or files.
- `change.md` is `in-progress` with every development branch in `branches:`, committed in the docs
  repo on the development branch; nothing pushed.
- No one's uncommitted work was stashed, reset or discarded; no technical question was asked.

## Anti-patterns

- **Branching from a stale default branch** — always fetch and fast-forward first.
- **Creating branches in some repos and then stopping on a dirty one** — pre-flight all repos first.
- **Asking design or technical questions here** — that is the next skill's first step.
- **Taking a change the PM is still working on without saying so.**
- **Different branch names in different repos** of one change.
- **Pushing** — the branches stay local until `ship-feature` opens the PRs.
- **Switching a main checkout with `worktrees: true`** — another change may be working there; the
  worktree is the change's place.

## Example invocation

> **User:** «беру PROJ-415»
> **Skill:** docs clean → `main` pulled → change `2026-11-05-feature-invoice-csv-export` (`ticket:
> PROJ-415`, `ready-for-dev`, `touches: api/billing/invoices/csv-export, web/billing/invoices`) →
> repos `docs`, `api`, `web`, all clean, branch `PROJ-415-invoice-csv-export` exists nowhere → in each:
> fetch, `main`, pull, `switch -c PROJ-415-invoice-csv-export` → `change.md` `in-progress` + branches →
> commit `chore(changes): take 2026-11-05-feature-invoice-csv-export` → Jira → In Progress? yes → next:
> `/ai-sdd:architecture-design 2026-11-05-feature-invoice-csv-export`.
