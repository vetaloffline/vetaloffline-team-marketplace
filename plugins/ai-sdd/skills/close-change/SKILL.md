---
name: close-change
model: sonnet
effort: medium
agents: []
description: >-
  Use after a change's pull requests were merged — any time later, from any session, while you work
  on other changes: it brings the workspace in line with the merge. It checks every PR in change.md
  mr: is really merged, updates the default branch of the docs repo and of every repo in branches:
  without disturbing the branch you are working on now, offers to delete the change's merged local
  branches, sets status: merged in change.md, warns about a fix task (R…/E…) still open, moves the
  open _todo items into backlog tasks by feature without asking, closes the
  backlog item by the project's own rules, and lists what to check on production. Without an id it
  finds every change waiting in ready-for-mr whose PRs are all merged and offers to close them
  together. Never stashes, resets or discards anyone's work; never merges; pushes or opens a PR only
  on your yes. Triggers on "close {id}", "merged {id}", "{id} is merged", "/ai-sdd:close-change {id}",
  "вмерджив {id}", "закрий задачу {id}", "задачу влито", "вмерджив". Output: fresh default branches,
  change.md status: merged committed in the docs repo (+ the backlog item when the project's rules
  close it), a report.
triggers:
  - /ai-sdd:close-change
  - close change
  - is merged
  - вмерджив
  - закрий задачу
  - задачу влито
owner: vitalii.motylevskyi@webpros.com
---

# Skill: close-change

The last step of a change, the pair of `start-change`. `ship-feature` opens the PRs and stops:
merging is the user's call and can take days while other changes go on. When the PRs are merged —
whenever that is — this skill syncs the workspace with it: the merged code is on the default branches,
the change is `merged`, the leftovers (local branches, the backlog item) are cleaned up.

It runs on its own, at any time, from any session, and never assumes the user is still on the change's
branch: they may be deep in another change in the same repo.

Paths, statuses and branch names → [`../_shared/docs-layout.md`](../_shared/docs-layout.md).

## Inputs

- The change: an id, a slug, a Jira key or a GitHub issue (matched against `ticket:`) — or nothing
  (step 1 finds the candidates).
