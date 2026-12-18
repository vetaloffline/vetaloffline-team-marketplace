# Agent patterns — a reminder, not a rule

> **Reference-only.** Not a skill. The skills in «Where the skills check» link here from the step where
> they check for a pattern. It names the multi-agent patterns that exist so the session remembers them
> at the moment they could help. It never requires one: the check is required, using a pattern is not.

One pass by one agent is the default and is right for most work. But a single pass can anchor on its
first idea, and a wide search read into one context fills it with raw files until the reasoning gets
worse. At those moments a pattern may do better.

A bare «consider a pattern» in a skill's preamble is skipped: a test run of `fix` (ai-sdd 1.9.0, 2026-12-14)
had the line in context and went straight to one investigator. So each skill checks **named signs at a named
step** — the step right before it dispatches agents or makes the decision — and the table below is the
background for that check.

## Where the skills check

| Skill / agent | Step | Signs | Offer |
|---|---|---|---|
| `fix` | 1, in the same question batch | ≥2 plausible causes · chain across ≥2 projects · several discrepancies to explain | voting (one investigator per hypothesis — as a team when teams are on, §A team or subagents) or fan-out (explorers first) — asked |
| `architecture-design` | 6, in the decision's question | ≥2 viable options and hard to reverse | evaluator: `devils-advocate` Mode B on the options — asked, once per run |
| `implement-tasks` | 7, with the banner | a task touches a migration, auth, money or locking | evaluator: a task-scoped `reviewer` before the gate — asked |
| `implement-tasks` | 5, the decision tree | `team_mode: true` and ≥2 lanes of tasks run at once | a team: its teammates ask each other and agree on what their tasks share — §A team or subagents |
| `deliver` | the whole run | the user called it | a team for steps 1–2 (implementers, testers, in-loop reviewers talk directly, ≤10 messages per dispute); the final review by a fresh subagent — [`../deliver/SKILL.md`](../deliver/SKILL.md) |
| `implement-tasks` escalation | step 2 of the ladder | still red on the stronger model | voting: two implementers in separate worktrees — asked |
| `analyze-change` | 2 | always | fan-out: one `explorer` per session of the change, then `run-analyst` — done, one line said |
| `map-architecture` | 3 | a project too big for one scan | fan-out: one explorer per area — done, one line said |
| every agent | its HANDOVER | it sees a pattern would help | written in `next:`; never asked |

## The patterns (background)

| Pattern | What it is | Search and analysis — fits when | Code change — fits when | Cost |
|---|---|---|---|---|
| **Fan-out** | the same kind of work split into independent parts, run in parallel, results merged | many repos, areas or call sites to search; several sources to read | prep reads before a task (library docs, every caller), so the implementer's context holds only what it needs | one agent per part; cheap with `explorer` |
| **Voting** (best-of-N) | N agents solve the same problem independently, then compare or pick | the cause of a bug has 2–3 plausible hypotheses; a judgment where one opinion may anchor | a task still red after the escalation ladder's model step: two implementers in separate worktrees, keep the one that is green with the smaller diff | N × one agent; expensive for code |
| **Orchestrator-workers** | a lead splits the work at run time, workers do the parts, the lead merges | the parts are not known in advance (the lead discovers them while reading) | a task that turns out to span several modules or repos | lead + workers |
| **Routing** | classify the input first, then send it down the matching path or to the matching model | mixed input: some items need deep work, most need a quick look | cheap model for mechanical tasks, strong model for the hard one | one cheap classification |
| **Prompt-chaining** | fixed steps, each one reads the previous one's output, with a check between | a long analysis that drifts when done in one go: collect → filter → conclude | plan → change → verify, with a gate between steps | sequential, no extra agents |
| **Evaluator** | a second agent in a clean context tries to refute or break the first one's result | a conclusion that will be hard to undo (a cause, an ADR) | a risky change before its gate: migration, auth, money, locking, a race | one judgment agent |
| **Team** | the step's agents work side by side and message each other directly while they work ([agent teams](https://code.claude.com/docs/en/agent-teams)) | hypotheses that should refute each other with evidence, not only in the merge | parallel tasks that must agree on what they share (an interface, a format, a name) | each teammate is a full session — several times the tokens of a subagent |

The plugin already uses several of these on its own: fan-out and orchestrator-workers in
`implement-tasks` (DAG → parallel tasks), `review-feature` (one reviewer per dimension),
`interview` (three strategists, three analysts), `user-documentation` (one agent per flow) and
`bug-investigator` (explorers per repo); prompt-chaining in the pipeline itself and the TDD cycle;
routing in the size, the depth dial and the implement decision tree; the evaluator in `critic`,
`review-verifier`, `bug-reviewer` and `devils-advocate`. Where a skill already runs a pattern, it
does not ask again. The reminder is for the places it does not.

