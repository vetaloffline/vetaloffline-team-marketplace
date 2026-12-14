# Critic phase — Protocol Step 7 for architecture-design

Read [`../../_shared/critic.md`](../../_shared/critic.md) for the canonical dispatch + the F1–F6 skeleton. architecture-design supplies only the dispatch contract, the resolution loop, the pre-write backstop scans, and the F5/F6/F1 specialization below; the agent prompt body lives in [critic-prompt.md](./critic-prompt.md).

## TL;DR (short intro)

Step 7 is a separate **subagent with fresh eyes** (*clean-context critic*: it did NOT see the dialogue with the user). It looks at the final `sad.md` and searches for **6 classes of problems**:

| Class | What it looks for | In plain words |
|---|---|---|
| **F1 Strategic-vector drift** | §4 says one thing, §6 shows another | «the strategic thread breaks» |
| **F2 Size-class creep** | An M feature grew into an L | «scope creep» |
| **F3 Defer vs PRD vector** | A deferred decision touches a PRD-critical parameter | «deferred what the PRD called key» |
| **F4 Silent edits** | The text in sad.md ≠ what the user confirmed | «silent edits after the Socratic walk» |
| **F5 Coverage regression** | Mermaid blocks left as a template, empty sections, orphan ADRs | «structural holes» |
| **F6 Constraint/Quality leak** | §10 uses a number that isn't in the PRD; an ADR has a fake alternative | «contradicts the stack or the PRD numbers» |

After the critic — a separate regex check (Mermaid syntax, ADR name format, §9 without orphans).

---

Runs between the Socratic batch loop (Step 6 — already wrote 12 sections + ADRs to disk in incremental commits) and the finalization commit (Step 7 close). Catches **cross-section drift** caused by user edits during Step 6 (which a per-section loop cannot see — the skill never returns to a previous section after writing it), **ADR coherence problems**, **Mermaid syntax issues**, **NFR-number leaks**, and **strategic-vector contradictions**.

The actual prompt body for the sub-agent lives in [critic-prompt.md](./critic-prompt.md). This file is the dispatch contract + resolution loop + pre-write backstop scans around it.

## Dispatch

Single `Agent` tool call — `subagent_type: "ai-sdd:critic"` (carries `model: opus` + `effort: high`, clean-isolated per [`../../_shared/agent-roster.md`](../../_shared/agent-roster.md); fallback `general-purpose` if the namespaced agent is unavailable), **clean context** — the sub-agent has not seen the Socratic conversation, has not seen the map/scan output, has not seen any earlier skill state.

**What to inline into the prompt** (substituted into the `{{SAD_DRAFT}}` / `{{EDITS_LOG}}` / `{{ADR_SPAWNS_LOG}}` / `{{PRD_PATH}}` / `{{CONTEXT_PATH}}` / `{{ADR_DIR_PATH}}` placeholders in `critic-prompt.md`):

1. The final post-Socratic `sad.md` contents (the full text of the file just written to disk in Step 6e — all 12 sections).
2. The Step-6 edits-log (the array of entries from [socratic-loop.md](./socratic-loop.md)).
3. The Step-6 ADR-spawns log (in-memory array: `{adr_id, title, section, triggered_by}` per spawn).
4. The paths to `docs/changes/<id>/PRD.md`, the glossary `CONTEXT.md` files, and the ADR files of this change (`{{ADR_DIR_PATH}}` = the list of ADR paths from §9 plus `docs/system/**/adr/` to search for `Links` naming `changes/<id>`) — **paths only, not bodies**. The critic reads PRD/CONTEXT and inspects the ADR files itself in clean context to avoid paraphrase-poisoning.

## Output contract

The critic returns a markdown report ≤300 words. Either:

- Literal `NO_CONTESTED_DECISIONS` → proceed straight to Pre-write regex scan + Self-check + finalization commit.
- Or 0-7 findings, one bullet per finding, citing sad-§ + PRD-§ / CONTEXT line + suggested resolution.

Failure classes the critic probes (full definitions in [critic-prompt.md](./critic-prompt.md)):

