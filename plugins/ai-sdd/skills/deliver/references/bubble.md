# The bubble — how the team works inside `deliver`

> **Reference-only.** Read by [`../SKILL.md`](../SKILL.md) steps 1–5. The general team rules are in
> [`../../_shared/agent-patterns.md`](../../_shared/agent-patterns.md) §A team or subagents; the
> implementation roles in [`../../implement-tasks/references/team-exec.md`](../../implement-tasks/references/team-exec.md).
> This file adds what `deliver` needs on top: who is in the team, how a dispute runs and ends, and
> what stays with the lead.

## The task list comes first

Before any teammate is spawned the lead builds the shared task list with all its links, per
[`../../implement-tasks/references/team-exec.md`](../../implement-tasks/references/team-exec.md)
§Setup: `<task> · RED → GREEN → REFACTOR → REVIEW` per task, every `deps` edge as a blocked-by link,
the Task tools loaded first when deferred. An `R…` fix task or a new AC gets its entries and links when
it appears. The list is what you and the team see as «blocked by»; `tasks/tracker.md` stays the record
on disk.

## Who is in it

- **The lead** — the main session. It runs every step's protocol, checks every red, runs every gate,
  makes every commit and every write to the docs, and is the only one that talks to the user.
- **Per lane** (lanes from `files_hint`, as in team-exec): `test-author-<n>`, `implementer-<n>`,
  `refactor-<n>` (or one shared `refactor-1`) and the in-loop reviewer `reviewer-<n>` — each spawned
  with the `Agent` tool, a `name` and its `subagent_type` (`ai-sdd:test-author`, `ai-sdd:implementer`,
  `ai-sdd:refactor`, `ai-sdd:reviewer`). Each prompt names the other teammates of the lane, the task,
  `Checkouts:` / `Change folder:` and this file's rules.
- **Not in it:** the final reviewer and verifier of step 3 — ordinary subagents, fresh each time.

## A dispute — evidence only, at most 10 messages

A dispute is one finding the in-loop reviewer raised and the implementer does not accept (or the
other way round: an implementer's choice a tester or reviewer questions).

1. **Evidence only.** Every message carries at least one of: a `file:line` and what it shows, a test
   run (the command and the failing or passing line), a reproduction (the steps and the observed
   result), or the AC / contract clause it rests on. A message with none is not an argument; the
   other side answers «evidence?» and it still counts toward the cap.
2. **The cap.** At most **10 messages** between the two on one finding, both directions counted. The
   implementer keeps the count and writes it in each message (`3/10`).
3. **It ends one of three ways:**
   - **Agreed with evidence** — one side shows the other is right; the reviewer withdraws the finding
     or the implementer fixes it (through the cycle — SKILL.md step 2). Either way, one line to the lead:
     `finding <headline>: withdrawn | fixed — <the evidence that settled it>`.
   - **Your decision by its kind** — the finding turns out to be an AC gap, «By design», a contract or
     PRD question: it goes to the lead at once, whatever the count.
   - **Cap reached** — the implementer sends the lead both positions, each with its evidence, and stops
     arguing. The lead asks you one question: the finding, both positions, and the choices of
     `review-feature` step 5 (Fix now / Misread / By design / Later for stage 2). Your answer is final
     for this run and goes into the final report.
4. While a dispute is open the task is not committed; other lanes go on.

## What stays with the lead

- Every gate (tests, lint, vet, DoD), every commit, every merge of a lane into the change's checkout.
- Every write to `PRD.md`, the test plan, `tasks.json`, `tracker.md`, `change.md`, `docs/system/`.
- Every question to the user, gathered: when several are open, one `AskUserQuestion` with up to four.
- The order of steps. A teammate that thinks a step is unnecessary says so to the lead; the step runs.

## Shutdown

- In-loop reviewers: when step 1 has no open task (before the final review).
- Everyone else: before `sync` (step 5), and whenever the run stops early (a stop on red, your «stop»).
- How: `SendMessage` to each teammate by name with a shutdown request; wait for each — it finishes its
  current call first. Then remove the per-agent worktrees and their branches (team-exec §Don't
  over-orchestrate). A teammate that will not stop → say so in the final report.
