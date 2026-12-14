# AC gap — a case the code meets that no AC decides

> **Reference-only.** Not a skill. `implement-tasks` and `review-feature` follow it, and the
> agents `test-author` and `implementer` report by it. New knowledge found while building goes
> back into the spec — not only into a test and the code — so `sync` carries it to `spec.md`.

## What a gap is

While a task is built (or a finding is reviewed), the code meets a situation — an empty or
boundary input, a duplicate, a missing related object, a dependency that fails, two actors at
once — and the outcome is **business-observable** (the actor would see a different result), yet
nothing says what it must be:

- no AC in `<change>/PRD.md §5`,
- no AC of a touched feature's `docs/system/…/spec.md` that the change keeps,
- no rule in the API contract, `data-model.md` invariants or an Accepted ADR.

Not a gap:

| Case | What happens instead |
|---|---|
| An AC, the contract, an invariant or an ADR already decides it | Follow it; nothing to ask |
| An AC exists but says something the code shows is wrong | That is a **wrong AC** → `implement-tasks` escalation step 4 ([`../implement-tasks/references/escalation.md`](../implement-tasks/references/escalation.md)) |
| A purely internal choice with no observable outcome (a helper's name, a log line, an internal retry) | Decide it in the code; nothing to ask |
| An input only a programming mistake can produce — a missing or wrongly typed argument (`null`, `undefined`, a number where text is expected) that no actor can enter | Guard it the way the code base does; nothing to ask |
| The case belongs to a feature outside `change.md` `touches:` | Still raise it — the user will usually choose «not now» |

## Who raises it

- **`test-author`** — while turning the task's AC into tests it sees a case the AC leave open.
- **`implementer`** — while writing GREEN it has to pick a behaviour for a case no AC decides.
- **The engine of `implement-tasks`** — while it reads the task in SELECT, or a teammate/stage
  reports one.
- **`review-feature`** — a finding about behaviour that no AC requires (the «edge handling that no
  AC requires» of stage 2).

An agent cannot ask the user. It does **not** pick the outcome on its own, does not write a test or
code for the gap's behaviour, and finishes the work its task's own AC need. It adds to its handover:

```
AC_GAP:
- case: <the situation, in business words>
  where: <file:line or the AC/step where it showed up>
  why_no_ac: <which AC / spec / contract it checked and why none decides it>
  options:
    - <outcome A, as the actor sees it>   (recommended — why)
    - <outcome B>
```

An empty list or no `AC_GAP:` block means no gap.

## What the session does — one question per gap

The session that talks to the user (the `implement-tasks` engine or lead, or `review-feature`)
asks one `AskUserQuestion` per gap, phrased per [`./ask-style.md`](./ask-style.md). The question names
the case and the task, and gives the options the agent proposed as the outcomes:

- **«Add AC — <outcome A>» (Recommended)** / **«Add AC — <outcome B>»** — the user picks the outcome; a
  free-text answer with another outcome counts as «Add AC» with that wording.
- **«Not now»** — the gap goes to `<change>/_todo/` per [`./todo.md`](./todo.md) (`kind: question`,
  `stage:` the skill). The code keeps no test for that case.
- **«Not needed»** — the user says the case cannot happen or does not matter; the reason goes into the
  run summary (`implement-tasks`) or the review record (`review-feature`).

The session never adds an AC without this answer, and never puts a gap off on its own.

## «Add AC» — what is written

All in the docs repo, on the change's docs branch:

1. **`PRD.md §5`** — a new AC after the last one, numbered next (`AC-NN`, never renumbering others),
   in the PRD's own format:
   - a feature PRD: `### AC-NN (US-XX) — <coverage type>` (one of the template's five: happy path /
     error / authorization / domain invariant / cross-context) + **Given / When / Then** + `**Feature:**`
     (the task's feature from `touches:`) + `**Changes:** new`;
   - a bug PRD: `### AC-NN — <title>` + `**Feature:**` + `**Before:** none — gap` + **After:**
     Given / When / Then + `**Changes:** new`.

   Plus one line `**Added:** <skill> <date> — <task id or review finding>`, so the PM sees where it
   came from. The text follows the AC rules of the PRD template (business-observable, none of the
   forbidden tokens — no HTTP verbs, paths, status codes, error-code strings, JSON, SQL).
2. **The test plan** — one row for the new AC: in `test-plan.md`, or in the `## Test plan` section of
   `PRD.md` for an XS/S change. The level is the one the task's own tests use.
3. **`tasks/tasks.json` + `tasks/tracker.md`** — the AC id is added to the `acs` of the task that met
   the gap (`implement-tasks`), or the new `R…` task gets it (`review-feature`).
4. **Commit** these files: `docs(<id>): AC-NN from <skill> — <short case>`.

Then the work goes on test-first: the new AC gets its RED like any AC of the task.

`sync` later moves the new AC to the feature's `spec.md` like any other `Changes: new` AC —
nothing extra is needed there.

## Never

- **Never decide a business outcome silently** in a test or the code because no AC covers it.
- **Never write an AC the user did not answer.**
- **Never mix it up with a wrong AC** — a gap adds an AC; changing an existing AC is the escalation
  path (a human decides, `write-prd` / `clarify-prd`).
