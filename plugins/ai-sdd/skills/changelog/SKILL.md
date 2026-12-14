---
name: changelog
model: sonnet
effort: medium
agents: []
description: >-
  Use when you want the CHANGELOG.md of one or more code repos brought up to date — any time, not
  as a pipeline stage. Run from the docs workspace root with the projects to update (a key of
  projects: or a repo path) and an optional free-text note («only what users see», «don't mention
  the admin rework»). For each project it reads the commits on the default branch since the last
  release tag, groups the ones of one change (SDLC-Change trailer → the change's own CHANGELOG.md,
  PRD and title) into one item, drops what no reader feels (tests, CI, tooling), rewrites the rest in
  plain words under the six Keep a Changelog 2.0.0 types (Added, Changed, Deprecated, Removed, Fixed,
  Security) and adds them to the single `## [Unreleased]` section. Re-runs only add what is new:
  every item carries a hidden marker of its change or commits; lines you wrote or edited by hand stay.
  Never assigns a version or a tag — that is /ai-sdd:release. Works in a worktree from
  origin/<default>; commits, pushes and opens the PR/MR only on your yes. GitHub, GitLab or any other
  forge (then it prints the manual steps). Triggers on "update the changelog", "changelog for api",
  "/ai-sdd:changelog <projects> [note]", "онови changelog", "чендж лог для app", "згенеруй changelog".
  Output: CHANGELOG.md in each project's repo, on a branch, with a PR/MR on your yes.
triggers:
  - /ai-sdd:changelog
  - "update the changelog"
  - "changelog for"
  - "онови changelog"
  - "чендж лог для"
  - "згенеруй changelog"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: changelog

Turns the commits that reached a code repo's default branch into the `## [Unreleased]` section of that
repo's `CHANGELOG.md` — a list a person who never saw the code reads once and understands. It is a
separate command, not a stage of a change: run it whenever you want the log current (weekly, before a
release, after a batch of merges). It decides **what** changed; [`release`](../release/SKILL.md)
decides **which version** it is.

## Arguments

```
/ai-sdd:changelog <projects> [description]
```

| Part | Required | What it is |
|---|---|---|
| `<projects>` | yes | one or more projects, separated by spaces or commas: a key of `projects:` in `.claude/ai-sdd.local.md` (`api`), or the path of a code repo from the workspace root (`services/api`). `all` = every project in `projects:` |
| `[description]` | no | your words for this run, read as instructions on content and wording: what to stress, what to leave out, who reads it. «don't mention X» drops X **this run only** — the next run proposes it again, since nothing records a refusal |

Missing `<projects>` → one `AskUserQuestion` (multi-select) listing the projects of `projects:` —
never guess. A word that is neither a key nor a repo path → stop and name it. A path to the docs repo →
refuse: the docs repo has no changelog; its history lives in `docs/changes/`.

## Where it runs

From the workspace root (the folder holding `.claude/ai-sdd.local.md`). The docs are only **read**:
`<docs_root>/changes/<id>/` (the change's `change.md`, `CHANGELOG.md`, `PRD.md`). Everything written
goes into each project's code repo, in a worktree of its own — no main checkout changes branch or
files. In a single-repo workspace (`repo: .`) the one repo is both: `CHANGELOG.md` sits in its root.

Repo by repo: steps 1–6 run for one repo, then the next. Names used below:

- `<default>` — the default branch: `git -C <repo> symbolic-ref --short refs/remotes/origin/HEAD | sed 's#^origin/##'`
  (empty → `main` if `origin/main` exists, else `master`).
- `<base>` — `origin/<default>`. A repo with no `origin` remote → stop for it: a changelog is made from
  what reached the shared default branch, and this one has none.
- `<docs repo>` — the git repo holding `<docs_root>`: `git -C <docs_root> rev-parse --show-toplevel`;
  `<docs path>` — `<docs_root>` relative to that repo's top (`git -C <docs_root> rev-parse --show-prefix`).
- the newest release tag — `git -C <repo> tag --merged <base> --list '<tag_prefix>[0-9]*' --sort=-v:refname | sed -n -E '/^<tag_prefix>[0-9]+\.[0-9]+\.[0-9]+$/{p;q;}'`
  — exactly `X.Y.Z` after the prefix, the same rule as `bump-version`'s script (a pre-release such as
  `v2.0.0-rc.1` is not a release). `sed`, not `grep`: in some shells `grep` is a wrapper whose failure
  prints nothing, which reads as «no tag». Not `awk` either: it needs a dollar sign followed by a digit,
  and Claude Code replaces every such pair in a skill's text with the skill's arguments when it loads
  the skill (observed: the field reference became `api`). Keep that pair out of every `SKILL.md`.

