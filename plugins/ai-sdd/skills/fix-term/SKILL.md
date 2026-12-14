---
name: fix-term
description: >-
  Use to capture or update domain terms in CONTEXT.md before their meaning
  drifts — whenever a fuzzy word shows up in an interview, PRD, or review and
  you want one canonical definition plus a NOT-reference so a homonym can't
  bite you in six months.
  Triggers on "add term {X}", "what is {X} in our domain", "add to CONTEXT",
  "fix the glossary", "define {X}", "/ai-sdd:fix-term {term}", "fix term {X}",
  "додай термін", "онови глосарій", "що означає {X}".
  Picks the narrowest glossary level that uses the term — a domain, a project or
  the whole system (docs/system/**/CONTEXT.md) — lazy-bootstraps that CONTEXT.md
  from a template, checks every level for a conflicting entry, asks for a
  one-sentence definition + the concept it's confused with, and appends one line
  to ## Glossary. Skip generic tech words (HTTP, queue, cache) — those are not
  domain terms. Output: created/edited CONTEXT.md in docs/system/, written in the
  change's branch.
  Runs anytime, no input gate; write-prd and architecture-design read its
  ## Glossary as the canonical source of role and domain-term names.
triggers:
  - /ai-sdd:fix-term
  - "fix term"
  - "add term"
  - "what is X in our domain"
  - "add to CONTEXT"
  - "fix the glossary"
  - "define X"
  - "додай термін"
  - "онови глосарій"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: fix-term

Lazy utility that fixes the meaning of a domain term in `CONTEXT.md` the moment it first surfaces, so its sense doesn't drift across the pipeline. For each term it captures a one-sentence canonical definition and — when the word is ambiguous — a **NOT-reference** naming the concept it's confused with. Runs anytime, with no upstream gate: a single term mid-interview, or a batch handed over by `write-prd`. The output feeds `write-prd` (role + domain-term names) and `architecture-design` (invariants), which treat `## Glossary` as canonical and override anything that contradicts it.

This is a capture utility, not a Socratic stage — it does **not** run the shared Socratic loop or critic. The one shared dependency is question phrasing:
→ [`../_shared/ask-style.md`](../_shared/ask-style.md)

## Owner

Whoever drives the conversation — anyone who spots ambiguity. Tech Lead approves the canonical form when a term is contested.

## Inputs

- `<term>` — the domain word/phrase to fix. If not given, ask for it.
- (Optional) `<id>` — the change (resolved per [`../_shared/docs-layout.md`](../_shared/docs-layout.md)); its `touches:` tell which projects and domains use the term. Absent → resolved from the checked-out branch; still none → the level is asked directly.
- (Optional) `<level>` — an explicit target: `system`, `<project>` or `<project>/<domain>`.
- (Optional) `pending_glossary_terms` — a batch handed over by `write-prd` after it writes the PRD. Process each term in turn.
- (Optional) proposed phrasings already surfaced in an interview/brainstorm — offer them as definition options instead of asking blank.

## Protocol

1. **Pick the level** — the glossary has three levels in `docs/system/` (layout → [`../_shared/docs-layout.md`](../_shared/docs-layout.md)):

   | Level | File | Use when the term is used by |
   |---|---|---|
   | system | `system/CONTEXT.md` | several projects |
   | project | `system/services/<project>/CONTEXT.md` | several domains of one project |
   | domain | `system/services/<project>/domains/<domain>/CONTEXT.md` | one domain |

   Propose the **narrowest** level that covers every place the term is used — from the change's `touches:` and from where the word appears in the PRD / brief. Confirm with one `AskUserQuestion` (phrasing per [`../_shared/ask-style.md`](../_shared/ask-style.md)) unless `<level>` was given. The target is that file. A new project or domain folder is created only together with its `README.md` stub (one line: «<name> — <scope>»), so the level is never a bare `CONTEXT.md`.
   **Branch check:** edits to `system/` ride in a change's branch. If the docs repo is on its default branch, say so and ask: name the change / continue anyway / stop.
2. **Generic-term filter.** Reject words that name infrastructure or transport rather than the business domain (e.g. HTTP, queue, cache, the datastore, a framework, JSON, REST, gRPC). Refuse: «`<term>` is technical, not a domain word — its choice belongs in the SAD or an ADR, not the glossary». Continue only for genuine domain vocabulary.
3. **Bootstrap (lazy).** `test -f <target>`. Missing → copy [`./templates/CONTEXT.md`](./templates/CONTEXT.md) to `<target>`. Present → read it.
4. **Conflict check — every level, not only the target.** `grep -i "^- <term>"` in `system/CONTEXT.md`, the project and the domain `CONTEXT.md` on the path to the target (and the target itself).
   - Found, identical sense → STOP, report «already in the glossary» with the file. Found at a narrower level but now used more widely → move the line up to the wider level (delete it from the narrower file) instead of duplicating.
   - Found, different sense → escalate via `AskUserQuestion` (phrasing per [`../_shared/ask-style.md`](../_shared/ask-style.md)): «`<term>` is already defined as `<existing>` — same concept or a different one?». If different, propose a disambiguating pair of names (e.g. a billing-scoped vs a runtime-scoped variant) and fix both.
   - Not found → continue.