## A team or subagents — decided per step

The pipeline's steps and their order never change for this. Each step that runs several agents
decides on its own how they work together:

- **A team** when the step's agents need to talk to each other while they work — refute each other's
  conclusions, agree on something they share (an interface, a format, a name), split one list of work.
- **Subagents** when each agent does its own part and reports back — a chain where one hands its
  result to the next, an independent search, a verdict that must stay independent.

A team needs agent teams on (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` in the session's settings or
environment) and an interactive session — in `claude -p` an `Agent` call with a `name` runs an
ordinary subagent. Teams off → the step runs with subagents and says so in one line, never silently.
The shared task list (rule 1 below) also needs `CLAUDE_CODE_ENABLE_TODO_TOOLS=1` — without it the
session has no `TaskCreate` / `TaskUpdate`; the team then keeps its list in the step's own file and
says once how to turn it on.

How a team runs, in every step that uses one:

1. The session is the lead. **Before it adds anyone, it writes the step's work as the shared task
   list** — one entry per piece of work, every dependency as a blocked-by link, loading the Task tools
   first when they are deferred (`ToolSearch`, `select:TaskCreate,TaskList,TaskGet,TaskUpdate`); no
   Task tools at all → a list in the step's own file, said once. Then it adds each teammate with the
   `Agent` tool and a `name` (plus the step's `subagent_type`); the teammate's prompt names the other
   teammates and what each one does.
2. Teammates message each other by name for questions, evidence and agreements, and tell the lead in
   one line what they agreed. Anything that changes the step's result goes through the lead: a
   hand-off in a fixed order, a gate, a commit, a write to an artifact, a question for the user.
3. A teammate's final answer reaches the lead when it goes idle; the lead reads its HANDOVER as for
   any agent ([`agent-roster.md`](./agent-roster.md) §Reading a handover).
4. At the end of the step the lead asks every teammate to shut down (`SendMessage` by name) and
   waits for each — teammates never stop on their own.

A team counts as «costs more» in §What to do with the thought: offered, not taken silently —
except where the user already chose it in settings (`implement-tasks`' `team_mode`).

## What to do with the thought

| The pattern would | Then |
|---|---|
| not help: small scope, one obvious hypothesis, one file | nothing; do not mention it |
| clearly help and is cheap: 2–3 read-only agents (`explorer`), no code change | use it and say so in one line: «searched in parallel: 3 `explorer`, one per repo» |
| help, but costs more (judgment agents, voting, anything that changes code) or the gain is not obvious | ask the user once, below |

The question is one `AskUserQuestion` in [`ask-style.md`](./ask-style.md):

- **question** — the step, the pattern by name with its meaning in plain words, and in one sentence
  why it may give a better result here than one pass (e.g. «three hypotheses fit the symptom; one
  agent tends to prove the first one it picks»).
- **Use <pattern> (N agents)** — what runs, in parallel or not, and roughly what it costs.
- **One pass** — the skill's normal step, unchanged.

Ask at most once per skill run. A «one pass» answer stands until the run ends: do not offer a
pattern again in the same run. With no one to ask (a background or unattended run), take one pass and
name the pattern in the handoff as a suggestion.

## Agents do not ask

A spawned agent cannot reach the user and, except `bug-investigator`, cannot spawn agents
([`agent-roster.md`](./agent-roster.md) §Nesting). An agent that sees a pattern would help writes it
in its HANDOVER `next:` — e.g. `next: fan-out per repo — api and admin not searched`. The
dispatching skill reads it like any other handover and applies the table above.

## Limits the patterns do not lift

- **Two agents never change the same checkout.** Parallel code changes need a worktree per agent
  ([`worktrees.md`](./worktrees.md) §Per-agent worktrees inside a change).
- **Judgment agents keep the verdict.** `reviewer`, `critic`, `devils-advocate` and the other judgment
  agents may dispatch read-only agents for facts, never an agent that writes, and never hand the
  judgment itself to a child; their value is that they are independent (agent-roster §Nesting).
- **Plain `Agent` calls first.** Parallel agents are several `Agent` calls in one message. A
  `Workflow` script runs only where a skill already runs one, or when the user asked for it in
  their own words.
- **Every agent follows the shared contract:** clean context, absolute paths, HANDOVER, no raw data,
  under ~4k tokens (agent-roster §The shared agent contract). The merge step reads each handover
  (agent-roster §Reading a handover) and checks the `file:line` it relies on.
- **Size scales it.** XS/S work rarely needs a pattern; L/XL work across several projects often does
  ([`size-matrix.md`](./size-matrix.md)).
