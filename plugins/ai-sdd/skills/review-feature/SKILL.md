---
name: review-feature
model: opus
effort: high
agents: [reviewer, review-verifier]
description: >-
  Use to run an independent, clean-context code review of an implemented feature against its
  PRD and acceptance criteria before shipping. Triggers on "review {id}", "code review the
  changes for {id}", "review the diff for {id}", "is {id} ready to ship",
  "/ai-sdd:review-feature {id}", "переглянь зміни {id}", "код-рев'ю фічі {id}",
  "рев'ю diff". First it asks, with checkboxes, which dimensions to review — business logic, API
  contract and data model, links between projects, security, code style, tests and edge cases, UI —
  recommending some from the diff, and how deep: quick (one ai-sdd:reviewer over the ticked
  dimensions) or full (a workflow — one reviewer per ticked dimension, each checked by an
  ai-sdd:review-verifier that refutes wrong findings). Collects cited findings scored 1–10, resolves
  each one at or above review_min_confidence with you and shows the rest as one doubtful list, turns «fix now» into R… tasks for implement-tasks. Never edits code. Hard-refuses if the
  feature is not implemented yet. Given a pull/merge request link instead of an id, it asks the
  same questions but only prints the review in the chat and writes nothing.
  Triggers: /ai-sdd:review-feature {id | PR/MR link}. Output: docs/changes/{id}/_review/review-<date>.md
  (id), or a report in the chat (link).
triggers:
  - /ai-sdd:review-feature
  - "review the diff for"
  - "code review the changes for"
  - "is ready to ship"
  - "переглянь зміни"
  - "код-рев'ю фічі"
  - "рев'ю diff"
stage: "17"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: review-feature (SDLC stage 17 — Review 🚪 GATE)

The independent review gate. After `implement-tasks` has written + tested + committed the code,
`review-feature` looks at the **whole change at once, with fresh eyes** — does it actually satisfy
every acceptance criterion, and is it good code? This is distinct from the per-task gate inside
`implement-tasks` (which proves each task green): `review-feature` is the cross-cutting,
clean-context pass a human reviewer would do on the PR.

The review agents (`ai-sdd:reviewer`, and in a full review `ai-sdd:review-verifier`) have read-only tools and re-read the PRD, contracts, and ADRs themselves — the
freshness of its context is the point → [`../_shared/agent-roster.md`](../_shared/agent-roster.md).
The `target_surfaces` declared in `sad.md` frontmatter gate the AC-trace: a UI surface means UI
ACs must trace to UI-layer tasks and component tests, not only backend ones (e2e / e2e-through-UI
scenarios come later, from `/ai-sdd:e2e`, so here they only have to be planned) →
[`../_shared/surfaces.md`](../_shared/surfaces.md).

## How to read this (short intro)

These are instructions for the agent that runs the skill. There is a **7-step procedure** (Protocol below):
check there is something to review → measure the change and ask which dimensions and quick or full → dispatch the
reviewer(s) (full: each checked by a verifier) → collect cited findings → resolve each one with the user →
turn «fix now» into `R…` tasks → write the verdict and the handoff.

**Glossary:**

- *clean context* — the reviewer doesn't see the earlier conversation; it reads everything from disk again.
- *AC (Acceptance Criterion)* — a concrete, checkable outcome from PRD §5.
- *SDLC-AC trailer* — the line `SDLC-AC: AC-N` in a git commit, claiming: this commit satisfies this AC.
- *end-to-end AC trace* — a trace of each AC all the way through: PRD §5 → sequences (sad.md §6) → data-model → api → tasks → code+test.
- *target_surfaces* — the surfaces declared in the `sad.md` frontmatter; review-feature reads them to know whether there is a UI layer in the trace chain.
- *stage-1* — AC compliance and the end-to-end trace; blocks ship until fixed.
- *stage-2* — code quality (conventions, edge cases, security, etc.); usually doesn't block.
- *dimension* — one review angle the user can tick: business logic, API contract and data model, links between projects, security, code style, tests and edge cases, UI.
- *quick review* — one reviewer over every ticked dimension. *Full review* — one reviewer per ticked dimension, each checked by a verifier, run as a workflow.
- *partial review* — a review where business logic was not ticked: the end-to-end AC trace did not run, and the verdict says so.
- *verifier* — the `ai-sdd:review-verifier` agent: tries to refute each finding of one reviewer before the user sees it.
- *R-task* — a fix task `R1, R2, …` appended to `tasks.json` for a finding the user chose to fix now; `implement-tasks` runs it.