- `.claude/ai-sdd.local.md` — `docs_root`, `projects` (repo per project).
- `change.md` — `status`, `branches:` (repo → the change's branch), `mr:` (repo → PR URL), `backlog:`.
- `<change>/_todo/` — what the user put off during the change → [`../_shared/todo.md`](../_shared/todo.md).

## Protocol

### 1. Find the change(s)

1. In the docs repo: `git fetch origin` and read `changes/` **from the default branch**
   (`git show origin/<default>:<path>` / `git ls-tree`) — the merged docs PR put the change's final
   `change.md` there; the working tree may be on another change's branch and must not be switched for
   this.
2. **With an id**: resolve it (docs-layout §How a skill resolves its `<id>`). Not on the default branch
   yet → the docs PR is not merged: say so, check the PRs (step 3) and report.
3. **Without an id**: every change with `status: ready-for-mr` and a non-empty `mr:` → check their PRs
   (step 3) → one `AskUserQuestion` (multiSelect) listing the changes whose PRs are **all** merged,
   each with its PRs; the ones still waiting are listed in the question text, not offered. None merged
   → report which PRs are open and stop.

### 2. Status gate

| Status | What happens |
|---|---|
| `ready-for-mr` with `mr:` | the normal case → step 3 |
| `merged` | already closed → skip step 3 and step 5, except step 5.2 when open `_todo/` items remain (its own commit `docs(<id>): todo to backlog`); still offer steps 4 and 6 (fresh default branches, leftover local branches) |
| `ready-for-mr` without `mr:` | no PR was recorded → «run `/ai-sdd:ship-feature <id>` first» |
| `draft`, `product`, `ready-for-dev`, `in-progress` | refuse with the status — the change has not reached its PRs |

### 3. Check every PR

For each repo → URL in `mr:`: GitHub `gh pr view <url> --json state,mergedAt,mergeCommit`, GitLab
`glab mr view <n> -R <project> -F json`; another forge → ask the user for the state.

| State | What happens |
|---|---|
| all `MERGED` | → step 4 |
| some `OPEN` | report which repo's PR is still open and change nothing — the change is not merged until every PR is (the docs PR included) |
| one `CLOSED` without merge | stop and ask: reopen it and wait / it was replaced by another PR (ask for the URL, update `mr:`, check it) / leave the change as it is. Never invent a status |

### 4. Fresh default branches — without disturbing current work

For the docs repo and every repo of `branches:` (de-duplicated): `git -C <repo> fetch origin --prune`,
find its default branch (`git symbolic-ref --short refs/remotes/origin/HEAD`, fallback `main` then
`master`), then by what is checked out now. **A repo whose change lives in a worktree**
(`change.md` `worktrees:`) is not switched at all: its main checkout belongs to other work. Update
its default branch only when that is safe — the main checkout is on the default branch and clean →
`git pull --ff-only`; otherwise `git fetch` only (`git fetch origin <default>:<default>` is refused
while any worktree holds the default branch — [`../_shared/worktrees.md`](../_shared/worktrees.md)
§Git pitfalls) — and go to step 6 for its worktree. Without worktrees:

| Checked out | What happens |
|---|---|
| this change's branch, clean | `git switch <default>` → `git pull --ff-only` |
| this change's branch, uncommitted changes | stop for this repo and ask: commit or stash them yourself, or leave the repo as it is. Never stash, reset or discard |
| the default branch, clean | `git pull --ff-only` |
| the default branch, uncommitted changes | `git fetch` only; say the pull waits for a clean tree |
| another branch (other work) | leave it: update the default branch without checking it out — `git fetch origin <default>:<default>` (fast-forward only); not a fast-forward → say so, change nothing |

A pull or fetch that is not a fast-forward → stop for that repo and ask. Not a git repo / no remote →
report and skip.

### 5. Tasks, `_todo`, status, backlog

1. **Tasks**: read `tasks/tracker.md` (from the default branch). A task not `done` (still `todo`, `blocked`, or only `committed` — its code never reached a PR) — especially a fix
   task `R…` (review) or `E…` (e2e) — means the PRs were merged with work still open: warn, name the
   task, and ask: keep going (open a new change for it with `/ai-sdd:start-change`) / it was done
   another way (mark it `done` with the reason) / ignore. Do not block the close on it.
2. **`_todo/` → backlog, without asking** ([`../_shared/todo.md`](../_shared/todo.md) §At close). Read `<change>/_todo/` from the
   default branch. No item with `status: open` → nothing happens and nothing is said. Otherwise say
   in one message which items there were and which backlog tasks are being created, then create
   them: all items of one feature in one task however many there are, a separate task only for
   genuinely different work (another project or area that would be a change of its own), an
   existing `open` task for that work extended instead of a new one.
   No question, no checkboxes. The moved items get `status: moved` and `backlog: BL-NNNN`. These
   files are written where `change.md` is written (item 3) and go into the same commit.
3. **`change.md`**: `status: merged`. Write it on the docs repo's default branch:
   - in the docs repo's working tree only when step 4 left it on the default branch and clean;
   - otherwise in a temporary worktree of the default branch (`git -C <docs> worktree add <tmp>
     <default>`), removed after the commit — the user's checkout is not touched. Another worktree
     already holds the default branch (git refuses the add) → write it there when that worktree is
     clean; else a temporary worktree on a new branch `chore/<id>-merged` from `origin/<default>` and
     the PR route below.
   Commit `docs(<id>): merged` with the `SDLC-Change: <id>` trailer. Then the push: where the
   default branch accepts direct pushes, propose `git push` and run it on the user's yes; where it is
   protected (a rejected push, or the forge says so), propose a one-commit branch
   `chore/<id>-merged` and a PR, created only on the user's yes. Several changes closed together →
   one commit and one push / PR for all of them.
4. **Backlog item** (`change.md` `backlog:` set): find the item in `<docs_root>/backlog/`. If the
   project defines how an item is closed (`backlog/README.md` — the statuses and closing rules) and the
   item is not closed yet (`sync` may have done it), close it by those rules in the same commit. No
   rules → report the item and its current status; change nothing.

### 6. Worktrees and local branches of the change

**Worktrees first** (`change.md` `worktrees:`, only when every PR in `mr:` is merged) — per entry, as
[`../_shared/worktrees.md`](../_shared/worktrees.md) §Removing worktrees says: uncommitted changes or
commits not on the remote → ask, never discard; else the teardown command — `projects.<project>.worktree_teardown`
with `{name}` / `{path}`, or, with the key absent, the repo's own `bash <path>/scripts/worktree.sh rm <name>`
when the worktree has that script (it also removes what the setup created, e.g. a per-worktree
database), else `git -C <repo> worktree remove <path>`. One `AskUserQuestion` for all of them: remove them all
(Recommended) / keep them. `worktrees:` stays in `change.md` as a record; the report says which were
removed. A worktree must go before its branch: `git branch -d`
refuses a branch a worktree holds.

Then list every repo's local branch of this change (from `branches:`) that is merged into the default
branch (`git branch --merged <default>`) and is not checked out (in the main checkout or any worktree). One `AskUserQuestion`: delete them
all (Recommended) / keep them. Delete with `git branch -d` only — a branch git refuses to delete as
unmerged is reported, never forced. Remote branches are not touched (the forge usually deletes them on
merge; say which still exist).

### 7. Report

- Per change: the PRs and their merge commits; per repo what step 4 did (switched + pulled / pulled /
  default updated in place / left as is and why); the status commit and its push / PR; the backlog
  item; the branches deleted or kept; any warning from step 5.
- **What to check on production** — a short checklist from the PRD's §5 AC (a bug: the AC «after»
  and the reproduction steps), phrased as what to look at once it is deployed. The skill does not
  deploy and does not check production itself.