## The file

`CHANGELOG.md` in the root of each code repo, [Keep a Changelog 2.0.0](https://keepachangelog.com/en/2.0.0/)
([`templates/changelog-file.md`](./templates/changelog-file.md) for a new file):

- the newest release first; exactly one `## [Unreleased]` on top;
- six types as `###` headings, always in this order and only when not empty: **Added, Changed,
  Deprecated, Removed, Fixed, Security**;
- a change that breaks how someone uses the product (removes or renames something they rely on, needs
  them to act) starts its line with `**Breaking:**`;
- one line per item, plain words, no `feat:` / `fix:` prefix, no file names, no class names, no hashes;
- **the task's numbers** at the end of the line, in parentheses — which tasks reached the release:
  `(PROJ-123, BL-0097, !16)` — the change's ticket (a Jira key, or `owner/repo#n` for a GitHub issue),
  its backlog item, and the merge requests it came in by (`!n` on GitLab, `#n` on GitHub). Which of
  the three are shown is `changelog_refs` per project (default all three; `[]` = none); one that is not
  known is left out, and no parentheses when none is;
- each item this skill writes ends with its hidden markers — `<!-- change: <id>[,<id>…] -->` when it
  comes from one change or from several that the reader sees as one thing, `<!-- merged: <sha12>[,<sha12>…] -->` for the commits of the default branch it came in by
  (step 2.1: the merge commit of a merge request, or the commit itself); an item can carry both. A line
  with no marker was written by a person and is never touched;
- two hidden lines:
  - `<!-- ai-sdd: changelog since <sha40 | start> -->` under the intro — **the baseline**: every commit
    reachable from it has been considered (`start` = the whole history). The first run writes it;
    `release` moves it to the commit its release branch started from, so what reaches the default
    branch while a release is open is still collected by the next run. `changelog` itself never moves
    it: what it already wrote is skipped by the markers, what it left out by the `left out` line;
  - `<!-- ai-sdd: left out <id-or-sha12>,… -->` as the last line of `## [Unreleased]` — the changes and
    landings (step 2.1) a run left out as noise (step 2.4), so the next run does not list them again. `release`
    removes it, since everything in it is before the new `since`;
- the file ends with a newline.

The language is the file's: an existing file keeps its own; a new file asks once (step 1).

## Protocol

### 0. Settings and arguments

1. Read `.claude/ai-sdd.local.md`: `docs_root`, `projects` (each project's `repo`, `tag_prefix` —
   default `v`, `changelog_refs` — default `[ticket, backlog, mr]`). Missing file → stop: «run `/ai-sdd:init` first».
2. Resolve `<projects>` (above) to a list of `(project, repo)`. Two projects in one repo → one
   `CHANGELOG.md` for that repo, items of both.
3. Keep `[description]` verbatim; it applies to every step below that chooses or words an item.

### 1. Per repo: fresh default branch, baseline

1. `git -C <repo> fetch origin --tags`, then `<default>` (above).
2. **The open changelog branch** — this skill's branches are `chore/changelog-<YYYY-MM-DD>[-n]`. Look
   for one not merged yet: `git -C <repo> branch -r --no-merged <base> --list 'origin/chore/changelog-*'`.
   A branch whose every marker is already on `<base>` was squashed or rebased in — ignore it. Found →
   ask: `Add to it` (recommended — one open changelog request per repo; two would conflict in
   `[Unreleased]`) / `Stop`. «Add to it» → this run's *file* is that branch's `CHANGELOG.md` and step 5
   works on that branch. Otherwise the *file* is the one on `<base>`.
3. Read the *file*: `git -C <repo> show <ref>:CHANGELOG.md` — exit code 128 = absent (a new file);
   judge by the exit code, the error text is localized.
4. **Baseline** = where this run's commits start:
   - the file's `since` line (`start` → the whole history);
   - else the newest release tag — write the sha40 of `<tag>^{commit}` as the `since` line;
   - else **first run** → one `AskUserQuestion` call, shape per
     [`../_shared/ask-style.md`](../_shared/ask-style.md), with the first question below — and the
     second too when there is no file yet:
     1. *Where does the history start?* — `From now` (recommended when the product is already in use
        and its past is not worth a list; `since` = `git -C <repo> rev-parse <base>`) / `From a date or
        commit` (the user names it; a date becomes
        `git -C <repo> rev-list -1 --first-parent --before='<date> 00:00' <base>` — the last commit the
        default branch had before that day) / `The whole history`
        (`git rev-list --count --no-merges <base>` commits; `since start`).
     2. *Which language is the file in?* — the language the product shows its users (name it,
        recommended) / English.
     The answers go into the file, so they are asked once.
   No file but a baseline from a tag → the language question alone.

### 2. Collect

The unit is a **landing** — one thing that arrived on the default branch: a merged merge request
(however many commits its branch had), a squashed one, or a commit pushed straight to it. A task is
one or more landings; a hundred commits on one branch are one landing, one task, one line.

1. **Landings**: the first-parent history of the default branch since the baseline —
   `git -C <repo> log <baseline>..<base> --first-parent --reverse --format='%H%x1f%P%x1f%s%x1f%b%x1e'`
   (whole history → no `<baseline>..`; trim the leading newline of each record). «From now» on a first
   run → nothing to collect: write the new file with an empty `[Unreleased]` and the `since` line.
   Per landing:
   - **a merge commit** (two parents `P1 P2`) — a merged request. Its commits:
     `git -C <repo> log --no-merges P1..P2 --format='%H%x1f%s%x1f%(trailers:key=SDLC-Change,valueonly,separator=%x2C)%x1f%b%x1e'`.
     The request and the branch from the merge message: GitLab `Merge branch '<branch>' into '<default>'`
     + body line `See merge request <path>!<n>` (the body's first paragraph is the request's title);
     GitHub `Merge pull request #<n> from <owner>/<branch>` (the body is its title). Another form, or
     no request line → the branch from the message when it names one, and the item has no request
     number;
   - **a single commit** — a squashed request (GitHub adds ` (#<n>)` to the subject; GitLab's squash
     keeps the request's title) or a direct push: the commit is its own content.
2. **Skip what is already handled** — a landing whose `sha12` is in a `merged:` marker or in the
   `left out` line; one whose commits' change ids (any commit's trailer) are all in `change:` markers
   (released sections too) or in the `left out` line;
   and the landings of this skill and of `release` — those that change nothing but `CHANGELOG.md`,
   `release-notes/`, the project's version files and their lock files
   (`git -C <repo> diff --name-only <landing>^1 <landing>`).
3. **Group** landings into tasks:
   - landings with `SDLC-Change: <id>` in any of their commits → one group per change (a change merged in
     several requests is still one task). A landing with no trailer whose branch is the change's branch
     (`change.md` `branches:`) or whose Conventional Commit scope equals the change's slug (its id
     without the date and the type: `mcp-connector-oauth`) joins that group. Read
     `<docs_root>/changes/<id>/change.md` (title, `type`, `touches:`, `ticket:`, `backlog:`), its
     `CHANGELOG.md` (what `ship-feature` wrote) and `PRD.md` §1 / §5 — in this order: the docs
     checkout; after `git -C <docs repo> fetch`, the docs repo's default branch
     (`git -C <docs repo> show origin/<docs default>:<docs path>changes/<id>/change.md`); its other
     remote branches (`for-each-ref --format='%(refname)' refs/remotes`, skipping `HEAD`). Found
     nowhere → the landings are a group of their own, and say so;
   - every other merged or squashed request → its own group (one request, one task); its ticket is a
     tracker-like key (`[A-Z][A-Z0-9]+-[0-9]+`, e.g. `PROJ-123`, `BL-0097`) in its branch name or title;
   - direct pushes → by Conventional Commit type and scope; several about one thing (a fix and its
     follow-up) are one group.
