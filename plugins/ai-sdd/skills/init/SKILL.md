---
name: init
agents: []
description: >-
  Use once per workspace (and again whenever the layout changes) to set up the plugin's settings
  file .claude/ai-sdd.local.md by asking instead of guessing: where the docs live, which projects
  exist and which repo holds each, where each project's API contract lives and how it is produced,
  which document holds the project's API rules, how each repo runs its tests and linters and its
  security scanners (secret scan, dependency audit — and whether CI runs them), whether
  there is a separate end-to-end suite, and the per-developer pipeline preferences; offers a
  Claude Code deny rule so a pull/merge request is never merged from Claude. Detects
  candidates first and asks the user to confirm them. Triggers on "init ai-sdd", "set up ai-sdd",
  "configure the plugin", "/ai-sdd:init", "налаштуй ai-sdd", "ініціалізуй плагін". Re-runnable:
  existing values are the recommended answers; `--section=<name>` re-asks one part only.
  Output: .claude/ai-sdd.local.md (created or updated) + .gitignore patch + the merge deny rules in
  .claude/settings.json or .claude/settings.local.json when the user accepts them.
triggers:
  - /ai-sdd:init
  - init ai-sdd
  - set up ai-sdd
  - configure the plugin
  - налаштуй ai-sdd
  - ініціалізуй плагін
owner: vitalii.motylevskyi@webpros.com
---

# Skill: init

Asks every question the pipeline would otherwise ask piecemeal later, and writes the answers into
the settings file `.claude/ai-sdd.local.md` — the file every skill reads
([`../implement-tasks/references/settings.md`](../implement-tasks/references/settings.md)). The
skills carry no paths and no conventions of any particular workspace; whatever a workspace needs
beyond the defaults gets into the settings file through this skill.

The settings file stays **per-developer** (`.gitignore` covers `.claude/*.local.md`), so each
developer runs `init` once on their machine. Detection makes that cheap: most answers are
«confirm what I found».

Every question follows [`../_shared/ask-style.md`](../_shared/ask-style.md) — in the user's
language, every term glossed, action-form labels. A detected value is the «(Recommended)» first
option; an existing settings value beats a detected one.

## Inputs

- The workspace root (the current directory).
- `.claude/ai-sdd.local.md` if present — its values are the recommended answers; keys this skill
  does not ask about are kept untouched.
- Optional `--section=<docs|projects|api|commands|e2e|docs-lookup|pipeline|merge-guard>` — re-ask that part only; the
  rest of the file is not touched.

## Protocol

### 0. Read what exists

1. Read `.claude/ai-sdd.local.md` if present. Absent → start from the documented defaults in
   [`settings.md`](../implement-tasks/references/settings.md) §The documented frontmatter.
2. Say which mode runs: «first set-up» or «updating the existing file — current values are
   pre-selected».

### 1. Detect (no questions yet)

Collect candidates in one pass and keep the evidence (the file that made each one):

- **Docs root** — a folder holding `system/` or `changes/` (`docs/` first).
- **Repos** — the workspace root if it is a git repo, git repos one and two levels below it, and
  repos the existing settings already name. A folder under `.claude/worktrees/` or `.worktrees/` is a
  worktree of a repo, not a repo — skip it (test with `git -C <dir> rev-parse --git-common-dir`: it
  points outside the folder). Each repo is a candidate project, named after its
  folder.
- **API source per repo** — the signals in [`../api-forge/SKILL.md`](../api-forge/SKILL.md)
  §API source → Detection; plus any other hand-written contract file (a schema or IDL document the
  repo's README or build points at), a script that builds or checks it, and a rules document next
  to it (a `README.md` in the contract folder, an API section in `CLAUDE.md` / `AGENTS.md`).
- **Commands per repo** — per [`../implement-tasks/references/command-detection.md`](../implement-tasks/references/command-detection.md).
- **Security scanners per repo** — `cmd_secrets` / `cmd_audit` per
  [`command-detection.md`](../implement-tasks/references/command-detection.md) §Security scanners, and
  whether the repo's CI runs a secret scan and a dependency audit (job name, and blocking or
  `allow_failure`).
- **End-to-end suite** — per [`../e2e/SKILL.md`](../e2e/SKILL.md) §Where the suite lives, step 1.

Print a short table of what was found, one row per repo, before the first question.

### 2. Docs root (`docs_root`)

One question: the detected folder / «a separate docs repo — give the path» / keep the current
value. The path is relative to the workspace root.

### 3. Projects (`projects.<name>.repo`)

1. One multi-select question: which detected repos are projects of this workspace (a project =
   one `system/services/<project>` folder in the docs). Names default to the folder name; the
   user may rename.
