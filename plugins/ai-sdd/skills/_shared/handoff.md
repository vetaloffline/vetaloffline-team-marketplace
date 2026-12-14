# Stage handoff — what every skill prints when it finishes (the output contract)

> **Reference-only.** Not a skill. **Every** skill ends by emitting the handoff block defined here —
> as its **last output**, after it has proposed its commit. The format lives only in this file; each
> skill keeps a one-line pointer and supplies its own *What I did* / *Review* / *next command*. This
> exists because a bare «Next: …» line is hard to act on — the user can't tell what changed, which
> files to open, or what to run next without scrolling back. After the block the skill **asks** whether
> to go on (§Continue) — so the user never has to type the next command by hand unless they want a
> fresh context.

## TL;DR (short intro)

At the end, every step (skill) **always** prints the same handoff block with three sections:

1. **What I did** — what the stage did + which commit it proposed (don't make the user scroll up).
2. **Review before continuing** — links to the files the stage created/changed that should be
   checked at this gate (real `docs/changes/<id>/…` paths — clickable/copyable).
3. **Run next** — the next command `/ai-sdd:<next> <id>` (the change id, see [`docs-layout.md`](./docs-layout.md)) in a **fenced block** (copied in one
   click) + a skip alternative, if there is one.

Then one question (§Continue): **go on with the next skill** here, **`/clear` and run it yourself**, or
**something else** in your own words.

This removes the main pain: «the output is poor, hard to copy and to check» — and the second one:
«I have to type every next command by hand».

---

## The block (sectioned format)

```md
## ✅ <skill> — <id>

**What I did**
- <1–3 bullets: the artifact(s) produced/changed + the commit proposed>

**Review before continuing**
- `docs/changes/<id>/<file>` — <what to check here>
- `docs/changes/<id>/<file2>` — <…>

**Run next**
```
/ai-sdd:<next> <id>
```
↳ or `/ai-sdd:<alt> <id>` to <skip condition>   ← only when a real skip exists
```

Rules for filling it:

- **Always emit it** as the final output, once per run, after the commit is proposed. Never end a
  skill on a bare «Next: X».
- **What I did** — concrete and self-contained: name the files written and the proposed commit
  message, so the user doesn't scroll up to reconstruct it.
- **State the size used.** *What I did* names the `feature_size` the stage worked at — «size M (from
  `.size`)»; if the stage had to **default** because `.size` was missing, say so loudly — «size M
  (default — no `.size`; run `/ai-sdd:classify-size <id>`)» — so a missing size surfaces at this gate,
  not three stages later. (`write-prd` establishes `.size` at the start, so this should be rare.)
- **Review before continuing** — list **every artifact this stage wrote or changed**, each as a real
  `docs/changes/<id>/…` path (or a `docs/system/…` path for what went straight into the living docs — an ADR, a glossary term, the architecture map) plus a one-liner
  on what to eyeball. This *is* the per-gate review checklist.
- **Run next** — the next command in **`/ai-sdd:<name> <id>`** form inside a fenced code block (so the
  user copies it in one click after a `/clear`). Pick the one route that fits this run (the stage knows
  whether the schema / contract / UI changes); add a `↳ or …` skip-alternative **only** when one
  genuinely exists (see the table).
- Keep the `<id>` substituted with the real change id (`2026-11-05-feature-invoice-csv-export`) — never leave
  the literal `<id>` in the printed block.

## Continue — ask, then run the next skill yourself

Right after the block (it stays the last thing *printed*), ask **one** `AskUserQuestion` in the user's
language, per [`ask-style.md`](./ask-style.md). Exactly two options; the tool always adds a free-text
answer as the third:

| Option | What happens |
|---|---|
| **Next: `/ai-sdd:<next> <id>`** (recommended) | invoke the next skill yourself, in this session, with the Skill tool (`ai-sdd:<next>`, argument `<id>`); it then runs its own protocol from step 1. The conversation keeps its context — fine for the next stage, which re-reads its inputs from disk anyway |
| **`/clear` — I'll run it myself** | stop. The user clears the context and runs the command from *Run next* |
| *Other* (free text) | do what the user wrote — fix something first, take the `↳` alternative, ask a question. Do **not** start the next skill unless the answer says so |

Rules:

- The question **is** the review gate: its text points at *Review before continuing* — «check the files
  above, then pick». It never hides or replaces the block.
- **Before `review-feature`** (from `implement-tasks` or a standalone `verify-ui` PASS) the **`/clear`**
  option is the recommended one: the review is meant to start without the implementation's context.
  Going on here is still allowed — the `reviewer` agent re-reads everything in its own clean context.
- **Loop-back** — the question offers the loop-back skill (`implement-tasks`); going on here is the
  natural choice, since `/clear` would throw away the findings being fixed.
- **Utility** — offer to return to the backbone stage it was called from.
- **No question** — stop after the block where the next step is not this user's to run in this session:
  - the hand-over from the PM to development (`clarify-prd` / `prepare-design-spec` in the product stage → `take-task`) — another person takes it, after the hand-over PR is merged;
  - `start-change` leaving the change `draft`;
  - **Done** (`ship-feature`, standalone `check-pr`, `close-change`) — merging is the user's call and may come days later; `close-change` runs whenever it has;
  - a nested call that returns to its caller (`verify-ui` inside `implement-tasks`, `check-pr` from `ship-feature`, `classify-size` / `fix-term` from a running stage) — the caller continues instead.
- **One step per answer.** A «yes» runs exactly the next skill; that skill ends with its own block and
  its own question. Never chain several stages on one answer, and never skip a stage's own gates.
- A skill that cannot ask (no `AskUserQuestion` — a headless run) only prints the block.

## Variants

- **Backbone forward handoff** (`start-change → … → clarify-prd → [prepare-design-spec] ⇒ take-task → architecture-design → … → review-feature → [e2e →] sync → ship-feature`; ⇒ is the hand-over from the PM to development, docs-layout §Product stage and development stage): the next stage; §Continue asks next / `/clear` / other.
- **Loop-back** (`review-feature → implement-tasks` on `CHANGES REQUESTED`; `e2e → implement-tasks` on `FAIL`): the fixes are already fix tasks in
  `tasks.json` (`R…` from review, `E…` from e2e), so `/clear` loses nothing; *Run next* = `/ai-sdd:implement-tasks <id>` (it runs only the open tasks), then re-review the changed surface (after `e2e`: `review-feature`, then `e2e` again).
- **Terminal** (`ship-feature`, `close-change`): there is no `/ai-sdd:` successor in this session. `ship-feature`: *Run next* becomes **Done** — the PR command/URL
  + «merging to main is your call — whenever the PRs are merged, run `/ai-sdd:close-change <id>`». `close-change`: **Done** + the production checklist. `ship-feature` still prints *What I did* (incl. the `check-pr` report and its end state —
  all green / waiting on the user / stopped) + *Review* (the changelog + PR).
- **Utility** (`classify-size`, `fix-term`, `decide-adr`, `roadmap`, `user-documentation`): called ad-hoc, not a gate.
  *Run next* = «resume your backbone stage», naming the likely one (e.g. `/ai-sdd:architecture-design <id>`). Print *What I did* + *Review*
  (the one file it wrote).
- **Release utilities** (`changelog`, `release`; `bump-version` prints only a short report, or hands over to `release`): work on code repos, outside any change, so there is no `<id>`. Heading `## ✅ <skill> — <projects>`; *What I did* per repo; *Review* = the files in each repo's worktree (`<repo>/.claude/worktrees/<name>/CHANGELOG.md`) and the PR/MR; *Run next* = the next release command — `changelog` → `/ai-sdd:release <projects>`, `release` → `/ai-sdd:release <projects> --finish`, `release --finish` → **Done**. No continue-question: a merge comes in between, and it is the user's. A repo with nothing to do gets one line, «nothing new».
- **`check-pr`** — standalone: *Run next* = **Done** (all green, merge is your call) or the open question; called from `ship-feature`: return to its step 7.
- **`verify-ui` inside `implement-tasks`** — no block of its own: the verdict returns to `implement-tasks` step 10. Standalone it prints the block (PASS → `review-feature`, FAIL → `implement-tasks`).

## Canonical sequence (stage → review-files → next)

| Stage | Review before continuing (files written) | Run next |
|---|---|---|
| `start-change` | `changes/<id>/change.md` (+ the PM's docs branch in the product stage) | product stage: `/ai-sdd:interview <id>` · development takes it now (bug, one person): `/ai-sdd:take-task <id>` · draft: `/ai-sdd:start-change <id>` (PM) or `/ai-sdd:take-task <id>` (development) when it is taken |
| `interview` | `changes/<id>/idea-brief.md` | `/ai-sdd:write-prd <id>` · greenfield: `/ai-sdd:scaffold` (no commit yet), or `/ai-sdd:start-change <id>` in an empty repo without a template |
| `scaffold` | the new repo + its `docs/changes/<id>/` | `/ai-sdd:take-task <id>` (takes the foundation change into development), then `/ai-sdd:map-architecture <id>` |
| `take-task` | `changes/<id>/change.md` (`in-progress`, the development branch per repo) | feature: `/ai-sdd:architecture-design <id>` · bug: `/ai-sdd:fix <id>` · foundation: `/ai-sdd:map-architecture <id>` |
| `map-architecture` | `system/architecture.md`, `system/services/<project>/architecture.md` (greenfield: + `system/services/<project>/adr/` or `system/adr/` + `changes/<id>/tasks/tasks.json`) | brownfield, no change: `/ai-sdd:start-change <description>` · foundation from a template: `/ai-sdd:sync <id>` · greenfield: `/ai-sdd:implement-tasks <id>` · inside a change: its next missing stage |
| `fix` | `changes/<id>/PRD.md` (bug investigation + fix decision), `change.md` `touches:` | `/ai-sdd:clarify-prd <id>` |
| `write-prd` | `changes/<id>/PRD.md`, `.size` | `/ai-sdd:clarify-prd <id>` |
| `clarify-prd` | `changes/<id>/PRD.md` (tightened; product stage: + `change.md` `ready-for-dev` on hand-over) | product stage: UI work → `/ai-sdd:prepare-design-spec <id>`, else hand over → a developer runs `/ai-sdd:take-task <id>` · feature in development: `/ai-sdd:architecture-design <id>` (UI work: `/ai-sdd:prepare-design-spec <id>` first) · bug: the first stage the PRD §4 route impact marks «yes» — `/ai-sdd:architecture-design <id>` (structure) → `/ai-sdd:complete-sequence-diagrams <id>` (flow) → `/ai-sdd:generate-data-model <id>` (schema) → `/ai-sdd:api-forge <id>` (contract) ↳ none → `/ai-sdd:break-tasks <id>` |
| `prepare-design-spec` | `changes/<id>/design-spec.md`, `design/` (product stage: + `change.md` `ready-for-dev` on hand-over) | product stage: hand over → a developer runs `/ai-sdd:take-task <id>` · in development: `/ai-sdd:architecture-design <id>` |
| `architecture-design` | `changes/<id>/sad.md` (C4 §3/§5 + `target_surfaces`) + ADRs in `system/…/adr/` | `/ai-sdd:complete-sequence-diagrams <id>` |
| `complete-sequence-diagrams` | `sad.md` §6 (flows + the `### Coverage: US/AC → flows` block) | `/ai-sdd:generate-data-model <id>` ↳ or `/ai-sdd:api-forge <id>` / `/ai-sdd:break-tasks <id>` when no schema / contract changes |
| `generate-data-model` | `data-model.md` + staged `migrations/` | `/ai-sdd:api-forge <id>` ↳ or `/ai-sdd:break-tasks <id>` when no contract changes |
| `api-forge` | the API source it edited (per API mode) + `contracts/` (`api-sync-report.md`, `events.md`) | `/ai-sdd:break-tasks <id>` |
| `break-tasks` | `tasks/` + `tasks.json` | `/ai-sdd:plan-tests <id>` ↳ then `/ai-sdd:implement-tasks <id>` |
| `plan-tests` | `test-plan.md` (or `PRD.md` `## Test plan` for XS/S) | `/ai-sdd:implement-tasks <id>` |
| `implement-tasks` | the committed diff (code + tests) + `tasks/tracker.md` | `/ai-sdd:review-feature <id>` |
| `verify-ui` | `_review/verify-ui.md` + `_review/verify-ui/` screenshots | PASS: `/ai-sdd:review-feature <id>` · FAIL: `/ai-sdd:implement-tasks <id>` (no `/clear`) |
| `review-feature` | `_review/review-<date>.md` (+ `tasks/tasks.json` when fix tasks `R…` were added) | PASS: `/ai-sdd:e2e <id>` when `e2e:` is set and the plan has e2e rows, else `/ai-sdd:sync <id>` · CHANGES: `/ai-sdd:implement-tasks <id>` (runs the `R…` tasks), then `/ai-sdd:review-feature <id>` over their commits |
| `e2e` | the scenarios + steps in the e2e suite, `_review/e2e-<date>.md` (+ `tasks/tasks.json` when fix tasks were added) | GREEN / SKIPPED: `/ai-sdd:sync <id>` · FAIL: `/ai-sdd:implement-tasks <id>` (no `/clear`), then `review-feature`, then `e2e` again |
| `sync` | `system/…` files of every `touches:` feature + `change.md` (checklist, `status: ready-for-mr`) | `/ai-sdd:ship-feature <id>` |
| `ship-feature` | `CHANGELOG` + the PR(s) + the `check-pr` report | **Done** — PR command/URL; merge is your call; whenever the PRs are merged: `/ai-sdd:close-change <id>` |
| `close-change` | `change.md` `status: merged` (+ the backlog item, + the `backlog/BL-…` tasks made from `_todo/`), the push / PR of that commit, the fresh default branches | **Done** — the production checklist, then the backlog task ids with their items |
| `classify-size` | `.size` | resume — e.g. `/ai-sdd:write-prd <id>` |
| `fix-term` | the `CONTEXT.md` it wrote (`system/`, project or domain level) | resume — e.g. `/ai-sdd:architecture-design <id>` |
| `decide-adr` | `system/…/adr/NNNN-<title>.md` | resume — `/ai-sdd:break-tasks <id>` or `/ai-sdd:plan-tests <id>` |
| `roadmap` | `docs/roadmap.md` | resume your backbone stage |
| `user-documentation` | the flow guides + User Guide index in the target folder | resume your backbone stage |
| `check-pr` | the checks report + the fix commits on the PR branch | **Done** — all green, merge is your call · or the open question; from `ship-feature` → its step 7 |

Optional stages slot in where they apply: `prepare-design-spec` after `clarify-prd` (UI work),
`verify-ui` after `implement-tasks` (UI touched), `e2e` after `review-feature` (an e2e suite is set and the plan has e2e rows). Routes per task type → [`size-matrix.md`](./size-matrix.md) §Task type;
the foundation change → [`docs-layout.md`](./docs-layout.md) §The foundation change.

## Discipline

- **The block is the last thing printed — every run, no exceptions.** A skill that ends on prose
  without it has regressed.
- **Real paths, not descriptions.** «the SAD» is not reviewable; `docs/changes/<id>/sad.md` is.
- **The next command is copy-ready** — `/ai-sdd:<name> <id>` in a fenced block, change id substituted.
- **Always ask after the block** (§Continue) — next / `/clear` / other — except where §Continue says
  to stop. Run the next skill only on the user's «next»; one stage per answer.
- **Format canonical here** — a skill that hand-rolls its own block shape has duplicated the contract.

## Where each skill calls this

Every skill's final protocol step ends with: «emit the **stage-handoff block** per
[`handoff.md`](./handoff.md)» + its own next command from the table above, then the §Continue
question. The format + variants live here; the skill supplies only the run-specific content.
