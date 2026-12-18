# Agent-team execution (`team_mode: true`)

When the decision tree selects the team, the engine becomes a **lead** coordinating three roles as Claude Code [agent teams](https://code.claude.com/docs/en/agent-teams) teammates, one git worktree per agent, with commits serialized by the lead. Use this for features with genuine parallel width and a desire for an independent review pass.

**What a team is now.** Agent teams are experimental and off by default. There is no tool that creates or deletes a team (the old `TeamCreate` / `TeamDelete` are gone): a session has exactly one team, and the lead adds a teammate by calling the Agent tool with a `name`. That works only when the session has `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` (settings `env` block or the shell) and is interactive — in `claude -p` the same call runs an ordinary subagent. A teammate is a full Claude session of its own: a team costs about 7× the tokens of one session in plan mode (docs, costs), so keep 3–5 teammates with ~5–6 tasks each, on `sonnet`.

## Roles (the shipped subagents)

Spawn each as a teammate: the Agent tool with a `name` (`test-author-1`, `implementer-1`, `reviewer-1`, … — one per parallel lane, up to `max_parallel_agents`) and its plugin-namespaced `subagent_type` — `ai-sdd:test-author`, `ai-sdd:implementer`, `ai-sdd:reviewer` (see [`../../_shared/agent-roster.md`](../../_shared/agent-roster.md) §Dispatching). The teammate keeps the definition's `tools` / `disallowedTools` and `model` and gets `SendMessage` (plus the Task tools when the session has them); the definition's `skills` are not applied; it starts in the lead's permission mode.

- **[`test-author`](../../../agents/test-author.md)** (`ai-sdd:test-author`) — RED only. Writes the failing test(s) for a task's `acs`, runs them, classifies the first run (GOOD/BAD/false-pass/NON-red per [`tdd-loop.md`](./tdd-loop.md)), and hands over the quoted failing line. Never writes production code.
- **[`implementer`](../../../agents/implementer.md)** (`ai-sdd:implementer`) — GREEN + REFACTOR + GATE. Takes a task with its red test, writes the minimal code to pass, refactors while green, runs the per-task gate. Never weakens the test.
- **[`reviewer`](../../../agents/reviewer.md)** (`ai-sdd:reviewer`) — read-only. Two stages: stage-1 spec/AC compliance (does the change satisfy the `acs` it claims?), stage-2 quality (conventions, edge cases, anti-patterns). Has no write tools.

## Setup

1. **Check that teams are on.** `printf %s "${CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS:-}"` prints `1`, else the decision tree never picks the team. Spawn the first teammate; when the call comes back as a finished subagent result instead of a teammate (a `-p` session, or teams off after all), stop spawning, keep that result, and run the rest in the next mode of the decision tree — say so in the banner.
   **Build the shared task list with every link — before the first teammate is spawned.** This is not optional and not «when the tools are there»: the list is how the team sees what is blocked by what.
   - **Load the Task tools.** `TaskCreate`, `TaskList`, `TaskGet`, `TaskUpdate` are often deferred: load them first (`ToolSearch`, query `select:TaskCreate,TaskList,TaskGet,TaskUpdate`). Only when the session has no Task tools at all does the lead keep the list in `tasks/tracker.md` and hand out work by `SendMessage` — and the banner says so.
   - **One entry per step a teammate does**, named `<task id> · <step>`: `T1 · RED`, `T1 · GREEN`, `T1 · REFACTOR` (and `T1 · REVIEW` when the run reviews each task — `deliver`); a task with `existing: true` has `· PIN` only. Each step is blocked by the step before it in the same task.
   - **Every `deps` edge becomes a link, at once:** the first step of a task is blocked by the last step of every task in its `deps` (T4 depends on T1, T2, T3 → `T4 · RED` blocked by `T1 · REFACTOR`, `T2 · REFACTOR`, `T3 · REFACTOR`). The serialization lanes below add their links the same way (overlapping `files_hint`, `layer: migration` in ordinal order). No link that `tasks.json` and the lanes do not give.
   - **Tasks added later get their entries and links when they appear** — an `R…` from a review, an `E…` from e2e, a task sent back for a new AC.
   - **The lead's checks sit on the links.** A teammate marks its own step completed; the next step still starts only when the lead assigns it — after the lead confirmed a good red before `· GREEN`, after the gate and DoD before the commit. Status can lag (a teammate may not mark its step completed), so the lead checks the work itself before it assigns what was blocked.
   - `tasks/tracker.md` stays the record on disk (`todo` → `committed (<sha>)` → `done (<PR>)`); the task list is the live view.
   Print the list's size in the banner: `task list: <n> entries, <m> links`.
   **The full task text goes in each entry's body** (title, `acs` text pulled from PRD §5, `dod`, `files_hint`, the step). Teammates do NOT read the plan or the conversation; the entry body is their whole brief — so it also carries `Checkouts:` (the absolute path of the agent's worktree), `Change folder:` (absolute `<change>`) and the work-only-there rule ([`../../_shared/agent-roster.md`](../../_shared/agent-roster.md) §Directories). `files_hint` paths are relative to that checkout.