5. **Ask the canonical definition** — one `AskUserQuestion`: «Define `<term>` in this domain, in one sentence». Offer interview/brainstorm phrasings as options when available; otherwise free text. Follow the explanatory style in [`../_shared/ask-style.md`](../_shared/ask-style.md) — gloss every technical term inline, explain why the definition matters.
6. **Ask the NOT-reference** — one `AskUserQuestion`: «Which concept does `<term>` get confused with, so a future reader doesn't mix them up?». No plausible homonym → `None`.
7. **Compose one line.** `- <term> — <one-sentence definition>. NOT <confused concept + how it differs>.` — or, when step 6 = None, `- <term> — <definition>.`
8. **Append under `## Glossary`.** Read the file, insert the line in `## Glossary` (alphabetical if the section is already sorted, else at the end). Never rewrite existing entries.
9. **Prune empty H2s.** On a fresh bootstrap, delete `## Invariants` / `## Out of scope` if they hold no real content — only `## Glossary` is mandatory. (A genuine invariant or out-of-scope note goes in its section, never as implementation detail.)
10. **Stamp + commit + handoff.** Set `updated_at: <today>` in the frontmatter. Propose `docs(<id>): glossary + <term>` (or `+ <term>, <term2>` for a batch) on the change's docs branch. May fold into the caller's brief/PRD commit. Then **emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) (utility variant) — *What I did* + *Review* (the `CONTEXT.md` path written) + *Run next*: resume your backbone stage (e.g. `/ai-sdd:architecture-design <id>`); standalone — ask whether to resume it (handoff §Continue); called from a stage — return to it.

## Definition of Done

- `<target>` exists and contains `<term>` under `## Glossary` in the «one-sentence canonical + optional NOT-reference» format.
- Any conflict with an existing entry is resolved (reported as duplicate, or disambiguated into distinct names).
- Generic tech words are refused, not stored.
- Empty H2 sections are pruned on bootstrap; `## Glossary` remains.
- The term lives at the narrowest level that covers its use — never duplicated across levels.
- `updated_at` reflects today; a commit is proposed.

## Anti-patterns

- **Glossary as PRD or scratch pad.** Implementation detail («counter stored with a 1-minute TTL») belongs in the SAD/ADR, not here.
- **Empty H2 «for completeness».** A heading with no bullets — prune it.
- **Silent edits.** Adding a term without confirming the definition; the author must control the glossary.
- **Batched «I'll add them later».** Capture each term the moment it surfaces — deferral loses it.
- **Storing generic tech words.** HTTP, queue, the datastore name — refuse them.
- **Rewriting on re-run.** The skill reads and appends; it never overwrites the file.
- **Ambiguous term with no NOT-reference.** A homonym without «NOT …» is a six-month confusion waiting to happen.
- **Term at the wrong level.** A one-domain word in `system/CONTEXT.md` bloats every reader's context; a cross-project word in a domain file hides it from the other projects.
- **Writing `system/` on the default branch** without asking — glossary edits travel with the change.

## References & templates

- [`./templates/CONTEXT.md`](./templates/CONTEXT.md) — output scaffold; inline comments are the per-section contract (Glossary mandatory, Invariants/Out-of-scope pruned when empty).
- [`../_shared/ask-style.md`](../_shared/ask-style.md) — phrasing for the definition / NOT-reference / conflict questions.
- [`../_shared/handoff.md`](../_shared/handoff.md) — stage-handoff block format (utility variant).
- [`../_shared/docs-layout.md`](../_shared/docs-layout.md) — the glossary levels and the read order (top-down, narrower wins).

## Example invocation

> **User:** «add term tenant for 2026-05-21-feature-rate-limiting-per-user»
> **Skill:** `touches: [api/limits/per-user]`, but «tenant» also appears in `billing` features → proposes level **system**; user confirms → target `docs/system/CONTEXT.md`. Branch `feature/rate-limiting-per-user` checked out → OK. Generic filter: `tenant` is domain → continue. File exists → read. `grep "^- tenant"` across `system/CONTEXT.md`, `system/services/api/CONTEXT.md`, `system/services/api/domains/limits/CONTEXT.md` → not found. Definition Q → «a billable customer organisation owning 1+ users». NOT-reference Q → «NOT user — a user is one person inside a tenant». Compose `- tenant — a billable customer organisation owning 1+ users. NOT user (a user is one person inside a tenant).` → append under `## Glossary` → `updated_at: 2026-05-29` → commit `docs(2026-05-21-feature-rate-limiting-per-user): glossary + tenant`. Handoff (utility variant): *What I did* — appended `tenant` to `docs/system/CONTEXT.md`; *Run next* — resume `/ai-sdd:architecture-design 2026-05-21-feature-rate-limiting-per-user`.
