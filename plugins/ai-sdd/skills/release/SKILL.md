---
name: release
model: sonnet
effort: medium
agents: []
description: >-
  Use when what is in a code repo's `## [Unreleased]` should become a version. Run from the docs
  workspace root with the projects to release (a key of projects: or a repo path) and an optional
  free-text note. It proposes the next Semantic Versioning 2.0.0 number — from the commits by the
  next-version.sh rule and from what [Unreleased] says, showing both when they differ (--version
  overrides), lets you reword an item, keep one in [Unreleased] for later, or change the number, then
  writes `## [X.Y.Z] - YYYY-MM-DD` into CHANGELOG.md, user-facing notes into release-notes/X.Y.Z.md
  and the number into the project's version files, and opens one release PR/MR per project on your
  yes. After the merge, `--finish` (or «I merged the release») tags the merge commit (a tag a CI job
  already put on the release PR/MR's last commit is accepted); when the project
  deploys by tag it asks «deploy <tag> now?», starts the deploy pipeline on the tag on a yes and waits
  for it; once production has it, it creates the release page on GitHub/GitLab (other forges: printed
  steps) and drafts the announcement — sent only on an explicit yes. Triggers on "release api",
  "prepare a release", "/ai-sdd:release <projects> [note]", "/ai-sdd:release <projects> --finish",
  "merged the release", "зроби реліз", "підготуй реліз app", "випусти версію", "вмерджив реліз".
  Output: a release branch + PR/MR per project; with --finish a tag, a deploy of it, a release page
  and an announcement draft.
triggers:
  - /ai-sdd:release
  - "prepare a release"
  - "release api"
  - "зроби реліз"
  - "підготуй реліз"
  - "випусти версію"
  - "merged the release"
  - "вмерджив реліз"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: release

Gives the items gathered in `## [Unreleased]` (by [`changelog`](../changelog/SKILL.md) or by hand) a
version number, in two runs:

1. **prepare** (`/ai-sdd:release <projects>`) — the number, the released section, the release notes,
   the version files; one release PR/MR per project.
2. **finish** (`/ai-sdd:release <projects> --finish`, or «вмерджив реліз» / «I merged the release»),
   after that PR/MR is merged — the tag, the deploy of the tag when the project deploys that way, then
   the release page and the announcement.

The PR/MR in between is the review: the number and the wording are checked like any other change.

## How the project deploys — `deploy`

Per project in `.claude/ai-sdd.local.md`; it decides what `--finish` does between the tag and the
release page:

| `deploy` | What deploys production | `--finish` after the tag |
|---|---|---|
| `merge` (default) | every merge into the default branch; the tag only names a version that is already live | release page, announcement |
| `tag` | pushing the tag starts the deploy pipeline | waits for the tag's pipeline, then page and announcement |
| `tag-run` | a pipeline someone starts on the tag (pushing the tag starts nothing) | asks «deploy `<tag>` now?»; yes → starts the pipeline, waits, then page and announcement; no → stops — run `--finish` again to deploy later |

`deploy_run` (optional) — the command that starts the deploy pipeline on a tag, `{tag}` replaced. When
absent: GitLab `glab ci run -b {tag} -R <repo>`; GitHub `gh workflow run <deploy_workflow> --ref {tag} -R
<repo>` (`deploy_workflow` = the workflow file, e.g. `deploy.yml`; missing → ask once and write it
here); other forges → no default: ask once for the command, or print «start the deploy on `{tag}`
yourself, then run `--finish` again».

**What counts as deployed.** Nothing in the repo says so — `## [X.Y.Z] - date` is the day of the release,
not of the deploy. `--finish` decides it every run from what it can see, and both must hold:

1. the deploy job of the tag's pipeline **succeeded** — not just «the pipeline is green»: a pipeline
   whose deploy job was skipped, manual and not run, or absent does not count. The deploy job = the
   job named in `deploy_job`, else the jobs of the stage named `deploy`; none found → ask once which
   job it is and write it into `deploy_job`;
2. `deploy_check` (optional) passes — a command that proves production runs the tag, `{tag}` and
   `{sha}` replaced: it exits `0` when production has it (a version endpoint answering `{tag}`, the
   server's git SHA equal to `{sha}`). It runs after the deploy job, and again on every `--finish`
   that finds a deploy already done. Absent → step 1 alone, and the report says «production not
   checked».

A failed check means not deployed, whatever the pipeline says.

## Arguments

```
/ai-sdd:release <projects> [description] [--version X.Y.Z] [--finish]
```

| Part | Required | What it is |
|---|---|---|
| `<projects>` | yes | as in `changelog`: keys of `projects:` or repo paths, `all` = every project. Missing → ask (multi-select); the docs repo → refuse |
| `[description]` | no | your words for this release: what to lead the notes with, who reads them, what to keep out of the notes |
| `--version X.Y.Z` | no | the number to use instead of the proposed one; with several projects, `<project>=X.Y.Z` each (`api=2.0.0 app=1.3.0`) |
| `--finish` | no | the second run, after the release PR/MR is merged |

## Versions

[Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html). The current version is the higher of
the newest release tag (`tag_prefix` per project, default `v`) and the newest `## [X.Y.Z]` heading of
`CHANGELOG.md` on the default branch — a release merged but not finished yet has a heading and no tag,
and the next number goes on from it, never repeats it. When the heading is newer than the tag, run
`next-version.sh` from that release (`bump-version` §The script: `X.Y.Z <commit>`, the commit that merged
it — finish step 1), so commits already in it are not counted again. `<default>`, `<base>`, `<docs repo>`, the newest
release tag and a repo with no `origin` are as in [`changelog`](../changelog/SKILL.md) §Where it runs;
repo by repo, as there.

| `[Unreleased]` holds | Next number (current `X.Y.Z`, `X ≥ 1`) | In `0.y.z` |
|---|---|---|
| any `**Breaking:**` line, or anything under Removed | `(X+1).0.0` | `0.(y+1).0` |
| else anything under Added, Changed or Deprecated | `X.(Y+1).0` | `0.y.(z+1)` |
| else only Fixed / Security | `X.Y.(Z+1)` | `0.y.(z+1)` |

**No tag yet** → the first release, asked in step 2 instead of the table: the number — `1.0.0` (recommended when people
already use the product: SemVer's own FAQ says such software should be 1.0.0) / `0.1.0` (not in use
yet) / another. The proposal is a proposal: the user can always pick another number, and
`--version` skips the question. A number not above the current one, or not valid SemVer → refuse and
say why.

## Protocol — prepare

### 0. Settings and arguments

1. Read `.claude/ai-sdd.local.md`: `docs_root`, `projects` (`repo`, `tag_prefix`, `cmd_version`,
   `version_files`, `release_announce`). Missing file → «run `/ai-sdd:init` first».
2. Resolve `<projects>` → `(project, repo)`; keep `[description]` and `--version` values.

### 1. Per repo: what is unreleased

1. `git -C <repo> fetch origin --tags`; `<default>`, `<base>`.
2. Read `CHANGELOG.md` from `<base>` (exit code 128 = no file). No file, or `## [Unreleased]` empty → stop for that
   repo: «nothing to release — run `/ai-sdd:changelog <project>` first».
3. **Staleness check** — `changelog` steps 2.1–2.4 (collect, skip what is in a marker or the
   `left out` line, group, filter), without drafting. Anything `changelog` would keep → say so and ask:
   `Run changelog first` (recommended — invoke `ai-sdd:changelog` for this project, then come back) /
   `Release what is there` — and say that those commits stay out of the log: the release moves the
   `since` line past them; they reach the log only by hand. An open changelog branch (`changelog`
   step 1.2) → say its items are not in this release unless it is merged first.
4. An open release: `git -C <repo> branch -r --no-merged <base> --list 'origin/release/<tag_prefix>*'`
   → show it and stop for that repo: two open release requests would both rewrite `CHANGELOG.md`
   (merge it, or delete the branch). A release that is **merged but not finished** (a `## [X.Y.Z]`
   heading with no tag, or a tag not deployed yet) does not stop a new one — say so in one line
   («1.1.0 is merged but not finished; `--finish` later takes both») and go on.

### 2. Number and content

Per repo, the proposed number comes from two places, as [`bump-version`](../bump-version/SKILL.md)
steps 2–4 do it: the script `next-version.sh` over the commits (the rule), and the table above over
`[Unreleased]` (what is described). Print the current version (or «none — first release»), the items of
`[Unreleased]` numbered and grouped by type, both numbers with their reasons, and the proposal — the one
`bump-version` step 4 recommends when they differ. A first release (script exit `2`) → first the number
question of §Versions. Then one `AskUserQuestion`:
`Release as <X.Y.Z>` (recommended) / `Change it` — free text: another number, reword item 3, keep item
5 in `[Unreleased]` for later. Recompute the proposal after items move (a kept-back Breaking item can
lower it) and show again until the user releases.

Say once: keeping an item in `[Unreleased]` only postpones **describing** it — its code is in the
default branch, so it is live already (`deploy: merge`) or ships with this tag anyway (`tag`, `tag-run`).

### 3. Version files

Two per-project keys say how the number gets into the code:

- `cmd_version` — the project's own command that sets the version, `{version}` replaced by `X.Y.Z`
  (`npm run version:set -- {version}`). Set → it runs in the worktree instead of the edits of
  `version_files`; its whole diff is shown and committed.
- `version_files` — where the number is written, each as `<file>:<key path>`: `package.json:version`,
  `app.json:expo.version`, `Cargo.toml:package.version`, `pyproject.toml:project.version`. `[]` → the
  tag is the only version (common for a service).

`version_files: []` already set → the tag only, no question. **Both keys absent** → read `<base>`, not the main checkout. Candidates: a root file that **has** the key
(`package.json` `version`, `app.json` `expo.version`, `Cargo.toml` `[package] version`,
`pyproject.toml` `[project] version`, `composer.json` `version`); and a version script of the project
(`package.json` scripts whose name holds `version` or `bump`, `scripts/*version*`). No candidate →
write `version_files: []` without asking. Otherwise ask once: the files (multi-select) / «the project's
script» (then ask for its command with `{version}`; a script that only bumps, with no way to set an
exact number, cannot be used — say so) / «none — the tag is enough». Write the answer into
`projects.<project>` in the settings file's own YAML style. Show each file's current value; when it
differs from the current tag, say so (a first release has no tag to compare with).

### 4. Write — in a worktree

1. Worktree per repo from the fresh default branch, branch `release/<tag>` (`<tag>` =
   `<tag_prefix>X.Y.Z`), named per [`../_shared/worktrees.md`](../_shared/worktrees.md) §Names and places:
   `git -C <repo> worktree add --no-track -b release/<tag> <abs repo>/.claude/worktrees/release-<tag> <base>`.
   No setup script: the version commands of item 4 need no installed dependencies.
2. **`CHANGELOG.md`** — a new heading `## [X.Y.Z] - <today YYYY-MM-DD>` right under `## [Unreleased]`;
   the released items move under it with their type headings and markers; kept-back items stay in
   `[Unreleased]`; an emptied type heading in `[Unreleased]` is removed. The `since` line becomes
   `<!-- ai-sdd: changelog since <sha40 of <base>> -->` — the commit this release branch starts from,
   up to which the staleness check looked — so whatever reaches the default branch while the release
   is open is collected by the next `changelog` run. The `left out` line is removed: everything in it
   is before the new `since`. When
   the file already ends with Keep a Changelog link references (`[Unreleased]: https://…/compare/…`),
   add the new one in the same form; otherwise add none.
3. **`release-notes/X.Y.Z.md`** — from [`templates/release-notes.md`](./templates/release-notes.md):
   the same released items, for the people who use the product — a short text that leads with what
   they can do now, grouped by what it means for them, no internal words, no ids, no hashes; breaking
   items get their own «Action required» part. `[description]` decides tone and emphasis. The text is
   in the changelog's language; the section headings stay in English (the template's), whatever that
   language is.
4. **Version** — `cmd_version` when set; otherwise the version files: only the value at each key changes, the file's formatting stays. A
   `package.json` with a lock file: `npm version <X.Y.Z> --no-git-tag-version --allow-same-version`
   in the worktree (it updates `package-lock.json` too). A `Cargo.toml`: edit the value, then
   `cargo update --workspace --offline` to bring `Cargo.lock` along; when the tool is not available,
   say so and leave the lock file to CI.
5. Show the change: `git -C <worktree> add -N release-notes/X.Y.Z.md`, then
   `git -C <worktree> diff --stat` and the full diff of `CHANGELOG.md` and the notes.

### 5. Commit, push, PR/MR — each on a yes

As `changelog` step 6 (questions, forge, temp body file, what happens to the worktree), with: commit
`chore(release): <X.Y.Z>` (staging only the files of step 4),
title `Release <X.Y.Z>`, body = the release notes + «after merge: `/ai-sdd:release <project>
--finish`». One PR/MR per project. The repo's own CI runs on it — its result is read like any other
check (`/ai-sdd:check-pr <url>` when it fails).

### 6. Handoff

Release-utilities variant of [`../_shared/handoff.md`](../_shared/handoff.md): *What I did* (per repo: current →
new version and why, items released / kept back, files written, branch, commit, PR/MR URL), *Review*
(the PR/MR, `CHANGELOG.md` and `release-notes/X.Y.Z.md` in the worktree), *Run next* — after the
merge:

```
/ai-sdd:release <projects> --finish
```

No continue-question: the merge is the user's call.

## Protocol — finish

`--finish` is safe to run again at any point: each step looks at what is already done (the tag, its
pipeline, the release page) and goes on from there.

### 1. Find what is not finished

Per repo: `git -C <repo> fetch origin --tags`. A release is not finished while it has no tag, its tag
is not deployed (`tag`, `tag-run`), or it has no release page yet — on GitHub / GitLab; on any other
forge pages cannot be checked, so there a release is finished once its tag exists and is deployed, and
its notes are printed in the run that finishes it. Take every `## [X.Y.Z]` heading of
`CHANGELOG.md` on `<base>` that is not finished — **oldest first** — and stop at the first finished
one going back. None → «nothing to finish». The release PR/MR not merged yet (the heading is only on
`release/<tag>`) → stop for that repo: «not merged yet — merge the release PR/MR, then say so».

Per release, the commit to tag = the first-parent commit of the default branch that brought its heading in:
`git -C <repo> log <base> --first-parent --diff-merges=first-parent -s --format='%H %s' -S'## [X.Y.Z]' -- CHANGELOG.md | tail -n1`
(`-s`: without it git prints the merge's diff after each line and `tail` would take a diff line).

A tag may also stand on the **tip of the release PR/MR** — the last commit of its branch, where a CI job
can tag it so that what reached the default branch while the release was open stays out of the tag. The
tip is the release commit's second parent, `git -C <repo> rev-parse -q --verify <sha>^2`, and only when
its `CHANGELOG.md` has the heading: `git -C <repo> show <tip>:CHANGELOG.md | grep -qF '## [X.Y.Z]'`. A
squash or rebase merge has no second parent — then only the release commit counts.

Then what else is in the newest tag: the newest release section's `since` sha (`git show <sha>:CHANGELOG.md`)
up to the commit its tag points at (the release commit when there is no tag yet), minus the release
commit — commits that reached the default branch while the release was open. Those `changelog` would keep → list them: «in the tag <tag>, but described under the next
version».

Print the list before doing anything: «3 releases not finished: 1.1.0 (no tag), 1.2.0 (no tag),
1.3.0 (no tag) — the deploy takes 1.3.0, which holds the other two».

### 2. Tags

Per release, oldest first. Its tag exists already → check it points at the release's commit or at the
tip of its release PR/MR (step 1; `git rev-parse <tag>^{commit}`) — either is that release's tag, and
nothing is created or pushed for it; another commit → stop and show all three, never move a tag. Otherwise
create it — running `--finish` (or saying the release is merged) is the go-ahead, no question:
`git -C <repo> tag -a <tag> <sha> -m "Release <X.Y.Z>"` (in the main checkout: a tag needs no worktree).
Then push the new tags: `git -C <repo> push origin <tag>…`.

What a push starts:
- **`tag`** — each pushed tag starts its own deploy. With more than one new tag, ask first:
  `Push only <newest>` (recommended — it holds the others; the older tags stay local, `git push origin
  <tag>` any time) / `Push all` (one deploy per tag, the newest must finish last). With one, say what it
  starts and push.
- **`merge` / `tag-run`** on GitLab — a tag push starts a pipeline unless `workflow: rules` excludes it;
  when the repo's CI does not exclude it, name the jobs it will run.

### 3. Deploy — `tag` and `tag-run` only

Only the **newest** release is deployed: its tag holds every older one, which is never deployed on its
own. Wait with the forge's *Wait until finished* command of [`../check-pr/SKILL.md`](../check-pr/SKILL.md)
§Commands (in the background or with the longest timeout, run again on a time-out; no shell loop, no
`sleep`) and read the pipeline's jobs the same way.

- **`tag`** — find the newest tag's pipeline (GitLab `glab ci list -R <repo> -r <tag>`, GitHub
  `gh run list -R <repo> --branch <tag>`), wait for it.
- **`tag-run`** — is there a pipeline on the newest tag already (same commands)?
  - none, and a deploy command exists (`deploy_run`, or the forge's default) → `AskUserQuestion`:
    `Deploy <tag> now` (naming the older versions it includes) / `Not now`. Yes → run it, print the
    pipeline's URL, wait for it. Not now → stop for that repo: «deploy later: run
    `/ai-sdd:release <project> --finish` again — or start the pipeline on `<tag>` yourself and then run
    it»;
  - none, and no deploy command (another forge, `deploy_run` not set) → no deploy question: ask once
    for the command (written into `deploy_run`) / «I'll start it myself» — the same stop as `Not now`;
  - running → wait for it; finished → read its result.
- **A forge whose pipelines cannot be read** (no `gh` / `glab`) → `deploy_check` decides when it is
  set; otherwise ask `<tag> is in production` / `Not yet` — the user's answer is the only evidence, and
  the report says so.
- Several projects → deploy them one at a time in the order of `projects:` in the settings, or the
  order the project's rules give (an API before its clients); the next one starts only after the
  previous one is green.
- **Deployed** (§How the project deploys — the deploy job succeeded and `deploy_check`, when set,
  passed) → step 4, for every release of step 1.
- `deploy_check` failed after a green deploy job → stop for that repo: «the pipeline says deployed,
  production does not run <tag>» with the check's output. No release page, no announcement.
- **Red, cancelled, or the deploy job did not run** → stop for that repo: the failing job, its log
  (`glab ci trace <job-id>` / `gh run view <run-id> --log-failed`) and «production did not get <tag>;
  the tags stay. Fix it and run the pipeline on the tag again — or release the fix as the next patch».
  No release page, no announcement.

### 4. Release page

Only for `merge`, or after a green deploy — then one page per release of step 1, oldest first. Forge
as in `changelog` step 6.2; the notes from `release-notes/X.Y.Z.md` on the default branch (written to a
temp file). A page for `<tag>` exists already → skip it. GitHub / GitLab → one `AskUserQuestion` for all
of them: `Create the release pages` / `Not now`, then per release:

- GitHub → `gh release create <tag> --title "<X.Y.Z>" --notes-file <file> --verify-tag`;
- GitLab → `glab release create <tag> --name "<X.Y.Z>" --notes-file <file>`;
- any other forge → no question: print the notes and say to create a release for `<tag>` there.

### 5. Announcement — only on an explicit yes

`release_announce` (per project, free text) says where the release is announced — a chat channel, a
mailing list, a status page — and how: a connected tool (a Slack or mail MCP), or a command whose
secret lives in an environment variable named there (`SLACK_RELEASE_WEBHOOK`). The skill:

1. drafts **one** message from the release notes of every release of step 1 (shorter: what is new,
   the link to the release page when there is one);
2. shows the draft and the exact destination, and asks: `Send it` / `Change it` / `Don't send`;
3. sends only on `Send it`, by the tool or the command named in `release_announce`. A secret is named,
   never read, printed or written anywhere; the command gets it from the environment.

Key absent → print the draft for the user to post; ask nothing.

### 6. Handoff

*What I did* (per repo: the releases finished, each tag and the commit it points at; the deploy — not needed (`merge`), green
with the pipeline URL, red with the failing job, or not started; the release page URL; the announcement
sent / printed / not sent; the commits in the tag that wait for the next version), *Review* (the
release page or the printed notes, the deploy pipeline), *Run next* = **Done**, or — deploy not
started or red — `/ai-sdd:release <projects> --finish` once it should go on.

## Definition of Done

- prepare: each project has a branch with `## [X.Y.Z] - date` in `CHANGELOG.md`, `release-notes/X.Y.Z.md`
  and its version files at `X.Y.Z`; the number follows the table or the user's explicit choice; no
  item was lost (every unreleased item is either released or still in `[Unreleased]`).
- finish: the tag points at the commit that merged the release, or at the release PR/MR's tip where a
  CI job tagged it; with `tag` / `tag-run` the release
  page and the announcement came only after the tag's deploy job succeeded and `deploy_check` (when
  set) passed; a deploy started only on a
  yes; nothing was announced without an explicit yes; no secret appeared in any output or file.
- Nothing committed, pushed, published or sent without the user's yes (the tag: on `--finish` itself);
  no main checkout changed branch or files.

## Anti-patterns

- **Tagging before the release PR/MR is merged** — the tag would point at a commit that is not on the
  default branch.
- **A release page or an announcement before production has the version** — with `tag` / `tag-run`
  they wait for a green deploy.
- **A number from the commit count or the date** — the number says what kind of change it is.
- **Release notes that repeat the changelog** — the changelog is a list for anyone tracking changes;
  the notes tell users what is new for them.
- **Moving a tag** to fix a mistake — release the next patch instead.
- **Reading a webhook URL or token** to send the announcement — name the variable, let the command read it.

## References

- [`templates/release-notes.md`](./templates/release-notes.md) — the notes.
- [`../changelog/SKILL.md`](../changelog/SKILL.md) — fills `[Unreleased]`.
- [`../bump-version/SKILL.md`](../bump-version/SKILL.md) and its `scripts/next-version.sh` — the number by the rule.
- [`../check-pr/SKILL.md`](../check-pr/SKILL.md) §Detect the forge.