2. Give each agent its own git **worktree** of the task's owning code repo (`isolation: worktree` is required for the team — the guard enforces it), started from the tip of the change's branch: `git -C <checkout> worktree add -b <branch>--<agent> <abs repo>/.claude/worktrees/<name>--<agent> HEAD`, then set up as any worktree — the `.worktreeinclude` copy, then the setup command ([`../../_shared/worktrees.md`](../../_shared/worktrees.md) §Creating worktrees step 3: the key, else the repo's `scripts/worktree.sh setup`). One per agent per repo it works in; no two agents share a tree; never in the docs repo — [`../../_shared/worktrees.md`](../../_shared/worktrees.md) §Per-agent worktrees, [`./inputs.md`](./inputs.md) §Repos and branches.
3. Set per-role **model + effort** from `model_*` / `effort_*` + the `.size` scaling, and export the env vars for the dispatch — all per [`../../_shared/agent-roster.md`](../../_shared/agent-roster.md) (roster defaults: test-author/implementer `sonnet`+`medium`, reviewer `opus`+`high`). Print the resolved per-role model+effort in the banner.

## Flow per task

`test-author` (RED) → `implementer` (GREEN+REFACTOR+GATE) → `reviewer` (review, and the DoD check when the task's `dod` needs more than the gate — [`tdd-loop.md`](./tdd-loop.md) §The task's DoD). The lead **assigns** each step to a teammate by name; teammates do not self-claim and do not hand work to each other directly — RED → GREEN, `AC_GAP:` questions and commits go through the lead, because the TDD order and the gate are the lead's. What they may do directly is talk: a teammate asks another by name what a test means or what a parallel task exports, they agree on what their tasks share (a function name, a format), and each tells the lead the agreement in one line — the team rules in [`../../_shared/agent-patterns.md`](../../_shared/agent-patterns.md) §A team or subagents. A teammate reports back when it goes idle (the idle notification carries its final answer, which ends with its HANDOVER). A task with `existing: true` goes `test-author` (PIN, `Existing: true` in its body) → the lead's gate, no implementer ([`tdd-loop.md`](./tdd-loop.md) §Existing behaviour). A task advances only when its `deps` are `committed` — the links in the task list show it. The lead pulls unblocked entries off the list and assigns each to a teammate by name (the entry's owner); up to `max_parallel_agents` run at once.

A teammate whose handover carries `AC_GAP:` does not pick the outcome. The lead holds that task (and its dependents) before the gate, asks the user one question per gap ([`../../_shared/ac-gap.md`](../../_shared/ac-gap.md)) while other lanes go on, writes the answer, and sends the task back to `test-author` when an AC was added.

## Serialization lanes (the lead enforces)

Even with worktrees, some tasks must not run concurrently:

- **`layer: migration`** — migrations are an ordered sequence (e.g. golang-migrate's numbered files); run them one at a time, in order. Each migration task first **promotes** its staged `<change>/migrations/[<project>/]<NN>_*` file into the live tree (next free number / fresh timestamp, in ordinal order) before applying it — see [`./inputs.md`](./inputs.md).
- **Overlapping `files_hint`** — two tasks that touch the same file run in the same lane (serialized), or the second rebases on the first. Compute lanes from `files_hint` intersections up front.
- **`layer: ui`** — **not** auto-serialized; UI tasks parallelize unless their `files_hint` overlaps another task's.

Tasks in different lanes with satisfied deps run in parallel; tasks in the same lane queue.

## Commits

The lead **serializes commits in dependency order** regardless of when the work finished. Teammates never commit. After the task's gate (and DoD) the lead commits it in the agent's worktree (`git -C <agent worktree>`, on `<branch>--<agent>`, with the `SDLC-Change`/`SDLC-Task`/`SDLC-AC` trailers — [`tdd-loop.md`](./tdd-loop.md) §COMMIT: GATE + COMMIT are the engine's); for a task that passed its gate the lead brings that commit into the change's checkout — `git -C <checkout> merge --ff-only <branch>--<agent>` when it is a fast-forward, else `git -C <checkout> cherry-pick <commit>` — one commit per task, a task never spans repos — and only then sets it to `committed (<sha of that commit on the change's branch>)` in the tracker, in the docs repo's checkout. A conflict → stop that lane and ask; never resolve it by dropping either side. The history is linear and bisectable even though the work was concurrent.

## Don't over-orchestrate

- **<4 tasks → no team.** The eligibility check already forbids it; if you somehow got here with a tiny DAG, downgrade to sequential. Coordination overhead exceeds the gain.
- A red that survives escalation in one lane follows `stop_on_red`: halt the whole team, or drop that task + auto-block its dependents and let other lanes finish ([`escalation.md`](./escalation.md)).
- **Shut the team down at the end** — teammates never stop on their own. Ask each teammate to shut down (`SendMessage` to it by name with a shutdown request); it may refuse while it is still busy, and shutdown can be slow — wait for each one. The team's config goes when the lead's session exits. Then remove every per-agent worktree (`git -C <repo> worktree remove <path>`) and its branch (`git -C <repo> branch -d <branch>--<agent>`, merged by then). An agent worktree with uncommitted changes → ask before removing.