## Owner

Tech Lead / a reviewer who did **not** write the code (independence is the point).

## When to use

- After `implement-tasks` has committed code + tests on the change's branches.
- Before `/ai-sdd:sync <id>` and `/ai-sdd:ship-feature <id>`.
- Explicitly: `/ai-sdd:review-feature <id>`.

## Inputs

The input picks the mode; no flag is needed:

| Input | Mode |
|---|---|
| a change `<id>` | the standard flow below, steps 1–7 |
| a pull request (GitHub) or merge request (GitLab) link | **link mode** — the same step-2 question and step-3 dispatch over the request's diff; the result is printed in the chat and nothing is written → [`./references/link-mode.md`](./references/link-mode.md). Steps 1, 5, 6, 7 below do not apply |

- `<id>` — the change, resolved per [`../_shared/docs-layout.md`](../_shared/docs-layout.md).
  `<change>` = `docs/changes/<id>/` — or the same path in the change's **docs worktree** when it has one: look there first (`git -C <docs repo> worktree list`; [`worktrees.md`](../_shared/worktrees.md) §Finding the change). Its `branches:` list every repo of the change — the diff under
  review is the union over them.
- **Gate (hard refuse):** an implemented change must exist — commits on the change's branch in at
  least one project repo, or a non-empty working diff. If nothing is implemented → STOP: «run `/ai-sdd:implement-tasks <id>`
  first — there is nothing to review».
- **Clean-context discipline.** The stage before recommends `/clear` before this skill (handoff §Continue): the reviewer must
  come to the diff without the implementation context that wrote it. This is enforced at the agent
  level (the `ai-sdd:reviewer` agent re-reads all artifacts itself), but a `/clear` before invocation
  eliminates the risk of the orchestrator paraphrasing context into the agent prompt.
- Read for the review baseline — the **whole AC chain**, so the trace can be checked end-to-end:
  `<change>/PRD.md` §5 (the full AC set — source of truth, not the diff's trailers; a bug: AC
  before→after + the reproduction test, which must now pass),
  `sad.md` §6 (the sequence flows/branches each AC should appear in), `sad.md` frontmatter
  `target_surfaces` (which surfaces gate the trace), `data-model.md` /
  the API contract (where `api-forge` put it) / the Accepted ADRs from sad §9 (the contracts the
  code must honour), the touched features' `docs/system/…/spec.md` (existing AC the change does not
  replace must still hold — a regression there is a finding),
  `test-plan.md` (the AC→test map, if a separate file), `tasks/tasks.json` (which AC each
  task claimed), and — when the change touched UI — `_review/verify-ui.md` (the browser verdicts,
  or the line saying the user skipped the browser check); for a bug, `_review/reproduction-<date>.md`
  (the original reproduction run again after the fix).

## Protocol

1. **Gate + clean-context check.**
   Every `<repo>` below is the change's checkout of that repo — its worktree when `change.md` has
   `worktrees:` ([`../_shared/worktrees.md`](../_shared/worktrees.md)); a reviewer reads the files
   there, never in a main checkout on another branch.
   Verify that an implemented change exists: for every repo in `change.md` `branches:`,
   `git -C <repo> diff <base>..<branch> --stat` (base = the branch point from its default branch),
   or a non-empty working diff. Nothing → refuse with the pointer above.
   If the user went on from `implement-tasks` without `/clear` (handoff §Continue), don't ask again:
   every review agent still starts in its own clean context — give it the paths to the PRD and
   contracts in the prompt and never paraphrase the implementation into it.