4. **Filter** — the reader is someone who uses what this repo ships: the product's users, and for an
   API the programs and people that call it. A group is kept or left out **as a whole** (a task's
   `test` / `ci` / `refactor` commits are part of it). Leave out what the
   reader never notices: `test`, `ci`, `build`, `style`, `chore` (tooling, dependency bumps with no
   visible effect), `docs` about the repo itself, a `refactor` with no behaviour change, a revert
   together with what it reverts — and any change or commit about the repo's own tooling (CI jobs,
   review bots, dev scripts, local setup, worktrees), whatever its type says (`feat(worktrees)` is
   tooling). A dependency bump that fixes a published advisory is kept, under Security. When unsure,
   keep it in the proposal table marked «(unsure)» with one line on why — `Write it` writes it like the
   rest, unless the user drops it or moves it to the left-out ones. `[description]` can widen the reader («include
   deploy changes for the ops team»).

### 3. Draft

Per group, one line — or a few, when one task gives the reader several separate things (a new screen
and a new limit); each of them carries the group's markers and numbers
([`templates/changelog-file.md`](./templates/changelog-file.md) §Writing an item):

- **Type**: new capability → Added; changed behaviour of something that existed → Changed; announced
  for removal → Deprecated; gone → Removed; wrong behaviour now right → Fixed; a vulnerability or
  advisory closed → Security. Security wins over Fixed; a bug change (`type: bug`) is otherwise Fixed.
