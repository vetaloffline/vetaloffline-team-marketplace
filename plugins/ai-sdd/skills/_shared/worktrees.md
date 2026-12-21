# Worktrees — a change in its own folders (the checkout contract)

> **Reference-only.** Not a skill. How the pipeline works when `worktrees: true` in
> `.claude/ai-sdd.local.md`: where a change's code and docs live, how every skill finds them, and how
> agents are sent to work there. Skills keep a one-line pointer here. If a skill and this file
> disagree, this file wins.

## TL;DR

- **On by default.** `worktrees: true` is what the settings auto-create writes, and a settings file
  without the key counts as `true`. `worktrees: false` → nothing here applies: the checkout of every
  repo is the repo itself. A change whose `change.md` has no `worktrees:` (taken before, or with
  `false`) keeps working in the main checkouts — the checkout rule below falls back to the repo.
- **`worktrees: true`** → a change never switches a branch in a main checkout. `take-task` (and
  `start-change` for the PM branch) creates one git worktree per repo of the change in
  `<repo>/.claude/worktrees/<name>/`, on the change's branch, sets it up and records it in
  `change.md` `worktrees:`.
- **One rule for every skill:** work in the change's **checkout** of a repo — `worktrees.<repo>` when it
  is set, else `<repo>`. Git, commands, the gate, file reads and writes, diffs, dev servers: all there.
- **The session stays in the workspace root.** Agents get absolute checkout paths in their prompt.
- **`close-change` removes the worktrees** once every PR is merged.

## Why

A git worktree is one more folder of the same repo, on another branch; git keeps one history for all
of them. With one checkout per repo, two changes at once overwrite each other's files, and a branch
switch for one change pulls the floor from under the other. With a worktree per change per repo, the
main checkouts are never touched and changes run side by side — each with its own agents.

## Names and places

| What | Value |
|---|---|
| `<name>` | the change's branch, lowercased, `/` → `-` (`feature/invoice-csv-export` → `feature-invoice-csv-export`) |
| path | `<repo>/.claude/worktrees/<name>/` — the folder `claude --worktree` and `EnterWorktree` use too |
| docs repo | the same rule: `<docs repo>/.claude/worktrees/<name>/` (the PM branch gets its own: `prd-<…>`) |
| ignore | `.claude/worktrees/` belongs in every repo's `.gitignore`. The settings auto-create adds it to the docs repo's. For a code repo whose branch lacks it, say once that the worktree shows as untracked in that repo's main checkout and suggest the `.gitignore` line — never edit a code repo's `.gitignore` or `info/exclude` unasked |

## `change.md` `worktrees:`

```yaml
branches:                  # repo path → branch (docs-layout)
  docs: feature/invoice-csv-export
  api: feature/invoice-csv-export
worktrees:                 # repo path → this change's checkout, path from the workspace root; absent = no worktrees
  docs: docs/.claude/worktrees/feature-invoice-csv-export
  api: api/.claude/worktrees/feature-invoice-csv-export
```

Keys are the same repo paths as `branches:` — the path of the repo's folder from the workspace root.
The docs repo is keyed by **its folder's path**: `.` when the docs repo is the workspace root itself
(a single repo, or a root repo that holds `docs/` and nests the code repos), `docs` only when the docs
repo is a separate repo in a `docs/` folder. Its value is then `.claude/worktrees/<name>` (or
`docs/.claude/worktrees/<name>`).

**Reading it:** the docs repo's entry is the one whose key is the docs repo's path; when there is none,
a key that is not the path of any repo (`docs` written for a root docs repo) also means the docs repo.

## The checkout rule (every skill)

`checkout(<repo>)` = `worktrees.<repo>` when present, else `<repo>`. Wherever a skill or an agent says
«the repo», «in the repo» or `git -C <repo>` for work that depends on the branch, it means the checkout:

- git that reads or writes the working tree or the current branch (`status`, `add`, `commit`, `diff`
  against the working tree, `log HEAD`, `push`, `gh pr create` / `glab mr create`) → `git -C <checkout>`
  or `cd <checkout> && …`;
- commands — gate, tests, lint, `cmd_up`, dev servers → `cd <checkout> && <command>`;
- the change folder → `<change>` = `<checkout(docs repo)>/<docs_root>/changes/<id>/`, read **and**
  written there. While a change has a docs worktree, nothing of it is written in the main docs checkout;
- repo-relative paths (`files_hint`, promoted migrations, API spec files, e2e scenarios) → relative to
  the checkout;
- branch-independent git (`fetch`, `ls-remote`, `log origin/…`, `show <sha>:<path>`, `diff A..B` of
  two refs) may run against either.

Never `git switch` / `checkout` a branch to «get onto» the change: the checkout already is on it. A
branch that a worktree holds cannot be checked out anywhere else (§Git pitfalls).