2. **Scope the diff + choose the dimensions and the mode.**
   Determine the change under review: `git -C <repo> diff <base>..<branch>` in every repo of the
   change (the docs repo's diff counts only for the code it holds in a single repo — docs edits are
   reviewed by `sync`, not here). Note the `SDLC-AC` trailers — the ACs the implementation
   *claims* to satisfy. A re-review after fixes scopes the diff to the commits of the open `R…`
   tasks (step 6). Then measure the change and ask **one `AskUserQuestion` with three questions** —
   the signals, the recommendations and the answer rules →
   [`./references/full-review.md`](./references/full-review.md):
   1. **How deep** — quick (one `ai-sdd:reviewer` over the ticked dimensions) or full (one reviewer
      per ticked dimension, each checked by an `ai-sdd:review-verifier`).
   2. **What to review, the substance** (checkboxes) — business logic · API contract and data model ·
      links between projects · security.
   3. **What to review, code quality** (checkboxes) — code style of the project · tests and edge
      cases · UI (only with a UI surface).

   The recommendations come from the diff (business logic always; the others by signal). Never pick
   for the user, never add or drop a dimension and never switch modes without asking.

2a. **Security rules (only when `security` is ticked).** The security dimension judges the diff
   against the project's risk map `.claude/rules/security.md` in the workspace root
   ([`./references/review-dimensions.md`](./references/review-dimensions.md) §4).
   - The file exists → its path goes into the review baseline (step 3); nothing else here.
   - It is missing → write it before the dispatch, the way `api-forge` bootstraps
     `.claude/rules/openapi.md`: dispatch one [`ai-sdd:explorer`](../../agents/explorer.md)
     (read-only) with [`./templates/rules-security-baseline.md`](./templates/rules-security-baseline.md)
     and the checkout of every project of `projects:`. It fills each row's «Where it holds today»
     with real `file:line` evidence (or «n/a» + why, or «not found»), the «Decision» column from the
     ADRs under `docs/system/`, the Scanners table from `projects.<name>.cmd_secrets` / `cmd_audit`
     and each repo's CI file, and «Known exceptions» from the open `security` items of the backlog,
     and returns the filled file. Write it to `.claude/rules/security.md` and tell the user —
     mandatory: «I wrote `.claude/rules/security.md` from the plugin's baseline, filled from your
     code — edit any row your team sees differently; the security review follows it». It is
     committed with the review record (step 7) when the workspace root is the docs repo; otherwise
     say where it is and leave committing to the user. The explorer only locates: a rule that holds
     nowhere is written as «not found», not as a fact, and becomes a finding when the diff touches it.
   - Link mode → never write it; with no file, the reviewer uses the template's rows as probes.

3. **Dispatch the review** over the **ticked dimensions only** →
   [`./references/review-dimensions.md`](./references/review-dimensions.md):
   **business logic** (AC compliance + the end-to-end user-story / AC trace — the stage-1 backstop;
   a bug: AC «after» → the passing reproduction test, the regression guard),
   **API contract and data model** (the API contract, `data-model.md`, the Accepted ADRs),
   **links between projects** (`sad.md` §5/§6 building blocks and flows, module and project
   boundaries, merge and deploy order), **security**, **code style of the project** (its written
   rules and patterns), **tests and edge cases**, and **UI** (reuse of the design system,
   `_review/verify-ui.md`, component tests). The review baseline
   (PRD.md §5, sad.md §6 and `target_surfaces`, data-model.md, the API contract, the ADR paths from
   sad §9, the touched features' `spec.md`, test-plan.md, tasks.json, `_review/verify-ui.md`, `_review/reproduction-<date>.md` (a bug),
   `.claude/rules/security.md` and each repo's `cmd_secrets` / `cmd_audit` when security is ticked, each
   repo's **absolute checkout** and diff range — plus `Change folder:` and the work-only-there rule of
   [`../_shared/agent-roster.md`](../_shared/agent-roster.md) §Directories) goes into every prompt as **paths**, inlined explicitly; the probes go
   in only for the ticked dimensions.
   - **Quick:** dispatch the [`reviewer`](../../agents/reviewer.md) agent once —
     `subagent_type: "ai-sdd:reviewer"` (read-only, `model: opus`, `effort: high`, clean context)
     — with `Dimensions: <ticked keys>`.
   - **Full:** generate and run the `Workflow` script from
     [`./references/full-review.md`](./references/full-review.md) §Full review: per ticked dimension, a
     reviewer (`agentType: "ai-sdd:reviewer"`, prompt narrowed to that dimension) piped into its
     verifier ([`review-verifier`](../../agents/review-verifier.md), `agentType: "ai-sdd:review-verifier"`),
     which tries to refute each finding: the citation holds, the cited AC / contract / rule says so,
     the problem is not handled elsewhere, the stage is right. No `Workflow` tool → the same agents
     through the Agent tool, reviewers in parallel, then their verifiers in parallel.