- **Moved to the backlog** — last, when step 5.2 moved anything: each task created or extended, as its
  id and one short line per item («BL-0007 — CSV export limits: row cap; timeout on large files»).

Then the terminal handoff per [`../_shared/handoff.md`](../_shared/handoff.md): *Run next* = **Done**
— no `/ai-sdd:` successor; no next / `/clear` / other question.

## Definition of Done

- Every PR in `mr:` was checked on the forge; the change is `merged` only when all of them are.
- Every repo's default branch is fresh, or the report says why not; no branch the user is working on
  was switched, and nobody's uncommitted work was stashed, reset or discarded.
- `status: merged` is committed on the docs default branch (pushed or in a PR on the user's yes); an
  open task and the backlog item were dealt with or reported.
- Every open `_todo/` item is in a backlog task, grouped by feature, without a question to the
  user; the report lists the task ids with their items.
- Local branches were deleted only on the user's yes, never forced; nothing was merged.

## Anti-patterns

- **Switching the user's current branch** to pull the default one — they may be mid-way in another
  change; update the default branch in place instead.
- **Marking `merged` while a PR is still open**, or because the user said so without checking the forge.
- **Force-deleting a branch** (`-D`) or deleting a remote branch.
- **Inventing a status** for a PR closed without merge.
- **Pushing to a protected default branch**, or pushing at all without the user's yes.
- **Closing a backlog item by guessing its format** — only by the rules the project wrote down.
- **Waiting for the merge in `ship-feature`** — this skill is the separate, later step.
- **Asking which `_todo` items to move**, or making one backlog task per item — they move on their
  own, grouped by feature.
- **Moving `_todo` while a PR is still open** — the change is not merged yet.

## Example invocation

> **User:** «вмерджив»
> **Skill:** docs fetched → `ready-for-mr` with PRs: `2026-11-12-feature-invoice-csv-export` (api #77
> merged, web #31 merged, docs #12 merged) and `2026-11-14-bug-quota-not-applied` (orchestration #90
> open) → «Close invoice-csv-export? (quota-not-applied waits for orchestration #90)» → yes → `docs`: on
> `PROJ-420-user-filters` (another change) → `git fetch origin main:main`; `api`: on
> `PROJ-415-invoice-csv-export`, clean → switch `main`, pull; `web`: on `main`, clean → pull → tracker
> T1–T8 done → `_todo/` holds 3 open items, one feature → «creating BL-0008» → `status: merged`, committed in a temporary worktree of docs `main`; `main` protected →
> branch `chore/2026-11-12-feature-invoice-csv-export-merged` + PR? yes → backlog item BL-0007 closed
> by `backlog/README.md` → delete local `PROJ-415-invoice-csv-export` in api, web, docs? yes → report +
> checklist: «on prod: export the invoice list as CSV; the file opens with the columns of AC-02» + «BL-0008 — CSV export limits: row cap; timeout on large
> files; header locale».