2. One question for missing ones: «a project whose repo was not found — give the name and the
   path» / «none».
3. Paths are written relative to the workspace root (`../other-repo` is valid). A path that is not
   a git repo is reported and not written.

A single-repo workspace with one project → write nothing under `projects:` (the default is one
project at `.`) and say so.

### 4. API source per project (`projects.<name>.api`)

For each project, one question with the detected kind first. The options are the modes
`api-forge` reads ([`../api-forge/SKILL.md`](../api-forge/SKILL.md) §API source):

| Option | Written as |
|---|---|
| A hand-written contract file or fragment tree | `mode: spec`, `path` |
| Comments/attributes in code that a tool turns into a contract | `mode: annotations`, `path`, `generate`, `generated` |
| A contract produced by a script from the code | `mode: generated`, `generate`, `generated` |
| No contract in code; the docs hold it | `mode: docs` |
| No external API | `mode: none` |

Then, for the chosen mode, one question per value detection did not settle: the contract `path`;
`repo` when the contract lives in another repo than the code (path from the workspace root,
`"."` = the workspace root); `generate`; `generated`.

**Rules (`api.rules`) — always asked when the mode is not `none` or `docs`.** The document that
states this project's API conventions: format, naming, error shape, versioning, how a release is
described, how a change is checked for compatibility. `api-forge` follows that document over its
own defaults. Options: the detected rules document / «give the path» / «none — use the plugin's
defaults». When the contract is not in the format the plugin's defaults assume, say so in the
description: without a rules document the defaults would be applied to it.

### 5. Commands per project (`projects.<name>.cmd_*`)

Show the detected `cmd_test_unit` / `cmd_test_integration` / `cmd_lint` / `cmd_vet` per repo in
one question: «keep detection» (writes nothing — detection runs each time) / «pin these commands»
(writes them) / «I give my own». In a multi-repo workspace the top-level `cmd_*` stay empty.

Then the security scanners, one question per project: the proposed `cmd_secrets` and `cmd_audit`
(«write these (Recommended)» / «I give my own» / «none — the security review says "not set"»). They
are always written when confirmed — unlike the test commands they are never detected at run time.
Say in the question that they are not part of the per-task gate: `review-feature` and `ship-feature`
run them. A repo whose CI runs no secret scan or no dependency audit is named in the handoff (step 9)
as a gap; this skill never edits CI.

### 5a. Worktrees (`worktrees`, `projects.<name>.worktree_setup` / `worktree_teardown`)