4. **Collect cited findings.**
   Each finding cites `file:line` + the AC/contract it touches, in the format:
   `- **[stage-N][<dimension>] <headline>** — file:line; AC: <id|n/a>; problem: <what>; suggested: <fix>; confidence: <1–10>.`
   Drop uncited findings — they are not actionable. A clean review returns `REVIEW_CLEAN: <scope>`.
   `confidence` is the reviewer's score (1–10, rubric in [`../../agents/reviewer.md`](../../agents/reviewer.md) §Output), replaced by the verifier's in a full review; a finding without one counts as 5.
   Then read each agent's HANDOVER ([`../_shared/agent-roster.md`](../_shared/agent-roster.md) §Reading a handover): a reviewer or verifier with `confidence` 6 or lower or an `UNKNOWN` (a repo it could not read, a diff range it could not resolve) is named in the review record with what it did not see; that dimension is not reported as clean.
   **Full review:** apply every verifier verdict and dedupe across dimensions
   ([`./references/full-review.md`](./references/full-review.md) §Merging) — refuted findings are not
   findings but are listed once with the verifier's evidence; a finding the verifier could not
   settle, or whose verifier failed, is shown marked **unverified**.
   **Pre-existing advisories** (security, §4 — in packages the change did not add or upgrade) are not
   findings of this change: show them once as a list and ask «to `_todo/` → the backlog when the
   change closes (Recommended)» / «ignore»; they never block the verdict.

