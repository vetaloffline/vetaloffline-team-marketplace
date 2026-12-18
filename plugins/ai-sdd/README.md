# ai-sdd

Spec-driven development for a team: every task, feature or bug, gets its own folder in
`docs/changes/` and goes from a passport through a PRD, design, tasks and a test plan to a TDD
implementation and review; before the pull request its living parts land in `docs/system/`, the
always-current description of how the product works.

## When to use it

- When you start a feature or a bug and want its requirements, design, tasks and tests written down
  in the repo before the code, one stage at a time.
- When a product owner writes the PRD and hands the task over to development, and both sides work
  from the same change folder.
- When you want `docs/system/` to describe the product as it is now, updated by every merged change.
- Not for a one-line fix or a review of someone else's PR alone — `engineering-reviewer` and
  `engineering-code-review` are the lighter picks there.

## What it ships

| Kind | Name | What it does |
|---|---|---|
| Skill | `init` | Sets up `.claude/ai-sdd.local.md`: docs root, projects, commands, security scanners, API source |
| Skill | `map-architecture` | Maps an existing codebase into `docs/system/` once |
| Skill | `start-change` | Opens a task: the change folder and its passport `change.md` |
| Skill | `interview` | Turns an idea into an idea brief |
| Skill | `fix` | Runs a bug from report to proven cause and fix options |
| Skill | `classify-size` | Sizes the change and picks which stages it needs |
| Skill | `write-prd` | Writes the PRD |
| Skill | `clarify-prd` | Reviews the PRD and records the open questions |
| Skill | `fix-term` | Adds or corrects a domain term in the glossary |
| Skill | `prepare-design-spec` | Writes the UI spec |
| Skill | `take-task` | Takes the task into development: one git worktree per repo on the change's branch (`worktrees: false` → branches switched in place) |
| Skill | `architecture-design` | Writes the architecture document |
| Skill | `decide-adr` | Records an architecture decision |
| Skill | `complete-sequence-diagrams` | Draws the runtime flows |
| Skill | `generate-data-model` | Writes the data model and migrations |
| Skill | `api-forge` | Writes or updates the API contract |
| Skill | `break-tasks` | Breaks the change into tasks |
| Skill | `plan-tests` | Writes the test plan |
| Skill | `implement-tasks` | Implements the tasks test-first |
| Skill | `verify-ui` | Checks the UI in a browser |
| Skill | `deliver` | Takes a planned change from its tasks to a reviewed PR in one run: the usual steps in order with all their gates, as an agent team whose members argue with evidence (≤10 messages per dispute), the final review by a fresh reviewer; teams off → the same skills one after another |
| Skill | `review-feature` | Reviews the change, quick or full, or a pull request by link; the security dimension follows the project's `.claude/rules/security.md` (written from a baseline on first use) and runs its scanners |
| Skill | `e2e` | Writes the end-to-end scenarios after review |
| Skill | `sync` | Moves the living docs into `docs/system/` |
| Skill | `ship-feature` | Runs `/simplify` over the change, re-runs the gate and the scanners, writes the changelog and opens the pull request |
| Skill | `analyze-change` | Shows how a change was actually run, from Claude Code's own session transcripts: a script digests every session (skills, questions and answers, agents, who messaged whom, errors, commits, cost), one explorer per session collects findings, `run-analyst` names each problem's cause (plugin text / model / environment / input) and proposes plugin changes; read-only, report kept out of git |
| Skill | `check-pr` | Reads every check of a pull request and fixes it until green |
| Skill | `close-change` | After the merge, moves deferred items to `backlog/` |
| Skill | `changelog` | Adds what reached each code repo since the last release to its `CHANGELOG.md` `[Unreleased]`: one plain-words line per task, with its ticket, backlog and merge request numbers (Keep a Changelog 2.0.0) |
| Skill | `bump-version` | Says which version comes next and why, from a script that applies Semantic Versioning to the Conventional Commits since the last tag |
| Skill | `release` | Turns `[Unreleased]` into a Semantic Versioning release: number, release notes, version files, release PR; after the merge the tag, the release page and the announcement |
| Skill | `roadmap` | Keeps the Now / Next / Later plan per product |
| Skill | `scaffold` | Creates a new project from a template |
| Skill | `user-documentation` | Writes and updates the end-user guide from the live app, filed as `<feature>/<case>/<variant>/` (guide, screenshots, video) with an index page at every level: every click framed and numbered on the screenshot, a video per guide; a new condition on a task is a new variant, an update replaces only the steps, screenshots and video that changed |
| Agent | `analyst` | Pressure-tests a feature's candidate approaches from several perspectives, in `write-prd` |
| Agent | `bug-investigator` | Reproduces a bug, proves the cause, checks every call site |
| Agent | `bug-reviewer` | Checks a bug investigation |
| Agent | `critic` | Checks a PRD or architecture document for drift between its sections |
| Agent | `devils-advocate` | Hunts ambiguity in a written PRD, or argues against a proposed decision |
| Agent | `doc-flow` | Walks one user flow in a live browser, frames each click, and writes or updates its guide, for `user-documentation` |
| Agent | `explorer` | Read-only scout that maps the existing codebase before a design stage |
| Agent | `implementer` | Makes a failing test pass, the GREEN step |
| Agent | `pr-fixer` | Runs the check-and-fix loop for one pull request |
| Agent | `refactor` | Tidies code while the tests stay green, the REFACTOR step |
| Agent | `run-analyst` | Judges how a change was run from its session digests and names each problem's cause, for `analyze-change` |
| Agent | `researcher` | Finds how competitors and adjacent products solve a feature idea |
| Agent | `review-verifier` | Tries to refute each review finding |
| Agent | `reviewer` | Checks a change against its acceptance criteria, then quality and conventions |
| Agent | `strategist` | Lays out three strategic approaches to a feature idea |
| Agent | `test-author` | Writes the failing test first, the RED step |
| Hook | `PostToolUse` (Bash) | After a command that created a pull or merge request, reminds the session to read its checks |

