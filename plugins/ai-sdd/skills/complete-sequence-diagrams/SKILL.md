---
name: complete-sequence-diagrams
description: >-
  Use to add Mermaid sequenceDiagram blocks to the SAD's runtime view
  (sad.md §6) — one per critical flow, showing how a request moves between
  generic participants with happy + error paths.
  Triggers on "complete sequences for {id}", "sequence diagram for {id}",
  "draw the runtime flow", "add a sequence to the SAD",
  "/ai-sdd:complete-sequence-diagrams {id}", "діаграми послідовності {id}",
  "sequence для {id}", "намалюй потік {id}". Reads sad.md §5 for
  participants, drafts each flow from templates/seq-flow.md with generic
  participants, walks them Socratically one flow at a time, writes
  confirmed blocks into sad.md §6 — they inform data-model indexes downstream —
  and closes with the US/AC → flow coverage table written as the last block
  of §6 (`### Coverage: US/AC → flows`).
  Hard-refuse if sad.md is missing → run /ai-sdd:architecture-design first.
  Single-flow mode: /ai-sdd:complete-sequence-diagrams {id} --flow {name}.
triggers:
  - /ai-sdd:complete-sequence-diagrams
stage: "05"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: complete-sequence-diagrams

Draws the **runtime view** of an already-designed feature: for each critical flow it produces a Mermaid `sequenceDiagram` block — generic participants, happy path plus the error branches the PRD demands — and writes them into `docs/changes/<id>/sad.md §6`. One flow at a time; each is derived from already-approved sources (PRD, SAD, ADRs, code) and the Tech Lead reviews that it matches them. The diagrams are the bridge between the static design (§5 building blocks) and the data layer: every persist/read step you draw becomes a hint for the indexes `generate-data-model` will need.

This skill keeps only its own machinery. **Flow count is driven by the PRD, not a cap** — every §4 user story / §5 acceptance criterion is covered (size may collapse *detail*, never *coverage*), and the proof of that coverage is **persisted, not chatted**: the US/AC → flow table is written into `sad.md §6` as its last block (step 7), where `review-feature`'s end-to-end trace and `api-forge`'s coverage cross-check read it. Each diagram is **confirmed in prose, never as raw Mermaid** → [`../_shared/diagram-presentation.md`](../_shared/diagram-presentation.md); the per-flow confirm-vs-proceed behaviour follows the interview-depth setting → [`../_shared/interview-depth.md`](../_shared/interview-depth.md).

**«Not now».** When the user puts off something this skill raised, it goes to `<change>/_todo/` and the skill carries on → [`../_shared/todo.md`](../_shared/todo.md).

## Owner

Tech Lead — **reviews** that each generated flow is technically correct and faithfully reflects its sources (PRD §4/§5, `sad.md` §5 + ADRs, existing code), and approves it. The Tech Lead does not design product behaviour or UI flows here, and the **PM decides nothing new at this stage**: user stories and ACs were settled in `write-prd` / `clarify-prd`, the building blocks in `architecture-design`. A mismatch or a hole in those sources goes back to the stage that owns it (→ *Source rule* below). A backend engineer flags persist steps that imply a new index.

## Inputs

