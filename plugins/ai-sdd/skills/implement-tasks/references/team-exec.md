# Agent-team execution (`team_mode: true`)

When the decision tree selects the team, the engine becomes a **lead** coordinating three roles through a shared task list, one git worktree per agent, with commits serialized by the lead. Use this for features with genuine parallel width and a desire for an independent review pass.

## Roles (the shipped subagents)

Spawn each by its plugin-namespaced `subagent_type` — `ai-sdd:test-author`, `ai-sdd:implementer`, `ai-sdd:reviewer` (see [`../../_shared/agent-roster.md`](../../_shared/agent-roster.md) §Dispatching).

- **[`test-author`](../../../agents/test-author.md)** (`ai-sdd:test-author`) — RED only. Writes the failing test(s) for a task's `acs`, runs them, classifies the first run (GOOD/BAD/false-pass/NON-red per [`tdd-loop.md`](./tdd-loop.md)), and hands over the quoted failing line. Never writes production code.
- **[`implementer`](../../../agents/implementer.md)** (`ai-sdd:implementer`) — GREEN + REFACTOR + GATE. Takes a task with its red test, writes the minimal code to pass, refactors while green, runs the per-task gate. Never weakens the test.
- **[`reviewer`](../../../agents/reviewer.md)** (`ai-sdd:reviewer`) — read-only. Two stages: stage-1 spec/AC compliance (does the change satisfy the `acs` it claims?), stage-2 quality (conventions, edge cases, anti-patterns). Has no write tools.

## Setup

1. Create the team (`TeamCreate`). Seed a shared **TaskList** from `<change>/tasks/tasks.json` — **the full task text goes in each task body** (title, `acs` text pulled from PRD §5, `dod`, `files_hint`). Teammates do NOT read the plan or the conversation; the task body is their whole brief — so it also carries `Checkouts:` (the absolute path of the agent's worktree), `Change folder:` (absolute `<change>`) and the work-only-there rule ([`../../_shared/agent-roster.md`](../../_shared/agent-roster.md) §Directories). `files_hint` paths are relative to that checkout.
2. Give each agent its own git **worktree** of the task's owning code repo (`isolation: worktree` is required for the team — the guard enforces it), started from the tip of the change's branch: `git -C <checkout> worktree add -b <branch>--<agent> <abs repo>/.claude/worktrees/<name>--<agent> HEAD`, then set up as any worktree — the `.worktreeinclude` copy, then the setup command ([`../../_shared/worktrees.md`](../../_shared/worktrees.md) §Creating worktrees step 3: the key, else the repo's `scripts/worktree.sh setup`). One per agent per repo it works in; no two agents share a tree; never in the docs repo — [`../../_shared/worktrees.md`](../../_shared/worktrees.md) §Per-agent worktrees, [`./inputs.md`](./inputs.md) §Repos and branches.
3. Set per-role **model + effort** from `model_*` / `effort_*` + the `.size` scaling, and export the env vars for the dispatch — all per [`../../_shared/agent-roster.md`](../../_shared/agent-roster.md) (roster defaults: test-author/implementer `sonnet`+`medium`, reviewer `opus`+`high`). Print the resolved per-role model+effort in the banner.

## Flow per task

`test-author` (RED) → `implementer` (GREEN+REFACTOR+GATE) → `reviewer` (review). A task with `existing: true` goes `test-author` (PIN, `Existing: true` in its body) → the lead's gate, no implementer ([`tdd-loop.md`](./tdd-loop.md) §Existing behaviour). A task advances only when its `deps` are `done`. The lead pulls ready tasks off the DAG and assigns them; up to `max_parallel_agents` run at once.

A teammate whose handover carries `AC_GAP:` does not pick the outcome. The lead holds that task (and its dependents) before the gate, asks the user one question per gap ([`../../_shared/ac-gap.md`](../../_shared/ac-gap.md)) while other lanes go on, writes the answer, and sends the task back to `test-author` when an AC was added.

## Serialization lanes (the lead enforces)

Even with worktrees, some tasks must not run concurrently:

- **`layer: migration`** — migrations are an ordered sequence (e.g. golang-migrate's numbered files); run them one at a time, in order. Each migration task first **promotes** its staged `<change>/migrations/[<project>/]<NN>_*` file into the live tree (next free number / fresh timestamp, in ordinal order) before applying it — see [`./inputs.md`](./inputs.md).
- **Overlapping `files_hint`** — two tasks that touch the same file run in the same lane (serialized), or the second rebases on the first. Compute lanes from `files_hint` intersections up front.
- **`layer: ui`** — **not** auto-serialized; UI tasks parallelize unless their `files_hint` overlaps another task's.

Tasks in different lanes with satisfied deps run in parallel; tasks in the same lane queue.

## Commits

The lead **serializes commits in dependency order** regardless of when the work finished. The agent commits its task in its own worktree (on `<branch>--<agent>`, with the `SDLC-Change`/`SDLC-Task`/`SDLC-AC` trailers — [`tdd-loop.md`](./tdd-loop.md)); for a `done` task the lead brings that commit into the change's checkout — `git -C <checkout> merge --ff-only <branch>--<agent>` when it is a fast-forward, else `git -C <checkout> cherry-pick <commit>` — one commit per task, a task never spans repos, with the tracker update in the docs repo's checkout. A conflict → stop that lane and ask; never resolve it by dropping either side. The history is linear and bisectable even though the work was concurrent.

## Don't over-orchestrate

- **<4 tasks → no team.** The eligibility check already forbids it; if you somehow got here with a tiny DAG, downgrade to sequential. Coordination overhead exceeds the gain.
- A red that survives escalation in one lane follows `stop_on_red`: halt the whole team, or drop that task + auto-block its dependents and let other lanes finish ([`escalation.md`](./escalation.md)).
- Tear the team down at the end; remove every per-agent worktree (`git -C <repo> worktree remove <path>`) and its branch (`git -C <repo> branch -d <branch>--<agent>`, merged by then). An agent worktree with uncommitted changes → ask before removing.
