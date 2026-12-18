# Escalation — when RED won't go GREEN

A test that stays red after a normal GREEN attempt is a signal, not a nuisance. Climb this ladder in order; never short-circuit it by weakening the test.

This ladder is for an AC that exists and is **wrong** or too hard to meet. A case that **no** AC decides is not an escalation — it is an AC gap: the agent reports `AC_GAP`, the engine asks the user and may add a new AC → [`../../_shared/ac-gap.md`](../../_shared/ac-gap.md).

## The ladder (in order)

1. **Re-attempt** up to `max_red_retries` times. Re-read the failing line, the task `acs`, and the relevant `data-model.md` / the API contract named in `<change>/contracts/api-sync-report.md` / the Accepted ADRs listed in sad §9 (in `docs/system/…/adr/`). Often the GREEN missed a detail the contract already specifies.
1a. **Three fixes failed — ask about the design, not the code.** After the third failed GREEN attempt
   on the task, stop: no fourth attempt and no silent step up the ladder. Look at the three attempts.
   When each fix moved the failure to another place (fixed one assertion, broke another; a new shared
   state, coupling or order problem each time), the design is the likely cause. Ask the user, per
   [`../../_shared/ask-style.md`](../../_shared/ask-style.md), naming each attempt (what it changed,
   what broke): «Revisit the design — the cause may be in `sad.md` or an ADR: `/ai-sdd:architecture-design`
   or `/ai-sdd:decide-adr` for it» / «Keep climbing the ladder (stronger model, voting, split)» / «Stop
   the task». The first is recommended when the failure moved between places, the second when the
   same assertion stayed red each time. No one to ask (a workflow, an unattended run) → stop the task
   and report the three attempts. With `max_red_retries` below 3 this comes when the retries run out.
2. **More-capable model.** If retries stall, re-dispatch the GREEN step on a stronger model (raise `model_implementer` for this task). A harder task sometimes just needs more capability. If it is still red, voting (two implementers in separate worktrees, keep the green one with the smaller diff) may get it out of one wrong idea — it costs two runs, so ask the user first ([`../../_shared/agent-patterns.md`](../../_shared/agent-patterns.md)).
3. **Split the task.** If the task turns out to bundle two concerns (e.g. a validation rule *and* an audit write), split it into two with a dep edge, and drive each with its own RED. Update `docs/changes/<id>/tasks/tasks.json` + `tasks/tracker.md` so the DAG stays the source of truth.
4. **Ask a human — the test may encode a wrong AC.** If the code is right and the *test* asserts something the AC doesn't actually require (or the AC itself is wrong), STOP and ask. Surface: the failing line, the AC text, and why they conflict. **Never** edit the test to be less strict to make a wrong AC pass — fixing the AC is a `write-prd`/`clarify-prd` change with the human in the loop.
5. **Rollback to the last green.** If none of the above resolves it, revert this task's working changes to the last green commit so the tree is never left broken.

## `stop_on_red` decides what happens to the rest

After the ladder is exhausted on a task:

- **`stop_on_red: true`** (default) → halt the run. Report the blocked task, the failing line, and where in the ladder it stalled. Nothing half-done is committed.
- **`stop_on_red: false`** → drop this task, **auto-block its transitive dependents** (their deps will never complete), and continue the independent branches. The final summary lists every dropped + blocked task with the reason.

## Never

- **Never weaken a test** to get green. The test is the spec made executable; if it's wrong, that's a human decision (step 4).
- **Never commit a red or a skipped hard-gate** as "done". A NON-red integration tier is labelled, not hidden.
- **Never leave the tree broken.** Rollback (step 5) is the floor.