- `<id>` — the change, resolved per [`../_shared/docs-layout.md`](../_shared/docs-layout.md). `<change>` = `docs/changes/<id>/` — or the same path in the change's **docs worktree** when it has one: look there first (`git -C <docs repo> worktree list`; [`worktrees.md`](../_shared/worktrees.md) §Finding the change).
- **Gate (hard-refuse if missing):** `docs/changes/<id>/sad.md`. The §5 building-block view names the participants; §6 is where flows are written. If `sad.md` is absent → STOP and point: «run `/ai-sdd:architecture-design <id>` first — sequences are written into its §6». **Bug exception:** a bug whose fix changes a flow but not the structure (size-matrix §Task type) has no SAD — create `<change>/sad.md` holding only frontmatter (`target_surfaces` from the touched project's `architecture.md`) and `## 6. Runtime view`, with participants taken from the touched features' current flows.
- **Strongly expected:** `docs/changes/<id>/PRD.md` — §4 user stories tell you *which* flows exist (a bug PRD has none: its §3 Chain and §5 AC «after» do); §5 acceptance criteria are the **coverage floor** — every AC must be shown by a flow, a branch, or an explicit non-runtime N/A (the step-7 coverage check). Present by this stage in the normal pipeline; if genuinely absent, fall back to §6/§5 of `sad.md` for the flow list and note that AC-coverage can't be verified.
- For every **existing** `touches:` feature: its `docs/system/…/architecture.md` — the flows as they run **now** — and its `adr/` (decisions in force); plus `docs/system/services/<project>/architecture.md` of each touched project and `docs/system/architecture.md` (calls between projects). A flow this change alters is redrawn whole in §6 with a `**Changes:** <feature-id> flow «<name>»` line under its heading (so `sync` knows which flow it replaces); flows the change doesn't touch are not copied.
- **Every flow block names its feature** — a `**Feature:** <feature-id>` line under the `### <flow name>` heading, per [`./templates/seq-flow.md`](./templates/seq-flow.md); `sync` moves the flow into that feature's `architecture.md`.
- (Optional) `docs/changes/<id>/.size` — depth hint for *detail* (XS/S may collapse a flow's internal steps), never for *coverage*. Absent → default to M.
- (Optional) `.claude/ai-sdd.local.md` `interview_depth` (else medium) — governs only the diagram-confirmation UX (per-diagram prose+ask vs. write+summarize-and-proceed); this skill does **not** open its own depth question (it honors the setting, or a `--depth=` arg if passed).

## Source rule — draw only what a source says

Every flow is **derived**, not designed: this skill renders decisions that earlier stages already made and approved. So every flow and every `alt`/`else` branch must trace to a **source**:

- **PRD** — a §4 user story or §5 AC id (`US-02`, `AC-04`), decided by the PM in `interview` / `write-prd` / `clarify-prd`;
- **SAD** — a `sad.md` section (`§5 building blocks`, `§8 crosscutting`) or an ADR (`ADR-0002`), decided in `architecture-design` / `decide-adr`;
- **code** — existing behaviour at `file:line` (brownfield);
- **skill convention** — the fixed mechanics this skill always adds (the step-4 async pattern: idempotency check, retry note, dead-letter; the step-5 persist notes). Name it as such ("skill convention, step 4"), never pass it off as a product decision.

Any behaviour the diagram would need that **no source covers** — an error the PRD never mentions, what the user sees on failure, who may do what, an ordering or side effect — is a **source gap** (a participant §5 never declared is the technical case step 3 already flags). Do not decide it here and do not ask the user to invent it here. Draw the flow only as far as the sources go, mark the spot with `Note over <…>: source gap — <what is missing> → /ai-sdd:clarify-prd` (product behaviour) or `→ /ai-sdd:architecture-design` (technical: participants, sync/async, crosscutting), and list it under `**Flags:**` (step 8). The handoff then routes to that command before `generate-data-model`.

## Protocol

1. **Gate.** `test -f docs/changes/<id>/sad.md` → fail = refuse with the pointer above. Then read §5 (participants), §6 (any flows already drawn — this skill is additive, never rewrite an existing block) and the current state in `docs/system/`: the touched features' `architecture.md` + `adr/`, the touched projects' `architecture.md`, `system/architecture.md`.

2. **Derive the flow inventory — PRD-driven, no cap.** Derive the flows from `PRD.md` **§4 user stories + §5 acceptance criteria** (absent the PRD, from §6 itself): **one flow per critical user story / distinct runtime path**. There is **no fixed cap** — the inventory has as many flows as the user stories and ACs need. Then **derive the AC coverage**: map every §5 AC to where it will be shown — a **dedicated flow**, an **`alt`/`else` branch** inside the relevant flow, or **explicitly non-runtime** (e.g. a middleware-enforced authorization check, a build-time validation) with a one-line reason **and the source that says so** (a `sad.md` §8 line, an ADR, code `file:line`). Size only collapses *detail* (XS/S may show fewer internal steps per flow), never *coverage*. Every inventory row names its source (→ *Source rule*); a row the skill can't trace is listed as a source gap, not offered as a proposal.

   **This is a derived inventory to check, not a list to choose from.** Show it once, before drawing, as one `AskUserQuestion` phrased as a review (per [`../_shared/ask-style.md`](../_shared/ask-style.md) → *Review of a derived artifact*): the question says plainly "I derived this list from already-approved artifacts — check that it matches them", then lists each flow with a "Sources: …" line (US/AC ids, `sad` section / ADR, code `file:line`), the AC→flow/branch/N/A map, and any source gaps. Never ask "which flows should exist" or "take these 7?" — the PM already decided that in the PRD. Options: **"Correct — approve"** (draw the inventory as listed) / **"Mismatch with source — fix"** (the reviewer names the US/AC/section the inventory misreads; re-derive from that source and show once more — second answer final). A correction that adds behaviour no source has is a source gap, not an inventory fix → route it per the *Source rule*.

3. **Map participants — generic only.** For each flow, draw participants from a fixed generic vocabulary: `<client>`, `<ui>`, `<service>`, `<data-store>`, `<external-system>`, `<message-bus>`. Do **not** invent concrete service or technology names — those are `architecture-design` / `generate-data-model` decisions, not runtime-view ones. **When `sad.md` frontmatter `target_surfaces` declares a UI surface** (`web-frontend` / `mobile-app` / `desktop-app`), draw the flows it touches as **UI-driven** — `<user>` (actor) → `<ui>` → `<service>` → `<data-store>` — so the user-visible step is shown, not just the service call (→ [`../_shared/surfaces.md`](../_shared/surfaces.md)). A backend-only / `cli` / `worker` feature keeps the service-level vocabulary (no `<ui>`). `<ui>` stays generic like every other participant — never a framework or component name. If a flow needs a participant §5 never declared, note it («flow needs `<message-bus>`, not in §5 — flag for architecture-design») and still draw it.

4. **Sync vs async.** If the PRD describes a webhook, scheduled job, queued/event-driven step, or any third-party callback → async: add an idempotency-key check as the handler's first step, a retry note (`Note over <service>,<external-system>: retry N times with backoff`), and a dead-letter branch in an `alt` after N failures. Otherwise → sync (request → response).

5. **Draft each flow** from [`./templates/seq-flow.md`](./templates/seq-flow.md): a precondition note, the happy-path messages, an `alt`/`else` for the error branches the PRD acceptance criteria require, and a postcondition note. Mark every write as a generic persist note — `Note over <service>,<data-store>: persists <entity>` — so `generate-data-model` sees what to index. Keep messages verb-first and free of HTTP verbs / status numbers / SQL. Draw only what a source says: note each step's and branch's source as you draft (step 6 shows it), and mark anything untraceable as a source gap (→ *Source rule*), never fill it with a guess.

6. **Present each flow for review, one at a time — in prose, never raw Mermaid.** Per [`../_shared/diagram-presentation.md`](../_shared/diagram-presentation.md): for each drafted flow, **write the block into §6** under a `### <flow name>` heading (so Obsidian renders it), **validate** it parses per [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md), then **describe it in prose** — the happy path plus every `alt`/`else` branch in plain words — followed by a **"Sources: …" line** naming the source of the flow and of each branch (e.g. "Sources: US-02; branch 'invite expired' — AC-04; branch 'already a member' — AC-05; participants — sad §5; retries — skill convention, step 4") and any source gaps. **Never paste the raw `sequenceDiagram` source as the question.** The question asks the reviewer to check that the drawing matches those sources — "I generated this flow from … — check that it matches the sources", never "how should the flow work?". Governed by the interview-depth setting: at **medium/hard**, one `AskUserQuestion` per flow with the review options (per [`../_shared/ask-style.md`](../_shared/ask-style.md) → *Review of a derived artifact*):
   - **"Correct — approve"** — keep the block as written.
   - **"Mismatch with source — fix"** — the reviewer names the source the drawing contradicts (an AC, a `sad` section / ADR, code `file:line`); regenerate + overwrite that one block to match it, re-validate, re-describe (one round, second answer final). A fix that adds behaviour no source has is a source gap → route it per the *Source rule*, don't draw it.
   - **"Defer to OQ"** — remove the block and add an open question with owner + due (Save-as-OQ, per [`../_shared/socratic-loop.md`](../_shared/socratic-loop.md)).
   - **"Remove"** — remove the block (e.g. it duplicates another flow). Coverage left open by it is handled in step 7.

   At **easy**, write + a one-line prose summary with its "Sources: …" into the assumptions ledger and proceed (no per-flow question). Never touch a flow already present in §6. Maintain a short edits-log.

7. **Use-case + AC → flow coverage table — written into `sad.md §6` (before finalizing).** Two passes, one table, one fixed home. The table is a **file artifact, not a chat message**: it is written into `docs/changes/<id>/sad.md` as the **last block of §6**, under the fixed heading **`### Coverage: US/AC → flows`** (after every `### <flow name>` block, before `## 7`), from [`./templates/seq-coverage.md`](./templates/seq-coverage.md). Build it in two passes:
   - **Use-case pass (§4).** One row per **§4 user story**, in §4 order: the `### <flow name>` heading(s) that realize it. Every retained user story maps to **≥1 flow** (a US with no flow is a gap — draft + confirm one, or de-scope it back through `/ai-sdd:write-prd`/`/ai-sdd:clarify-prd`, never silently skip).
   - **AC pass (§5).** One row per **§5 AC**, in §5 order: where it is now shown — a **dedicated flow** (`flow`), an **`alt`/`else` branch** (`branch` + the branch label in *Note*), or an **explicit non-runtime N/A** (`N/A` + its one-line reason in *Note*, e.g. «authorization check in middleware, not a runtime flow»).

   Columns are fixed: `| ID | Realized by (§6 heading) | How | Note |` — `ID` = `US-NN` / `AC-NN` exactly as the PRD spells it; `Realized by` = the §6 heading text(s), `—` for N/A; `How` ∈ `flow` / `branch` / `N/A`; `Note` = branch label, N/A reason, or empty. Close the block with one summary line: `Coverage: <n>/<n> user stories · <m>/<m> ACs — <k> non-runtime N/A.` No `GAP` may remain in the written table: if a "Remove"/"Defer to OQ" during step 6 left a user story or an AC uncovered, draft the missing flow or branch from its source and put it through step-6 review, or record an explicit N/A **with the source that makes it non-runtime**. If no source supports either — the AC exists but nothing says how it behaves at runtime — that is a source gap: show it as a `branch` whose *Note* reads `source gap → /ai-sdd:clarify-prd` (or `→ /ai-sdd:architecture-design`) and list it under `**Flags:**`; never invent the behaviour to close the row. **No §4 user story and no §5 AC may be silently uncovered.**

   **Review the N/A rows, not the table.** At medium/hard, one `AskUserQuestion` lists the N/A rows (and nothing else — the mapping rows are mechanical), each with its reason and its "Sources: …" (e.g. "AC-07 — permission check in middleware; source: sad §8, ADR-0003"), phrased as a review: "I classified these ACs as non-runtime based on … — check". Options: **"Correct — approve"** / **"Mismatch with source — fix"** (the reviewer names the row and the source; that AC goes back to step 6 as a drawn branch). At easy, write the table and add the N/A rows with their sources to the assumptions ledger. **This step runs at every depth and size** (easy/XS included) and the table is written even when every row is trivially `flow` — a §6 without the block is an unfinished run. **Idempotent:** on a re-run, if `### Coverage: US/AC → flows` already exists in §6, **replace the whole block** (heading to the summary line) with the regenerated one — never append a second table, never leave a stale one. Print only the summary line in chat; the table itself lives in the file.

8. **Finalize: order, validate, propose commit.** Order the §6 flow blocks to match §4, keeping `### Coverage: US/AC → flows` as the **last** block of §6. **Re-validate every `sequenceDiagram` block per [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md)** as the backstop (balanced `alt`/`else`/`end`, declared participants; fix any that don't parse before committing). Append any flagged items (new participants, decisions worth an ADR, source gaps with their target command) as a `**Flags:**` bullet list directly under the coverage table's summary line — flag only, never auto-write an ADR. Propose commit `docs(<id>): sequences + coverage` on the change's docs branch. Then **emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) — *What I did* (flows written + the coverage summary line) + *Review* (`sad.md` §6 — the flow blocks, and `### Coverage: US/AC → flows` for the N/A rows) + *Run next* (`/ai-sdd:generate-data-model <id>`, which uses the persist notes to choose indexes; a bug: the next stage its PRD §4 route impact marks «yes» — `generate-data-model` (schema), `api-forge` (contract), else `/ai-sdd:break-tasks <id>`), then the next / `/clear` / other question (handoff §Continue). If any source gap was flagged, *Run next* lists the owning command first — `/ai-sdd:clarify-prd <id>` for product behaviour, `/ai-sdd:architecture-design <id>` for technical — and says which flow block's `source gap` note to update once the source is fixed.

## Single-flow mode

`/ai-sdd:complete-sequence-diagrams <id> --flow <name>` — draws one sequence on demand. Skips the full inventory (step 2) and goes straight to step 4 (classify → participants → draft → validate → confirm). Writes inline into `sad.md §6` under `### <name>`, **above** the `### Coverage: US/AC → flows` block if one exists. It does **not** build a new coverage table; it **patches the existing one**: for every US/AC the new flow realizes, update that row (`Realized by` + `How`, replacing a `N/A` or an outdated entry) and refresh the summary line. If §6 has no coverage block yet, say so in the handoff («no coverage table in §6 — run the full `/ai-sdd:complete-sequence-diagrams <id>` to generate it») and do not invent a partial one. Still uses generic participants and validates per [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md).

## Definition of Done

- `sad.md §6` holds a Mermaid `sequenceDiagram` for **every** critical user story / distinct runtime path — **no fixed cap**; size may collapse a flow's internal detail, never its coverage.
- **Every §4 user story maps to ≥1 flow, and every §5 AC maps to a flow, an `alt`/`else` branch, or an explicit non-runtime N/A** — the step-7 coverage check passed on both passes; nothing is silently uncovered (holds at every depth + size).
- **The coverage table is in the file:** `sad.md §6` ends with exactly one `### Coverage: US/AC → flows` block — fixed columns `ID | Realized by (§6 heading) | How | Note`, one row per §4 US and per §5 AC in PRD order, no `GAP` rows, a `Coverage: n/n user stories · m/m ACs — k non-runtime N/A.` summary line. A table shown only in chat, or a second stale table left after a re-run, fails this item.
- Each flow was **reviewed in prose** (medium/hard) or **written + summarized** (easy) — never by pasting raw `sequenceDiagram` source as the question. Every review question (inventory, per-flow, N/A rows) carried a "Sources: …" line naming the source of each flow and branch, and offered review options ("Correct — approve" / "Mismatch with source — fix" / …), not design choices.
- Nothing in §6 is untraceable: every step and branch comes from the PRD, `sad.md` / an ADR, existing code, or a named skill convention; anything else is marked `source gap` in the block and listed under `**Flags:**` with `/ai-sdd:clarify-prd` or `/ai-sdd:architecture-design`.
- Every block uses **only** generic participants (`<client>` / `<ui>` / `<service>` / `<data-store>` / `<external-system>` / `<message-bus>`) — no concrete technology or service names. A declared UI surface uses `<ui>` in a UI-driven flow (`<user>` → `<ui>` → `<service>` → `<data-store>`); a backend-only feature omits it.
- Each flow shows the error branches its PRD acceptance criteria require, not happy-path only; every mutating step carries a generic persist note for `generate-data-model`.
- Every async flow has an idempotency-key step, a retry note, and a dead-letter branch.
- Pre-existing §6 blocks are untouched; new participants / ADR-worthy decisions are flagged, not silently added.

## Anti-patterns

- **Concrete participants.** Naming a specific database, service, or broker — the legacy trap. Participants stay generic; naming the technology is the job of `architecture-design` / `generate-data-model`.
- **Capping the flow count** and silently under-covering. Flow count is driven by §4/§5 — every AC is shown by a flow, a branch, or an explicit N/A.
- **Coverage table in chat only.** Printing the US/AC → flow table in the terminal and moving on leaves nothing for `review-feature` / `api-forge` (or a reviewer) to open. The table is written into `sad.md §6` under `### Coverage: US/AC → flows`; chat gets the one-line summary.
- **Pasting raw Mermaid as the confirmation.** `sequenceDiagram` source in the terminal is unreadable — the user approves blind. Confirm in prose; let Obsidian render the written block (per [`../_shared/diagram-presentation.md`](../_shared/diagram-presentation.md)).
- **Asking the reviewer to design the flows.** "Which flows should exist?", "Take these 7?", "What does the user see if the invite has expired?" — product behaviour was decided by the PM in the PRD, architecture in the SAD. This skill presents a derived inventory and derived diagrams **with their sources** and asks only whether they match. A question with no "Sources: …" line, or with design-sounding options, is this anti-pattern.
- **Filling a source gap here.** Drawing a guessed error branch, UI reaction, or ordering because the PRD/SAD is silent — or accepting one the reviewer dictates with no source — moves a product or architecture decision into the wrong stage. Mark it `source gap` and route it to `/ai-sdd:clarify-prd` (product) or `/ai-sdd:architecture-design` (technical).
- **Happy path only** when the PRD lists explicit error acceptance criteria. Each flow gets happy + the demanded error branches.
- **One mega-diagram** for the whole feature. Split per flow; a cross-cutting flow gets its own `### Cross-cutting: <name>` heading.
- **Auto-writing ADRs.** This skill only flags decisions (idempotency strategy, retry shape, sync-vs-async); ADRs come from `/ai-sdd:decide-adr` or a human.
- **Rewriting an existing §6 block.** Additive only — editing a drawn flow is a deliberate manual diff.
- **Inventing a participant §5 never declared without flagging it.** §5 is the source of truth; the flag lets `architecture-design` reconcile it.

## References & template

- [`../_shared/diagram-presentation.md`](../_shared/diagram-presentation.md) — how each flow is confirmed (write → validate → prose-describe → confirm/proceed); never raw Mermaid as the question.
- [`../_shared/mermaid-check.md`](../_shared/mermaid-check.md) — parse-validation run on each block at step 6 and again as the step-8 backstop.
- [`../_shared/surfaces.md`](../_shared/surfaces.md) — a declared UI surface adds `<ui>` to the vocabulary and draws UI-driven flows; read from `sad.md` `target_surfaces`.
- [`../_shared/handoff.md`](../_shared/handoff.md) — stage-handoff block format emitted at step 8.
- [`./templates/seq-flow.md`](./templates/seq-flow.md) — generic-participant `sequenceDiagram` scaffold (sync + async), embedded inline in `sad.md §6`.
- [`./templates/seq-coverage.md`](./templates/seq-coverage.md) — the `### Coverage: US/AC → flows` block (fixed columns + summary line), written as the last block of `sad.md §6` at step 7.