5. **Resolve each finding with the user** via `AskUserQuestion`. First split by confidence
   (`review_min_confidence`, default `8`; `0` → no split, every finding is asked as below):
   - **At or above the threshold** → asked one by one, as below.
   - **Below the threshold** → shown **once, as one list** («Doubtful — below <N>/10»), stage-1 ones
     first and marked, each with its file:line, headline and score; one question: «put them all aside
     — recorded in the review, listed in the PR for a human check (Recommended)» / «look at some»
     (multiSelect over the list). A finding the user picks goes through the choices below;
     the rest are recorded under «Below threshold» in the review record (step 7) and do not block
     the verdict. A stage-1 finding put aside here is not dropped: `ship-feature` puts it first in
     the PR's «Check by hand before merge».
   One by one:
   - **Fix now** — becomes a fix task `R…` (step 6); the code is not changed in this skill.
   - **Later** — stage-2 findings only: goes to `<change>/_todo/` per [`../_shared/todo.md`](../_shared/todo.md), not fixed in this change.
   - **Misread** — the reviewer got the code wrong: it does not do what the finding says. Record why;
     nothing else changes.
   - **By design** — the code does it on purpose, and nothing written says so yet. Offered only when
     no AC, contract, invariant, ADR or written rule decides the case (`AC: n/a`); write it down where
     the next review reads it → §By design below. A finding that cites an AC or a rule the code
     contradicts is not «By design»: the AC or the rule is wrong, and changing it is a PRD change with
     its owner.
   In a full review, show the refuted list too: the user may **overrule** a refutation, and the
   finding then goes through the same choices. Never ship an unresolved stage-1 (AC / contract /
   reachable security) finding. A stage-1 finding is never offered «Later»: when the user wants to put
   it off, say plainly that it is important, that it blocks the release and why, and offer only «Fix
   now», «Misread» or «By design» with a reason. Removing the requirement is a PRD change with its owner.

   **By design — write it where the next review reads it.** The reviewer starts with a clean context
   and reads the docs, not old review records; a reason kept only in `_review/` brings the same
   finding back next time. One question picks the place (phrased per
   [`../_shared/ask-style.md`](../_shared/ask-style.md)), the recommendation by the finding's kind:
   - **Behaviour the actor observes** (an outcome, an error or authorization result, an edge case) →
     **«Add AC — <the outcome the code has>»**: written per [`../_shared/ac-gap.md`](../_shared/ac-gap.md)
     §«Add AC» (`PRD.md §5`, the test plan, a docs commit), with `**Added:** review-feature <date> —
     by design: <finding headline>`; `sync` moves it to `spec.md`. A test must pin it: when one already
     asserts the outcome, put it in the test-plan row; else step 6 adds a task with `existing: true`.
   - **A rule of the code** (a deliberate pattern, duplication, naming, a layering exception) →
     **«Add a project convention»**: one line — the rule, why, one cited `file:line` — under
     «By design» in the review record (step 7); `sync` adds it to the project's `architecture.md`
     §Conventions, which the code-style dimension reads.
   - **«Only this review»** — the user does not want it written down; record the reason like «Misread».
   **A finding with no AC behind it** (`AC: n/a`) that is about what the actor observes — an edge
   case, an error or authorization outcome no AC decides — is an AC gap
   ([`../_shared/ac-gap.md`](../_shared/ac-gap.md)). On «Fix now», ask once more which outcome the
   new AC should state («Add AC — <outcome>» (Recommended) / «Fix without an AC»); «Add AC» writes it
   into `PRD.md §5` and the test plan per that file before step 6, so the `R…` task carries it in
   `acs` and `sync` moves it to `spec.md`. A finding about code quality only (style, naming,
   duplication) is not an AC gap and is not asked.

6. **Turn «Fix now» into tasks.** Append to `<change>/tasks/tasks.json` and `tasks/tracker.md` one
   task per finding (or per group of findings that one change of code fixes): `id: R1, R2, …`
   (numbering continues across re-reviews), `title` (imperative — what the code must do), `project`
   (the repo of the cited file), `layer`, `deps: []`, `acs` (the finding's AC, the AC added in step 5, or `[]`), `dod` («<the
   finding's headline> no longer holds: <how to check>», plus the test that would have caught it,
   written first), `files_hint` (the cited files), and `review: <date>` (which review record raised
   it). Status `todo`. `implement-tasks` runs them like any task — test-first.
   A «By design» AC with no test gets one `R…` task too: `title` «Pin AC-NN with a test», `acs: [AC-NN]`,
   `layer: tests`, `existing: true`, `dod` «a test asserts AC-NN and fails when the outcome changes»,
   `files_hint` (the cited files and where the repo keeps their tests). The code already behaves so:
   `implement-tasks` writes only the test and expects it green at once
   ([`../implement-tasks/references/tdd-loop.md`](../implement-tasks/references/tdd-loop.md) §Existing behaviour).