- **F1 — Strategic-vector drift.** After Socratic edits, §4 Solution Strategy or §1 Quality Goals contradicts a later section's content (e.g. §4 caps async-via-outbox but §6 happy-path shows synchronous call without outbox emit; §1 QG-1=availability dominant but §10 scenarios all measure performance).
- **F2 — Size-class creep.** Socratic edits expanded scope beyond `feature_size` (e.g. M-class feature now has 8 modules in §5 building-block view, which is L-territory; or the §5 Container count / declared surfaces grew past the size class). (§6 flow count is **not** a creep signal — architecture-design only seeds the primary flow(s); `complete-sequence-diagrams` adds the rest.)
- **F3 — Defer vs PRD vector.** A `save_as_oq`-migrated decision touched a feature PRD §6 NFR / §7 KPI, or idea-brief §13 Recommendation / §11 RICE, named as load-bearing. **Differentiate** in finding text: «decision dropped» (hard removal) vs «decision deferred to §11 OD-table» (softer — alive in §11 with owner+due). Both can break the vector, but the deferred form is recoverable if OQ resolves before downstream stages.
- **F4 — Silent edits.** Final `sad.md` text differs from `after` field of an `edit` entry (author silently re-edited after Socratic, bypassing the contract).
- **F5 — Coverage regression.** 12 sections all filled (or `<!-- N/A: <reason> -->`)? Frontmatter `target_surfaces` non-empty AND §5 draws one C4 container per declared surface? §3 has a C4 Context Mermaid block (not template stub)? §5 has a C4 Container Mermaid block (not template stub)? §6 has ≥1 `sequenceDiagram` (architecture-design seeds the primary flow(s); `complete-sequence-diagrams` covers the rest — no cap)? §9 ADR table references every ADR of this change (its `change:` / Links name `changes/<id>`) (no orphans, no missing rows)? §11 contains a row for every `save_as_oq` decision in the edits-log with owner + due?
- **F6 — Constraint / Quality leak.** §10 scenarios reference numbers NOT present in PRD §6 NFR (invented targets); ADR `Considered options` lists a strawman (an alternative excluded by an existing constraint, e.g. «MongoDB» when the repo's convention file / §2 pins Postgres as the only store); §2 Constraints contradicts the repo's conventions (as reported by the `system/` architecture / Step-3 scan) without an Override note pointing at §11.

If the critic returns `CRITIC_BLOCKED: <reason>` (cannot Read PRD/CONTEXT/adr-dir) — STOP and report to the user. Do **not** silent-write the finalization commit.

## Resolution loop

For each finding, surface it to the user via `AskUserQuestion`. Per finding, options:

- **`Accept revert / amendment as suggested`** — apply the critic's suggested edit verbatim.
- **`Accept amendment (different wording)`** — user types alternative wording; skill applies that.
- **`Override (rationale)`** — keep `sad.md` as-is, user provides the rationale.

Constraints:

- **≤2 `AskUserQuestion` batches**, max 4 questions per batch. The user's **second** answer per finding is final (single-iteration cap, mirrors Step 6).
- **`Override` resolutions emit a bullet** into `sad.md` §1 Introduction paragraph 4 (Decision overrides), exactly: «<finding-headline> — overridden by author, rationale: <user-rationale>». This makes the deliberate choice visible to downstream skills (`ai-sdd:complete-sequence-diagrams`, `ai-sdd:api-forge`, `ai-sdd:decide-adr`).

After all findings resolved, re-run the SKILL.md Self-check inline non-negotiables. If any still fail — re-open the relevant `AskUserQuestion` once, then proceed.

## Pre-write backstop scans (Mermaid + ADR title + §9 orphan)

Independent of the critic, before the finalization commit run three structural scans over the post-resolution `sad.md` + this change's ADR files:

### Mermaid validation

Validate **every** Mermaid block in `sad.md` (§3 C4Context, §5 C4Container, §6 sequenceDiagram) per [`../../_shared/mermaid-check.md`](../../_shared/mermaid-check.md) — render-parse with `mmdc` if available, else the structural lint there. A diagram that doesn't parse must never be committed (it renders as a red error box). The lint catches: matched fences (no truncation); every element (`Person`/`Container`/`ContainerDb`/`System*`/`SystemDb`/sequence actors) declared **before** any `Rel(...)` / `->>` that references it; no `Container_Bondary` / `ContainerBoundary` typos (Mermaid silently renders an empty block); no `<placeholder>` template stubs (e.g. `Person(user, "<User>", "<role + intent>")` or `Rel(svc, db, "<reads/writes>")`).

Hit → fix the syntax and re-validate (loop up to 3×). If it still won't parse, re-open `AskUserQuestion` on the offending block with options `Regenerate from CONTEXT + PRD` / `Override (rationale)`.

### ADR title format scan

For each ADR of this change (`docs/system/**/adr/NNNN-*.md` whose Links name `changes/<id>`):

- Filename matches `NNNN-<kebab-case>.md` where NNNN is 4-digit zero-padded.
- Title (filename minus number) reads as a **decision** in imperative form, not a problem. Heuristics for problem-form: starts with a domain term + no verb (`0003-rate-limiting.md` ✗ — describes the problem; `0003-sliding-window-with-redis.md` ✓ — describes the chosen approach).
- File has Status = `Accepted` (not `Proposed` — this skill is synchronous).

Hit → re-open `AskUserQuestion` on the ADR with options `Rename to decision-form (suggested: <kebab>)` / `Keep as-is (rationale)`.

### §9 orphan scan

- Every ADR of this change (searched in `docs/system/**/adr/` by `change: <id>` / Links) has a row in `sad.md` §9 table.
- Every §9 row references an ADR path that exists.

Hit → re-open `AskUserQuestion` to fix the mismatch (add missing row / remove ghost row / locate missing file).

These three scans are the safety net if the critic missed something (e.g. truncated output, or critic prioritised F1-F4 over F5 due to ≤7 findings cap).

## Failure modes

- **Critic timeout / error** → STOP, report to user. Never fall back to silent finalization commit.
- **Critic returns malformed output** (no bullets, no `NO_CONTESTED_DECISIONS`, no `CRITIC_BLOCKED`) → re-dispatch once with «Your previous output did not match the required format» appended; if still malformed → STOP and ask the user how to proceed.
- **User picks `Override` for every finding** → allowed (SAD authorship is the user's call), but every override emits a §1 ¶4 bullet so the override trail is auditable.
- **Regex scan hits 5+ times** → likely indicates the Step-5 draft generation hygiene check failed (see [draft-generation.md](./draft-generation.md) §«Pre-Socratic hygiene»). Report to user as a process anomaly + ask whether to re-run the section's batch (single section re-do is OK; full Step-6 redo is not — too much churn).