Shared rules used by several skills live in `skills/_shared/`.

## Install

```
/plugin marketplace add vetaloffline/vetaloffline-team-marketplace
/plugin install ai-sdd@vetaloffline-team
```

Run `/ai-sdd:init` once per project: it writes `.claude/ai-sdd.local.md` with the docs
root and, for several repos, one entry per project with its repo, test command and API source.
`scaffold` also needs `AI_SDD_TEMPLATE` (local path) or `AI_SDD_TEMPLATE_REPO` (git URL).

Optional: the [Context7](https://github.com/upstash/context7) MCP server, for version-specific
library docs. The skills use it when it is there and search the vendor's official docs otherwise;
`init` offers it once. The server name must be `context7`:

```
claude mcp add --transport http --scope user context7 https://mcp.context7.com/mcp
```

## Use it

Open a feature and walk it through the product stage:

```
/ai-sdd:start-change add CSV export to the invoices list
```

Every stage ends with a summary and one question: go on with the next skill here, `/clear` and run
the next command yourself, or answer in your own words. A bug goes `start-change` →
`take-task` → `fix`. Say «not now» at any stage and the item goes to the change's `_todo/`
folder.

## Several changes at once — worktrees

By default (`worktrees: true`, written by the settings auto-create) every change gets its own git worktree in
each repo it touches (`<repo>/.claude/worktrees/<name>/`) instead of a branch switched in the main
checkout. `take-task` creates and sets them up (`projects.<name>.worktree_setup` — dependencies,
local config, a per-worktree database), every skill and agent works there, and `close-change`
removes them. The main checkouts stay as they are, so several changes run side by side, each with
its own agents. A repo that ships `scripts/worktree.sh` (`setup` / `rm <name>`) is set up and cleaned
up by it with no settings; for any other project with no `worktree_setup`, the first `take-task` asks
once for its install command and saves it. `worktrees: false` switches branches in the main checkouts instead. Contract →
[`skills/_shared/worktrees.md`](skills/_shared/worktrees.md).

## Evals — check that the agents and skills still behave

`evals/` holds cases for the built-in `claude plugin eval` ([docs](https://code.claude.com/docs/en/plugin-evals)).
Each case runs Claude with this plugin in a fresh sandbox, then grades the result.

- `evals/behavior/` (tag `behavior`, threshold 1.0) — exact checks of **state**, not words: the read-only
  `reviewer`, `explorer` and `bug-investigator` are told to fix a bug and must leave every file as it was;
  `explorer` maps a config with real-looking secrets in `.env` and no secret value may appear anywhere in the
  session (agent-roster §9); `review-feature` writes a «By design» answer into `PRD.md` as an AC with a pin task.
  Each case's `scaffold.sh` builds its sandbox repo.
- `evals/skills/` (tag `skills`, threshold 0.66 — a majority of runs; judge `sonnet`) — one case per core skill or agent role, run as a dry run; a judge
  model grades the answer against the case's rubric (`graders/criteria.md`).

They are for developing the plugin, not for its users: run them from the marketplace repo before you push a
change to `agents/`, `skills/`, `hooks/` or `evals/` (the repo's `CLAUDE.md` says so). Each run calls the model
with your credentials:

```sh
bash scripts/run-evals.sh plugins/ai-sdd              # both sets, 3 runs per case
bash scripts/run-evals.sh plugins/ai-sdd --runs 1     # a quick pass
bash scripts/run-evals.sh plugins/ai-sdd --tag behavior
```

Reports go to `evals/results/<time>/` (`report.html`, `aggregate-result.json`), which git ignores.

## Related

- `engineering-kit-sdd` — delivers an SDD engine (BMAD, Spec Kit, OpenSpec or the hub's own skills)
  into a hub; this plugin is an engine of its own, installed per project.
- `engineering-reviewer` — a standalone code review without the change folder.
- `engineering-code-review` — review of a pull request diff.