7. **Write the review record + verdict + handoff.**
   Write `<change>/_review/review-<date>.md`: the mode (quick / full, and why — the recommendation
   and the user's choice; full without the workflow said so), the dimensions (`Reviewed:` the ticked
   keys, `Skipped:` the rest, each with the recommendation the user overrode, if any), the scope
   (diff stat per repo), per dimension the reviewer's result and the verifier's counts (full), the
   findings with their verdicts and the user's decisions, the refuted list (full), the `R…` tasks
   created, a **«By design»** section (each item: the finding, the AC added (`AC-NN`) or the
   convention line with its project, and the pin task when there is one — `sync` reads the convention
   lines from here), the «Below threshold» list (each finding with its score, stage and file:line — what
   `ship-feature` turns into the PR's «Check by hand before merge»), and the gate result: **`CHANGES REQUESTED`** while any finding was chosen «Fix now» (an
   `R…` task is open) or a pin task (`existing: true`) is open; else **`PASS`** when business logic was reviewed, or
   **`PASS (partial: skipped <keys>)`** when it was not.
   The record also lists, when security was ticked, which scanners ran per repo (or «not set»).
   Commit the record (with the `_todo/` files of step 5, `.claude/rules/security.md` when step 2a wrote it, and `tasks.json` / `tracker.md` when `R…` tasks were added) on the change's
   docs branch: `docs(<id>): review <date> — <verdict>`.
   Then **emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) —
   *What I did* (mode, finding counts, verdict) + *Review* (`_review/review-<date>.md`, `tasks/tasks.json`
   when tasks were added) + *Run next*:
   - **PASS** → `/ai-sdd:e2e <id>` when `e2e:` is set and the test plan has e2e rows (it writes and runs the
     end-to-end scenarios), else `/ai-sdd:sync <id>` (it updates `docs/system/` and sets `ready-for-mr`), then `/ai-sdd:ship-feature <id>`.
   - **CHANGES REQUESTED** → `/ai-sdd:implement-tasks <id>` (it runs the open `R…` tasks), then
     `/ai-sdd:review-feature <id>` again over their commits.

   Then the next / `/clear` / other question (handoff §Continue) for that command.

## Definition of Done

- The user ticked the dimensions and chose quick or full review after a stated recommendation; the
  record says which dimensions ran, which were skipped, the mode and why.
- The independent review ran over the whole feature diff (not just per-task): one `ai-sdd:reviewer`
  over the ticked dimensions (quick), or one per ticked dimension with an `ai-sdd:review-verifier`
  over each reviewer's findings (full) — every finding shown to the user is verified, or marked
  unverified with the reason.
- When business logic was ticked: every claimed AC was checked for genuine satisfaction; **the whole PRD §4 user-story set +
  §5 AC set was traced end-to-end (PRD → sequences → data-model → api → tasks → implement)**
  — every §4 US has ≥1 AC and a §6 flow, every §5 AC reaches code+test — and anything that
  dropped out anywhere in the chain was flagged, not just the ACs the diff claims. A bug: every
  §5 AC «after» reaches the passing reproduction test + code (the §6-flow link only when `sad.md`
  exists). A foundation change: the skeleton smoke test passes and the conventions match.
- Every in-scope user story / AC is covered or removed by a PRD change with its owner.
- Every finding at or above `review_min_confidence` is resolved (fix now / moved to `_todo/` / misread with a reason / by design — written as an AC or a project convention, or kept to this review with a reason), no stage-1 finding in `_todo/`; every finding below it was shown to the user in the one «Doubtful» list and is either resolved the same way or recorded under «Below threshold»; every «fix now» is an
  `R…` task in `tasks.json` and `tracker.md`; no stage-1 finding is left unresolved.
- When security was ticked: the diff was judged against `.claude/rules/security.md` (written from the
  baseline and reported when it was missing), and each repo's `cmd_secrets` / `cmd_audit` ran or the record
  says «not set» / «not installed».
- A review record exists at `<change>/_review/review-<date>.md` with a `PASS` /
  `PASS (partial: skipped <keys>)` / `CHANGES REQUESTED` verdict.

## Anti-patterns

- **Keeping «by design» only in the review record.** The next reviewer reads the docs, not old
  reviews, and raises the same finding again; write it as an AC or a project convention.
- **Asking about every low-confidence finding one by one.** The user learns to click «misread»
  without reading, and the real finding goes through with the noise; below the threshold is one list.
- **Dropping a finding because its score is low.** It goes into «Below threshold» and the PR's human
  check — the score decides how it is asked, never whether it exists.