- **Breaking**: `type!:` in a subject, a `BREAKING CHANGE:` footer, or a PRD / change CHANGELOG that
  says users or clients must act → `**Breaking:**` first, then what to do.
- **This repo's side**: a change that touched several repos is described by what **this** repo's users
  get — the app's line names the screen, the API's line the endpoint or the capability.
- **One thing, one line**: two tasks the reader sees as one thing (a screen and, in a later task, a
  new column on it) → one line, both ids in its `change:` marker, both tasks' numbers.
- **The end state**: when a later change in the range alters an earlier one (made read-only, then
  writable; added, then removed), describe where things ended, not each step. When the earlier one is
  already a line of the *file* (an earlier run, not released yet), propose to reword that line — it
  carries a marker, so it is this skill's — and change it only on the user's yes.
- **Words**: what the reader can now do or what stopped going wrong, in their terms — «Receipts can be
  split with a family member», not «add SplitReceiptService». No file or class names. The change's own
  `CHANGELOG.md` is the best source, then the request's title, the commit subjects last.
- **Numbers**: `(<ticket>, <backlog>, <requests>)` at the end, per `changelog_refs` (§The file).
- **[description]** applies here: leave out what it excludes, stress what it asks for.
- The result has fewer lines than the commits it came from.

### 4. Show, then adjust

Print the proposal before writing anything:

```
api — CHANGELOG.md, [Unreleased]: 4 new items from the 9 landings in the range (61 commits), 2 of them already in the file (since 1d7568f6dd5d | whole history)
| # | Type | Item | From |
| 1 | Added | Receipts can be split with a family member (PROJ-415, !14, !15) | change 2026-11-20-feature-split: !14 feature/split (23 commits), !15 fix/split-total (2) |
…
Left out (5): 4 tooling, 1 ci — <one line each: !n or sha12, branch or subject>
Unsure (1): #4 — <why>
Rewording proposed (0): …
```

Then one `AskUserQuestion`: `Write it` (recommended) / `Change it` — and the free-text answer: the user
rewords an item, moves it to another type, drops one («не пиши 3»), takes an «unsure» or «left out»
one in. Redraft and show again until `Write it`. A dropped item is not recorded anywhere — the next run
proposes it again. No new item → say «nothing new» (with the left-out count) and stop for that repo:
noise alone is not worth a commit and a request; it goes into the `left out` line with the next real item.

### 5. Write — in a worktree

1. The worktree ([`../_shared/worktrees.md`](../_shared/worktrees.md) §Names and places — `<name>` is
   the branch with `/` → `-`):
   - a new branch → `chore/changelog-<YYYY-MM-DD>`; the name taken already (a local branch, or on the
     remote: `git -C <repo> ls-remote --heads origin 'chore/changelog-<date>*'`) by a merged branch of
     the same day → add `-2`, `-3`:
     `git -C <repo> worktree add --no-track -b <branch> <abs repo>/.claude/worktrees/<name> <base>`;
   - «Add to it» (step 1.2) → that branch's worktree when one exists (`git -C <repo> worktree list
     --porcelain`, the entry whose `branch` is it), brought up to date with
     `git -C <worktree> pull --ff-only` (not a fast-forward → stop and ask); else
     `git -C <repo> worktree add <abs repo>/.claude/worktrees/<name> -b <branch> --track origin/<branch>`
     (or just `<branch>` when it exists locally).
   No setup script runs — only a markdown file changes.
2. Edit `CHANGELOG.md` there: a new file from the template; otherwise insert each item at the end of its
   type in `## [Unreleased]` (create the `###` heading in the canonical order when absent), apply the
   rewordings the user accepted, and add this run's left-out ids to the `left out` line (create it as
   the section's last line, after a blank line; no line while nothing was ever left out). Never reorder, reword or delete a line without a marker.