## Finding the change (docs-layout §How a skill resolves its `<id>`)

The change folder can sit in the main docs checkout (draft, or `worktrees: false`) or in a docs
worktree (on the change's branch). Look in both — first every worktree of the docs repo
(`git -C <docs repo> worktree list --porcelain`, paths under `.claude/worktrees/`, at
`<worktree>/<docs_root>/changes/`), then the main docs checkout. A worktree hit wins: it is on the
change's branch. No argument → the change whose docs worktree the session was started in, else ask.

## Creating worktrees (take-task, start-change, a repo added later)

**Pre-flight, for all repos before creating anything** — stop and ask on any failure, create nothing:
not a git repo (`git -C <repo> rev-parse`); the branch already exists, locally or on the remote, or is
checked out in another worktree (`git -C <repo> worktree list`); the path already exists → ask: use
the existing worktree / another name / stop. **Uncommitted changes in a main checkout do not block** —
it is not touched.

Then per repo:

1. `git -C <repo> fetch origin`; default branch = `git -C <repo> symbolic-ref --short
   refs/remotes/origin/HEAD` (fallback `main`, then `master`).
2. Create it on the change's branch. **`<abs repo>` is the repo's absolute path:** with `git -C <repo>`,
   a relative `<path>` is resolved inside `<repo>`, so `git -C api worktree add api/.claude/…` lands in
   `api/api/.claude/…`. Always pass the new worktree's path as an absolute path (`<path>` below too):
   - new branch → `git -C <repo> worktree add --no-track -b <branch> <abs repo>/.claude/worktrees/<name> origin/<default>`
     (`--no-track`: a bare `git push` must never target the default branch; no remote → from the local default);
   - branch exists locally → `git -C <repo> worktree add <path> <branch>`;
   - only on the remote → `git -C <repo> worktree add --track -b <branch> <path> origin/<branch>`.
3. **Set it up — always in this order:**
   1. **Copy local files.** From the main checkout copy every file that `.worktreeinclude` (repo root,
      `.gitignore` syntax) lists **and** git ignores (`git -C <repo> check-ignore -q <path>`; a tracked
      file is never copied), keeping its relative path; a file already in the worktree is kept. This
      is what `claude --worktree` does itself; here it runs for every repo, the docs repo included
      (usually `.claude/ai-sdd.local.md`).
      **A listed file that is a secret** (`.env*` but `.env.example`, `*.key`, `*.pem`, `*.p12`,
      credentials, `.npmrc` — the names `hooks/guard.py` guards) is **not copied by you**: the hook
      denies any `cp`/`mv`/`rsync` of a secret, wherever it goes, because a copy is a read it cannot
      follow. Copy the rest, then, for the secrets of all repos at once, one `AskUserQuestion` that
      lists the exact commands (`cp <abs main checkout>/<path> <abs worktree>/<path>`, one per file):
      «I copied them» (the user runs them, e.g. with `!` in the prompt) / «the repo's setup copies
      them» (its `scripts/worktree.sh setup` or `worktree_setup` does it — it runs next) / «not
      needed». Never read, print or move such a file another way to get around the hook.
   2. **Run the project's setup** — `cd <checkout> && <setup command>` — after the copy, because it
      usually needs those files (`.env`) to install dependencies or prepare a per-worktree database.
      The setup command is, first match wins: `projects.<project>.worktree_setup` when the key is
      present (`""` = nothing to run); else **the repo's own script** — an executable
      `scripts/worktree.sh` in the new worktree → `scripts/worktree.sh setup` (§The repo's worktree
      script); else, for a code repo, ask once, before creating anything (one `AskUserQuestion` for all such projects): the install
      command detected for that repo (`npm ci`, `composer install`, `pip install -r …`, `go mod download`,
      a `make setup` target — from its lock files, `Makefile`, README) / «give my own» / «none — this
      repo needs nothing installed». Write the answer into `projects.<project>.worktree_setup` (`""`
      for «none») so it is never asked again, then run it. The docs repo has no `projects:` entry: copy
      only.
   A step that fails → stop and show its output; the worktree stays for the user to fix or remove.
4. Record the path in `change.md` `worktrees:` (and the branch in `branches:`).

## Sending agents to work in a change's worktrees

Agents start in the session's folder, the workspace root. **None of the plugin's agents sets
`isolation`, and no dispatch passes it**: `isolation: worktree` branches from the default branch, not
from the change, so the agent would not see the change's work. Instead, every dispatch of an agent that
reads or changes code or the change's docs carries in its prompt:

- `Checkouts:` the absolute path of the checkout of every repo the agent may touch;
- `Change folder:` the absolute path of `<change>`;
- this rule, word for word: «Work only inside these folders. Use absolute paths with the file tools.
  Start every shell command with `cd <checkout> &&` (or use `git -C <checkout>`). Never run
  `git switch`, `git checkout <branch>` or `git worktree add/remove` — the branch is already set up.»

With `worktrees: false` the same three items are given, with the repo paths made absolute — an agent
never relies on its own working directory.

## Per-agent worktrees inside a change (`implement-tasks` `isolation: worktree`)

Parallel agents of one change each get a worktree **from the tip of the change's branch**, never from
the default branch:

1. `git -C <checkout> worktree add -b <branch>--<agent> <abs repo>/.claude/worktrees/<name>--<agent> HEAD`,
   then the setup of §Creating step 3;
2. the agent works there (its prompt's `Checkouts:` names that folder);
3. when its task passed its gate, the lead brings the work into the change's checkout in dependency order —
   `git -C <checkout> merge --ff-only <branch>--<agent>` when possible, else
   `git -C <checkout> cherry-pick <commits>` — then `git -C <repo> worktree remove <path>` and
   `git -C <repo> branch -d <branch>--<agent>`; after a cherry-pick `-d` refuses (not merged by
   ancestry): `git -C <repo> cherry <change branch> <branch>--<agent>` with no `+` line → `branch -D`,
   said in one line; a `+` line → ask.

## Removing worktrees (close-change)

Once every PR in `mr:` is merged, per entry of `worktrees:`:

1. uncommitted changes (`git -C <checkout> status --porcelain`) or commits not on the remote → ask;
   never discard them unasked;
2. the teardown command, run in the main checkout with `{name}` (the worktree's name) and `{path}` (its
   absolute path) replaced — it removes the worktree and whatever its setup created, e.g. a database.
   First match wins: `projects.<project>.worktree_teardown` when the key is present (`""` = plain git);
   else the repo's own script — `<path>/scripts/worktree.sh` exists → `bash <path>/scripts/worktree.sh rm <name>`;
   else `git -C <repo> worktree remove <path>`. The script is run from the worktree being removed, not
   from the main checkout: the main checkout may be on a branch that does not have it yet;
3. `git -C <repo> branch -d <branch>` (merged branches only; `-D` never unasked).

`worktrees:` stays in `change.md` as the record of where the change was built.

## The repo's worktree script (convention)

A repo can carry its own `scripts/worktree.sh` that knows what a worktree of it needs. The pipeline
uses it with no settings at all when it has these two subcommands:

| Call | Run where | Does |
|---|---|---|
| `scripts/worktree.sh setup` | inside the new worktree | everything a worktree needs beyond the `.worktreeinclude` copy — install dependencies, create a per-worktree database or other resources; idempotent |
| `bash <path>/scripts/worktree.sh rm <name>` | the main checkout | remove the worktree `.claude/worktrees/<name>` and everything `setup` or a run in it created for it (e.g. drop its database); refuse on uncommitted changes |

**«Everything» means everything the worktree's own resources hold**, not only the git folder — after
`rm`, nothing created for the worktree is left on the machine: the processes still running from it
(a dev server, a watcher, `cargo run` — every process whose working directory is inside the worktree,
stopped with TERM, then KILL after a few seconds; never a user's interactive shell, which is only
named), its containers, its volumes (its data), its network, the images built for it, its slot or port
reservation. With Docker Compose and a
per-worktree project name that is `docker compose -p <its project> down -v --rmi local
--remove-orphans`: `down -v` alone keeps the images — every service with `build:` and no `image:`
leaves one image per worktree (`<project>-<service>`), and they pile up. `--rmi local` removes only
images without a custom tag, so the base images (`postgres:…`, `redis:…`) the main checkout shares
stay. Never touch the main checkout's project, and never prune machine-wide (`docker system prune`,
`docker builder prune`) from a script — other projects live on the same Docker.

The script may offer more (`new`, `ls`, a test runner on the worktree's database) for people working
by hand; the pipeline calls only these two. `init` and the settings auto-create write them into
`worktree_setup` / `worktree_teardown` when they find the script, so the settings show what runs.

## Git pitfalls

| Command | In a repo with worktrees |
|---|---|
| `git switch <b>` / `git checkout <b>` | fails while another worktree holds `<b>` — never switch; work in the checkout that holds it |
| `git fetch origin <default>:<default>` | refused while `<default>` is checked out in any worktree — run `git fetch origin` and use `origin/<default>` |
| `git branch -d <b>` | refused while a worktree holds `<b>` — remove the worktree first |
| `git worktree add <path> <b>` | refused while `<b>` is checked out elsewhere |
| «is it a repo?» | in a worktree `.git` is a file, not a folder — test with `git -C <dir> rev-parse --git-dir`, never `[ -d .git ]` |
| `git stash` | one stash list for all worktrees — never a bare `git stash` / `pop` |
| `.claude/ai-sdd.local.md` | gitignored, so a worktree has none unless `.worktreeinclude` lists it — settings are read from the workspace root, where the session runs |