- **Reviewing your own code in the same context that wrote it.** The reviewer must be
  clean-context — that's what catches blind spots. Prefer `/clear` before invoking; the
  `ai-sdd:reviewer` agent enforces isolation at the agent level.
- **Choosing the review mode or the dimensions for the user** — or switching from quick to full
  (or back), or adding a dimension «just in case», without asking. Recommend, say why, let the user
  pick.
- **Feeding unticked dimensions to a reviewer** — their probes stay out of every prompt; that is
  where the tokens are saved.
- **Writing anything in link mode** — no record, no task, no PRD edit, no commit, no comment on the
  request without the user's yes on its exact text; and no checkout, reset or stash in the clone.
- **Hiding refuted findings.** A refutation can be wrong too: list what the verifier refuted, with its
  evidence, so the user can overrule it.
- **Fixing code in the review session.** Review never edits code; «fix now» becomes an `R…` task and
  goes through TDD in `implement-tasks`.
- **Guessing a scanner command.** `cmd_secrets` / `cmd_audit` come from the settings; absent → say
  «not set» and point at `/ai-sdd:init`, never run a command you picked.
- **Blocking on someone else's advisory.** An advisory already on the default branch is not this
  change's finding — list it for the backlog, do not hold the verdict on it.
- **Uncited findings.** «This feels off» is not actionable — cite `file:line` + the AC/contract
  or drop it.
- **Shipping with an open AC finding.** A stage-1 gap means the feature doesn't do what the PRD
  says — fix or explicitly de-scope (PRD change), never wave through.
- **Trusting the diff's `SDLC-AC` trailers as the complete AC set.** The trailers only list
  what the diff *claims*. Review traces the **whole** §5 set end-to-end — an AC that never
  reached the diff (no task wrote it, no test asserts it) is the most dangerous gap precisely
  because the trailers can't reveal it.
- **Ignoring target_surfaces for the AC trace.** A UI AC satisfied only by a backend test is a
  stage-1 gap, not a style comment. Read `sad.md` `target_surfaces`; if `web-frontend` /
  `mobile-app` / `desktop-app` is declared, check the `ui` task layer and UI test tiers too.
- **Demanding e2e scenarios at review.** They are written after this gate by `/ai-sdd:e2e`; here
  only their planned text is checked.
- **Re-litigating style the repo already settled.** Judge against the conventions + contracts,
  not personal taste.
- **Treating the per-task gate as the review.** Green tests prove each task; they don't prove
  the change coheres or that the ACs are truly met end-to-end.

## References

- [`./references/review-dimensions.md`](./references/review-dimensions.md) — the seven review
  dimensions (business logic, API contract and data model, links between projects, security, code
  style, tests and edge cases, UI), stage 1 vs stage 2, the cited-finding format and the dispatch shape.
- [`./references/full-review.md`](./references/full-review.md) — the signals, which dimensions and
  which mode to recommend, the three-part question, the full-review `Workflow` script, the fallback
  without it, merging the verdicts.
- [`./templates/rules-security-baseline.md`](./templates/rules-security-baseline.md) — the baseline
  risk map step 2a fills from the code and writes to `.claude/rules/security.md` when it is missing.
- [`./references/link-mode.md`](./references/link-mode.md) — reviewing a pull/merge request link:
  reading it, finding the code, the linked change, the chat report; nothing written.
- [`../../agents/review-verifier.md`](../../agents/review-verifier.md) — the verifier that tries to
  refute one reviewer's findings.
- [`../_shared/agent-roster.md`](../_shared/agent-roster.md) — `ai-sdd:reviewer` /
  `ai-sdd:review-verifier` model/effort policy (opus, high, read-only, clean-isolated).
- [`../_shared/surfaces.md`](../_shared/surfaces.md) — the `target_surfaces` taxonomy; the
  `review-feature` row in the gating table: UI AC → component test (+ a planned e2e-through-UI scenario when `e2e:` is set).
- [`../_shared/handoff.md`](../_shared/handoff.md) — the stage-handoff block format; the
  loop-back and backbone-forward variants this skill uses.
