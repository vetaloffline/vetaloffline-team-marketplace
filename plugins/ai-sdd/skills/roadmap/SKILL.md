---
name: roadmap
description: >-
  Use to keep the portfolio layer above individual features — one living docs/roadmap.md of
  outcomes, one section per product, each structured Now / Next / Later, that links to per-feature docs without duplicating
  them. Triggers on "roadmap", "what's next", "prioritize the roadmap", "add to the roadmap",
  "show the roadmap", "/ai-sdd:roadmap", "роадмеп", "що далі", "пріоритети", "додай у roadmap".
  Captures a candidate as an outcome/problem (lands in Next/Later, RICE-scored), promotes/demotes
  between horizons, and renders the board. It is outcome-altitude — NOT a feature list or a
  dated Gantt; the solution lives in the feature's PRD, not here. It holds development plans
  only: no pipeline stage writes it, and it is not the queue tasks are taken from.
  Output: docs/roadmap.md (repo-root, one file, shared across all features).
triggers:
  - /ai-sdd:roadmap
  - roadmap
  - what's next
  - prioritize the roadmap
  - add to the roadmap
  - show the roadmap
  - роадмеп
  - що далі
  - пріоритети
  - додай у roadmap
owner: vitalii.motylevskyi@webpros.com
---

# Skill: roadmap

The **portfolio layer** above the per-feature pipeline. The SDLC toolkit runs one change at a time under `docs/changes/<id>/` and keeps the current product in `docs/system/`; `roadmap` is the single living view *across* features — what we're doing now, what's next, what's directional later — kept at **outcome altitude** (the "why"/problem), with each item linking to its feature folder rather than restating the PRD.

A roadmap is **direction, not a promise**, and **not a release plan**: feature-and-date roadmaps are the biggest source of waste — they project false certainty, go stale fastest the further out they reach, and commit to solutions before discovery. So this roadmap encodes *decreasing certainty over time* and never carries dates. Repo-level utility (like `map-architecture`) — one file serves the whole repo.

## Owner

Whoever owns product direction (PM / lead / the solo maintainer). They decide what's Now/Next/Later; the pipeline keeps statuses in sync.

## Inputs

- (Optional) a candidate to capture (an outcome/problem in one line), or an action: prioritize / promote / demote / render.
- `docs/changes/*/change.md` — to link items to changes and read their `status:`.
- `docs/system/` — the features that already exist (a Now item for an existing feature names its feature id).

## Protocol

1. **Lazy-create.** If `docs/roadmap.md` is absent, copy [`./templates/roadmap.md`](./templates/roadmap.md) there (the non-commitment disclaimer + one `## <product>` section holding Now / Next / Later, **each rendered as a table** — one row per item). One file, repo root `docs/`, one section per product: the user names the products when the file is created (one product → one section, named after the workspace). A roadmap with no product sections is wrapped under one section on the first write, after asking its name.
2. **The three horizons — content type changes per horizon** (this is the load-bearing rule, not feature-everywhere):
   - **Now** — the outcomes planned for the current period. Item = outcome one-liner + its project; a link to `docs/changes/<id>/` once a change for it exists. Delivery status lives in `change.md`, not here.
   - **Next** — problems/opportunities deliberately **NOT yet spec'd** — an outcome/problem one-liner + a RICE score, no feature folder yet. This is the prioritized candidate pool.
   - **Later** — outcomes/themes, directional only. No features, no scores.
3. **Capture a candidate** → in its product's section (several products and none named → one question; a new product → a new section) add to **Next** (or Later) as an outcome/problem, RICE-scored. **Never** write a solution/feature PRD here — that's `write-prd`'s job when the item is pulled into Now.
4. **Prioritize (RICE).** For Next candidates, score `RICE = (Reach × Impact × Confidence) ÷ Effort` (Impact 3/2/1/0.5/0.25; Confidence 100/80/50%; Effort in person-weeks) → one sortable number; order each product's Next by it descending; scores are not compared across products. RICE is a guide, not a gate — the owner can override. → [`./templates/roadmap.md`](./templates/roadmap.md) shows the columns.
5. **Promote / demote.** Move items between horizons as certainty changes. Promote Next→Now when the team commits to it for the current period. Demote freely; far-out items stay coarse.
6. **Render / write + commit + handoff.** Update `docs/roadmap.md`, set `updated_at`, propose commit `roadmap: <what changed>`. Then **emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) (utility variant) — *What I did* + *Review* (`docs/roadmap.md`) + *Run next*: resume your backbone stage; standalone — ask whether to resume it (handoff §Continue); called from a stage — return to it.

## Plans, not a delivery log

No pipeline stage writes `docs/roadmap.md`: `write-prd` and `ship-feature` leave it alone, and what shipped is recorded in each `change.md` (`status`, `mr:`). Where the next task comes from is decided outside the roadmap (a ticket, a backlog item, a PM's PRD). Keep it current by running this skill when plans change.

## Definition of Done

- `docs/roadmap.md` exists with the disclaimer + one section per product, each with Now / Next / Later, items at **outcome altitude**, a Now item **linking** to its `docs/changes/<id>/` once one exists (no PRD duplication).
- Next is RICE-ordered; no dates anywhere; no feature-level detail in Later.
- `updated_at` reflects the change.

## Anti-patterns

- **A feature-and-date roadmap / a Gantt.** Items are outcomes/problems; dates are absent; the solution lives in the PRD. This is the cardinal sin the research names as the biggest source of waste.
- **Duplicating the PRD** on the roadmap. Link to `docs/changes/<id>/`; the roadmap holds the *why*, not the *how*.
- **Over-detailing Later.** Far-out items are directional one-liners — detailing them is fiction that goes stale.
- **Roadmap-as-promise.** Keep the disclaimer; near-term is firm, far-term will change.
- **Using it as the task queue or a delivery log.** Tasks come from tickets, the backlog or a PM's PRD; what shipped is in `change.md`.
- **Letting it rot.** Nothing updates it automatically — run this skill when plans change.

## References & template

- [`./templates/roadmap.md`](./templates/roadmap.md) — the living-roadmap scaffold (disclaimer + a section per product with Now/Next/Later + RICE columns).
- [`../_shared/handoff.md`](../_shared/handoff.md) — stage-handoff block format (utility variant).
