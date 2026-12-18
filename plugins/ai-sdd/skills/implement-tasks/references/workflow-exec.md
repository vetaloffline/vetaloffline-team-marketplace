# Dynamic-workflow execution (`workflow_mode: auto`)

When the decision tree selects the workflow, the engine **generates a `Workflow` script** from the DAG and runs it. This is the unattended, maximally-parallel mode: each independent task flows through its own pipeline, and a failure drops only that task's subtree while other branches keep going.

## Why a generated workflow (not a fixed one)

The shape of the work is `<change>/tasks/tasks.json` — different every change. So the engine emits a script tailored to this DAG: validate → layer → fan-out → per-task pipeline. The script is data-driven from the tasks array; the engine fills it in and invokes `Workflow`.

## Generated script shape

```js
export const meta = {
  name: 'ai-sdd-implement-tasks-<id>',
  description: 'TDD-implement <id> from tasks.json (dynamic DAG)',
  phases: [{ title: 'Implement' }, { title: 'Review' }],
}

// tasks + deps are inlined from docs/changes/<id>/tasks/tasks.json by the engine
const TASKS = /* [{id, title, project, layer, deps, acs, dod, files_hint, staged?, existing?}, ...] */;

// Kahn layers → phases; within a layer, fan out up to the parallel cap.
// Each task is one independent pipeline: write-test → implement → verify → [review] → commit.
const done = new Set();
for (const layer of kahnLayers(TASKS)) {              // computed from deps
  await parallel(layer.map(t => () =>
    pipeline([t],
      () => agent(redPrompt(t),     { phase:'Implement', label:`red:${t.id}`,   schema: RED_VERDICT }),
      // existing: true → PIN only: no green stage, verify gates the pinned test (GOOD_green → verify)
      r  => t.existing ? r : agent(greenPrompt(t,r), { phase:'Implement', label:`green:${t.id}`, schema: GATE_VERDICT }),
      g  => agent(verifyPrompt(t,g),{ phase:'Implement', label:`verify:${t.id}`,schema: GATE_VERDICT }),
      v  => agent(reviewPrompt(t,v),{ phase:'Review',    label:`review:${t.id}`,schema: REVIEW_VERDICT }),
    ).then(res => { if (res?.gate_green) done.add(t.id); return {t, res}; })
  ))
}
```

- **Every prompt names the directories.** `redPrompt` / `greenPrompt` / `verifyPrompt` / `reviewPrompt` each inline `Checkouts:` (absolute — the change's checkout of the task's owning repo, or the task's per-agent worktree), `Change folder:` (absolute `<change>`) and the work-only-there rule ([`../../_shared/agent-roster.md`](../../_shared/agent-roster.md) §Directories). A workflow `agent()` has no working-directory option, so the prompt is the only way an agent learns where to work.
- **Schema-validated verdicts.** Each stage returns a structured verdict (`RED_VERDICT { class: GOOD|BAD|false_pass|NON|GOOD_green|weak_green|red, failing_line, ac_gaps[] }` — the last three for an `existing: true` task, whose pipeline is red(PIN) → verify with no green stage; `red` drops it and the engine asks the user per [`tdd-loop.md`](./tdd-loop.md) §Existing behaviour, `GATE_VERDICT { unit, integration, lint, vet, gate_green, ac_gaps[] }`, `REVIEW_VERDICT { ac_satisfied, issues[], dod: { status: met|not_met|cannot_check|by_gate, evidence } }` — `reviewPrompt` carries `DoD check: <task id>` when the `dod` needs more than the gate, [`tdd-loop.md`](./tdd-loop.md) §The task's DoD; `not_met` is a failed gate, `cannot_check` stops the task before its commit and the engine asks the user after the workflow returns) so the orchestrator branches on data, not prose. Every one of these schemas also carries `handover` — the HANDOVER block as a field ([`../../_shared/agent-roster.md`](../../_shared/agent-roster.md) §6) — and the engine reads it by §Reading a handover before it commits the task.
- **AC gaps wait for the user.** A workflow cannot ask. A task whose RED or GREEN verdict carries a non-empty `ac_gaps[]` (each `{case, where, why_no_ac, options[]}`) stops before its commit and is returned as `ac_gap`; its dependents wait like on a drop, other branches go on. After the workflow returns, the engine asks one question per gap ([`../../_shared/ac-gap.md`](../../_shared/ac-gap.md)), writes the answers, and runs those tasks again — sequentially or in a new workflow over just them.
- **Fail drops the subtree.** A stage that throws (or returns `gate_green: false` past retries) drops that task to `null`; the engine removes it from `done`, so every transitively-dependent task is skipped (its deps never complete). Independent branches finish unaffected — this is the workflow's advantage over a team halt.
- **Parallel cap.** `parallel(...)` respects `max_parallel_agents` (the workflow runtime also caps concurrency); a wide layer queues the overflow.

## Serialization inside the workflow

The same lanes as the team apply: `layer: migration` tasks are forced into a single ordered sub-sequence (don't place two migrations in the same parallel layer — chain them via synthetic deps before computing Kahn layers), and tasks with overlapping `files_hint` get a synthetic dep so they never land in the same parallel batch. `layer: ui` is **not** auto-serialized (UI tasks parallelize unless their `files_hint` overlaps). Each migration task **promotes** its staged `<change>/migrations/[<project>/]<NN>_*` file into the live migrations tree (next free number / fresh timestamp, in ordinal order) before applying it — see [`./inputs.md`](./inputs.md).

## Commit + integration

- Commits are made by the engine after each task's pipeline returns `gate_green` (or batched after the workflow returns, if `auto_commit: per_phase`), in the change's checkout of the owning repo (per-agent worktrees are merged back first — [`../../_shared/worktrees.md`](../../_shared/worktrees.md) §Per-agent worktrees), with `SDLC-Change`/`SDLC-Task`/`SDLC-AC` trailers, serialized in dependency order. In a multi-repo workspace each task's stages run in its owning repo (worktree there, that repo's commands) and the commit lands in that repo (a task never spans repos) while the tracker update stays in the docs repo; see [`./inputs.md`](./inputs.md) §Repos and branches.
- Integration tier follows `require_integration`: in CI (Docker present) the integration RED→GREEN runs inside the verify stage; locally under `auto` with no Docker it's NON-red and the proving run relies on CI for the integration green.

## Graceful fallback

If the `Workflow` tool is **not available** at runtime, this whole mode is skipped by the decision-tree guard — the engine falls through to the team (if eligible) or to sequential single-agent TDD. The generated script is never a hard dependency.