3. Show the change: `git -C <worktree> add -N CHANGELOG.md && git -C <worktree> diff`.

### 6. Commit, push, PR/MR — each on a yes

1. `AskUserQuestion`: `Commit` (recommended) / `Leave it in the worktree`. Commit with the repo's own
   subject style (look at `git -C <repo> log --oneline -20`; default `docs(changelog): update Unreleased`),
   staging only `CHANGELOG.md`.
2. The forge, from the host of `git -C <repo> remote get-url origin` (the same table as
   [`../check-pr/SKILL.md`](../check-pr/SKILL.md) §Detect the forge, but an unknown forge does not stop
   this skill). `AskUserQuestion`: `Push and open a PR/MR` on GitHub / GitLab, `Push` elsewhere /
   `Not now`. Push: `git -C <worktree> push -u origin <branch>`. Then:
   - GitHub → `gh pr create --base <default> --head <branch> --title "Changelog <date>" --body-file <file>`;
   - GitLab → `glab mr create --target-branch <default> --source-branch <branch> --title "Changelog <date>" --description "$(cat <file>)" --yes`;
   - anything else (another forge, a host with no logged-in CLI, a path) → print where to open the
     request by hand, with its title and body.
   `<file>` is a temp file outside the repo; the body lists the items and their sources (change ids,
   not the commit list). No secrets, no personal data. «Add to it» → first look for its open request
   (`gh pr list --head <branch> --state open` / `glab mr list --source-branch <branch>`); found → push
   only, the request updates itself; elsewhere → say that an open request updates itself after the push.
3. The worktree: not committed, or committed and not pushed → it stays, and the report says how to go
   on (`git -C <worktree> push -u origin <branch>`); pushed → removed on a yes (`git worktree remove`),
   the branch stays.

### 7. Handoff

The stage-handoff block per [`../_shared/handoff.md`](../_shared/handoff.md) §Variants — release
utilities: heading `## ✅ changelog — <projects>`; *What I did* per repo (baseline, items from how many
commits, left out, the branch, the commit, the PR/MR URL — or «nothing new»); *Review* (each
`CHANGELOG.md` in its worktree, the PR/MR); *Run next*, once the request is merged and the items should
become a version:

```
/ai-sdd:release <projects>
```

No continue-question: the merge is the user's call.

## Definition of Done

- Every named project's `CHANGELOG.md` has, in `## [Unreleased]`, a plain-language line for every
  change a reader notices since the baseline, under the right Keep a Changelog type, each with its
  markers; what was left out as noise is in the `left out` line.
- Nothing already in the file came in twice; no line without a marker was changed; a line with a marker
  was reworded only on the user's yes.
- No version, no tag, no released section was written.
- Nothing committed, pushed or opened without the user's yes; no main checkout changed.

## Anti-patterns

- **Transcribing the log** — as many lines as commits means nothing was curated.
- **Technical wording** — «add idx on users.email» is a commit; «Searching users by email is faster» is
  a changelog line.
- **Choosing a version here** — `release` does that, from what `[Unreleased]` says.
- **Rewriting someone's line** — a line without a marker is a person's; leave it.
- **Recording a refusal** — «don't write X» lasts one run; only noise goes into the `left out` line.
- **Two open changelog requests in one repo** — they conflict in `[Unreleased]`; add to the open one.
- **A changelog in the docs repo** — the docs repo's history is `docs/changes/`.

## References

- [`templates/changelog-file.md`](./templates/changelog-file.md) — a new file and how to write an item.
- [`../release/SKILL.md`](../release/SKILL.md) — turns `[Unreleased]` into a version.
- [`../_shared/worktrees.md`](../_shared/worktrees.md), [`../check-pr/SKILL.md`](../check-pr/SKILL.md) §Detect the forge.