One question: «each change in its own git worktrees — several changes side by side, main checkouts
never switched (Recommended, the default)» (`worktrees: true`) / «branches in the main checkouts»
(`worktrees: false`) — explained per [`../_shared/worktrees.md`](../_shared/worktrees.md). On `true`, per
project: a repo with an executable `scripts/worktree.sh` → write `worktree_setup: "scripts/worktree.sh setup"`
and `worktree_teardown: "bash {path}/scripts/worktree.sh rm {name}"` without asking and say so
([`../_shared/worktrees.md`](../_shared/worktrees.md) §The repo's worktree script). Otherwise one
question: the setup command run inside a new worktree after the `.worktreeinclude` files are copied in
(a detected install command / «give my own» / «none — the copy only») and, when the setup creates
something outside the folder (a database, containers, images), its teardown command with `{name}` / `{path}` — it must remove all of it ([`../_shared/worktrees.md`](../_shared/worktrees.md) §The repo's worktree script: with Compose, `down -v --rmi local --remove-orphans`). Then check every repo's `.gitignore` for `.claude/worktrees/` and report the
ones without it.

### 6. End-to-end suite (`e2e`)

One question as in [`../e2e/SKILL.md`](../e2e/SKILL.md) §Where the suite lives, steps 2–3, several
answers allowed: the found suites (one → `e2e: { repo, path }`; several → a list, each with its
`name`, `levels` and `projects`; plus `cmd_up` / `cmd_down` / `cmd_run` / `rules` when detected — for a Compose `cmd_up` propose `docker compose <same flags> rm -sf` as `cmd_down` (stops and removes the containers, keeps volumes), never `down -v`) / «decide later»
(`e2e: {}`) / «no end-to-end tests» (`e2e: off`). The harness for a new folder is created by
`e2e`, not here.

### 7. Library docs (`docs_lookup`)

Check whether the tools `mcp__context7__resolve-library-id` and `mcp__context7__query-docs` are
available. Present → write `docs_lookup: context7` and say so; no question. Absent → the question
in [`../_shared/external-facts.md`](../_shared/external-facts.md) §When Context7 is not installed.

### 8. Pipeline preferences

One question first: «keep the defaults (Recommended)» / «walk through them». Walking through asks,
grouped, `interview_depth`, `branch_strategy`, `base_sync`, `simplify_before_mr`, `security_review_before_mr`, `review_min_confidence`, `pr_draft`, `user_guide` (only `dir` and `url`), `tdd`, `isolation` +
`max_parallel_agents`, `auto_commit`, and the `model_*` / `effort_*` roles — each with its allowed values
from [`settings.md`](../implement-tasks/references/settings.md) §What each key does. For `pr_draft`,
recommend `early` when the projects' CI runs only for an open PR/MR (a GitLab job or `workflow:` rule on
`$CI_PIPELINE_SOURCE == "merge_request_event"`, a GitHub workflow with only `on: pull_request`), else `off`.

### 8a. Merge guard (`--section=merge-guard`)

The plugin never merges a PR/MR, but that is an instruction to the model. A Claude Code permission
`deny` rule blocks the command itself: it also matches inside a compound command (`cd x && gh pr merge 5`),
an `allow` rule in any other settings file cannot override it, and it applies without the folder being
trusted.

1. Read `permissions.deny` in `.claude/settings.json`, `.claude/settings.local.json` and
   `~/.claude/settings.json`. Both `"Bash(gh pr merge *)"` and `"Bash(glab mr merge *)"` already there
   → say so and skip. (`Bash(gh pr merge *)` also matches the bare `gh pr merge`.)
2. Otherwise one question — show the two rules and say what they cover:
   - **«Add for the whole team (Recommended)»** → `.claude/settings.json`, the shared project settings;
     the user commits it with their next change.
   - **«Add only for me»** → `.claude/settings.local.json`; it stays out of git.
   - **«Not now».**
   Say plainly: merging stays possible for the user in the forge's web UI or their own terminal; the
   rule matches the command text only, so another form (`gh api …/merge`, `glab api …`) is not caught —
   branch protection on the forge is the real boundary.
3. Writing (step 9): parse the JSON file, add only the missing rules to `permissions.deny`, keep every
   other key and rule as it is, and write valid JSON; a missing file is created as
   `{ "permissions": { "deny": [ … ] } }`. Never stage or commit it.

### 9. Write

1. Show the resulting frontmatter as a diff against the current file (or in full on first set-up)
   and ask once: «write it» / «change a section» (back to that step) / «cancel».
2. Write `.claude/ai-sdd.local.md`: the frontmatter with its inline comments, then the «What each
   key does» body from [`settings.md`](../implement-tasks/references/settings.md) when the file is
   new. Keys the user did not answer keep their value; unknown keys stay.
3. Patch `.gitignore` as [`settings.md`](../implement-tasks/references/settings.md) §Auto-create
   step 2 says.
3a. The merge deny rules, when accepted in step 8a, into the file the user chose — shown in the step-1
   diff with the rest.
4. Handoff per [`../_shared/handoff.md`](../_shared/handoff.md) (utility variant): *What I did*
   (sections answered, keys written; per repo whose CI runs no secret scan or no dependency audit,
   one line «<repo>: CI runs no <scanner> — add it as a change of its own (`/ai-sdd:start-change`)») +
   *Review* (`.claude/ai-sdd.local.md`) + *Run next*:
   `/ai-sdd:map-architecture` when `system/` has no architecture yet, else `/ai-sdd:start-change`.

## Definition of Done

- `.claude/ai-sdd.local.md` exists, parses, and holds every answered value; nothing else in the
  workspace changed except the `.gitignore` patch and, when the user accepted them, the merge deny
  rules in the settings file they chose (still valid JSON, every other rule kept).
- Every project written has a `repo` that is a git repo; every `api` written has a `mode`.
- The user confirmed the final diff.

## Anti-patterns

- **Writing a guessed value without asking.** Detection proposes; the user confirms.
- **Committing the settings file.** It stays out of git; do not stage it, do not remove the
  `.gitignore` rule.
- **Absolute paths.** Paths are relative to the workspace root so the same answers work wherever
  the workspace is checked out.
- **Editing a project's CI.** A missing scanner in CI is reported, never added here: it is a change of
  its own, with its own review.
- **Putting a workspace's conventions into a skill.** They go into the settings file, or into the
  rules document the settings point at.
- **Re-asking a whole file to change one value.** Use `--section`.
- **Rewriting a Claude Code settings file.** Add the missing deny rules only; another rule, key or
  formatting choice of the team is not yours to change.
- **Calling the deny rule a security boundary.** It stops the usual command, not every way to merge;
  say so when offering it.
