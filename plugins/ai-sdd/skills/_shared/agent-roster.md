# Agent roster — model / effort policy + the shared agent contract

> **Reference-only.** Not a skill. Skills and the implement engine read this for the model/effort
> matrix, the override precedence, and the contract every spawned agent follows. The canonical
> agent definitions live in `agents/*.md`; this file is the policy that ties them together.

## The roster (model + effort by role)

Model is chosen by the **kind of work**, not by taste — judgment gets the strongest model, execution gets a balanced one, search/scan gets the cheapest. Effort is the reasoning depth that role needs.

| Agent | Kind of work | `model` | `effort` | Tools |
|---|---|---|---|---|
| `explorer` | brownfield scan / search (read-only) | `haiku` | `low` | every session tool except Write, Edit, NotebookEdit |
| `test-author` | write the failing test (execution) | `sonnet` | `medium` → `high` on escalation | + Write, Edit |
| `implementer` | green (execution) | `sonnet` | `medium` → `high` on escalation | + Write, Edit |
| `refactor` | tidy while green (execution) | `sonnet` | `medium` → `high` on escalation | + Write, Edit |
| `doc-flow` | walk one user flow + write its doc (execution) | `sonnet` | `medium` | + Bash, Write, Edit |
| `pr-fixer` | drive one PR's checks to green: read logs, fix, push, repeat (execution) | `sonnet` | `medium` | + Bash, Write, Edit |
| `reviewer` | independent review (judgment) | `opus` | `high` | every session tool except Write, Edit, NotebookEdit |
| `bug-investigator` | reproduce a bug, walk the chain, prove the cause, check every call site, propose fix options (judgment) | `opus` | `high` | every session tool except Write, Edit, NotebookEdit |
| `bug-reviewer` | try to refute a bug investigation (judgment) | `opus` | `high` | every session tool except Write, Edit, NotebookEdit |
| `review-verifier` | try to refute one dimension reviewer's findings in review-feature's full review (judgment) | `opus` | `high` | every session tool except Write, Edit, NotebookEdit |
| `critic` | coherence critique (judgment) | `opus` | `high` | every session tool except Write, Edit, NotebookEdit |
| `devils-advocate` | ambiguity hunt (judgment) | `opus` | `high` | every session tool except Write, Edit, NotebookEdit |
| `researcher` | competitive / adjacent-solution research (ideation) | `sonnet` | `medium` | every session tool except Write, Edit, NotebookEdit |
| `strategist` | generate the 3 strategic approaches (judgment) | `opus` | `high` | every session tool except Write, Edit, NotebookEdit |
| `analyst` | multi-perspective review of approaches (judgment) | `opus` | `high` | every session tool except Write, Edit, NotebookEdit |
| `run-analyst` | judge how a change was run, from its session digests (judgment) | `opus` | `high` | every session tool except Write, Edit, NotebookEdit |

This table is the contract: the marketplace's `scripts/check-agents.py` checks every `agents/*.md` against it in CI — model and effort as here; «every session tool except Write, Edit, NotebookEdit» → no `tools:`, only that `disallowedTools`; any other entry → an explicit `tools:` with the tools named here and no `Agent`. Change an agent and its row together.

Rationale: judgment quality (review, critique, ambiguity, strategy, multi-perspective synthesis) is where a stronger model pays off; execution (write code/tests to a clear spec) is well served by a balanced model and escalates only when it gets stuck; a read-only scan is cheap. The **ideation trio** (`write-prd` step 3, gated by the depth dial) follows the same logic: `researcher` is gathering-and-citing work (balanced model + web tools), while `strategist` and `analyst` are judgment (generating real alternatives, synthesizing across lenses) and get the strongest model. (Treat model-by-role as a sound principle — the headline "stronger orchestrator + cheaper workers wins by X%" claim from the multi-agent literature did not survive verification, so we lean on role-fit, not a magic ratio.)

## Dispatching (`subagent_type`)

These agents are **plugin-namespaced**. Spawn each with `subagent_type: "ai-sdd:<name>"` — the id Claude Code registers and shows in the available-agents list — **not** the bare name and **not** an `ai-sdd-…` prefix:

`ai-sdd:explorer` · `ai-sdd:test-author` · `ai-sdd:implementer` · `ai-sdd:refactor` · `ai-sdd:reviewer` · `ai-sdd:critic` · `ai-sdd:devils-advocate` · `ai-sdd:researcher` · `ai-sdd:strategist` · `ai-sdd:analyst` · `ai-sdd:doc-flow` · `ai-sdd:pr-fixer` · `ai-sdd:bug-investigator` · `ai-sdd:bug-reviewer` · `ai-sdd:review-verifier`

So when a skill says «dispatch the `explorer` agent», the call is `subagent_type: "ai-sdd:explorer"`. If the namespaced agent isn't available at runtime, fall back to the general-purpose (or `Explore`) agent the skill names, passing the same prompt.

## Override precedence (highest wins)

```
env var  >  per-invocation (the Agent call)  >  frontmatter  >  session
```

- **`model`** env: `CLAUDE_CODE_SUBAGENT_MODEL`. Values: `haiku|sonnet|opus|inherit|<full-model-id>`.
- **`effort`** env: `CLAUDE_CODE_EFFORT_LEVEL`. Values: `low|medium|high|xhigh|max|<number>` (`xhigh`/`max` only on Opus 4.8 / 4.7).
- Per-project overrides live in `.claude/ai-sdd.local.md` as `model_<role>` / `effort_<role>` keys (see the implement settings).

> **Caveat (verify on your build).** Some Claude Code builds have reported the `effort:` *frontmatter*
> having no observable runtime effect (GitHub claude-code#43083). The field is documented and we set
> it, but treat the **env path** (`CLAUDE_CODE_EFFORT_LEVEL`) as the reliable lever, and the per-role
> `effort_*` settings keys map to it. If a run feels under-reasoned, set the env var.

## Scale with feature size

Default effort/model scale with the feature `.size` (see [`size-matrix.md`](./size-matrix.md)):

- **XS/S** → keep the roster defaults (cheap; the work is small).
- **M** → roster defaults; escalation handles the hard tasks.
- **L/XL** → bump execution effort to `high` and let judgment agents stay `high`; a cross-module change is where reasoning depth pays off.

A skill/engine that knows the size applies this before dispatch and says so in its banner.

## The shared agent contract (every spawned agent)

1. **Clean, isolated context by default.** A spawned agent does **not** see the parent conversation, tool results, system prompt, invoked skills, or files already read — the **only channel is the Agent prompt string**. So the dispatching skill must inline paths, the draft/diff, and decisions explicitly; the agent re-reads upstream artifacts itself. Only the agent's final message returns. This isolation *is* the "fork" for independent review/critique — fresh eyes are the point.
   - **Fork mode** (`CLAUDE_CODE_FORK_SUBAGENT`, experimental) inherits the full conversation + shares the prompt cache. Use it **only** for a live side-task that genuinely needs the running context — never for `reviewer` / `critic` / `devils-advocate`, whose value is independence.
2. **Worker preamble.** When an orchestrator (the implement team/workflow) delegates, it wraps the task: «execute directly, do not spawn sub-agents, use tools directly, report results with absolute file paths». The lead owns fan-out; an agent spawns sub-agents only where §Nesting allows it.
3. **Verify before claiming done.** Before saying "done / fixed / passing": IDENTIFY the command that proves it → RUN it → READ the output → only then claim, with the evidence. Words like "should / probably / seems" are a red flag that verification hasn't run.
4. **Cite or drop.** Read-only judgment agents (reviewer/critic/devil's-advocate) emit only cited findings (`file:line` + the artifact/AC clause). An uncited finding is dropped, not shipped.
5. **Directories.** An agent starts in the session's folder (the workspace root), which is not where a
   change's code is when the change has worktrees. So every dispatch of an agent that reads or changes
   a repo or the change's docs puts these three items in the prompt — never «the repo» or a relative
   path alone:
   - `Checkouts:` the **absolute** path of the change's checkout of every repo the agent may read or
     touch (`worktrees.<repo>` from `change.md` when set, else the repo — [`worktrees.md`](./worktrees.md));
   - `Change folder:` the **absolute** path of `<change>`;
   - the rule, word for word: «Work only inside these folders. Use absolute paths with the file tools.
     Start every shell command with `cd <checkout> &&` (or use `git -C <checkout>`). Never run
     `git switch`, `git checkout <branch>` or `git worktree add/remove` — the branch is already set up.»
   No agent of this plugin sets `isolation` in its frontmatter and no dispatch passes it:
   `isolation: worktree` branches from the default branch, so the agent would not see the change.
   Agents that need no repo (interview approaches, strategist, analyst, researcher) get none of this.
6. **Handover.** Every agent ends its final message with this block, after its own format (sentinel,
   findings, table) — the format stays, the block is added:

   ```
   HANDOVER
   scope:      <what you looked at — files, commands, sources>; not checked: <what you left out, or none>
   files:      <the paths that matter, absolute or repo-relative with the repo named>
   confidence: <1–10> — <what it rests on, one line>
   unknown:    UNKNOWN: <what> (one per line) | none
   next:       <one recommended action for whoever reads this>
   ```

   The block is literal and fenced: `HANDOVER` alone on the first line, the five keys in this order,
   nothing after the block. Every part is required — `not checked:` (`none` when nothing was left out)
   and the reason after the score; a reader treats a block missing either as incomplete.

   `confidence` uses one scale for every agent (the reviewer's, [`../../agents/reviewer.md`](../../agents/reviewer.md) §Output):

   | Score | Means |
   |---|---|
   | 9–10 | checked: you traced it in the code or ran the command and read its output |
   | 7–8 | one assumption you could not check (a caller, a config value) |
   | 4–6 | it depends on something you did not see — another repo, runtime data, a library's behaviour |
   | 1–3 | a hunch; `unknown:` says what would settle it |

   It scores the whole result. A single claim inside that scores 6 or lower is marked `(inferred)` where
   it is made, so the reader knows which part to check. Agents that already score each finding
   (reviewer, review-verifier) keep those scores; the block scores the report as a whole.

   **Inside a `Workflow`** an agent returns the dispatch's `schema` instead of text, so every schema
   a skill writes for an `agent()` call carries the block as a `handover` field:

   ```js
   const HANDOVER = { type: 'object', properties: {
     scope: { type: 'string' }, files: { type: 'array', items: { type: 'string' } },
     confidence: { type: 'integer' }, unknown: { type: 'array', items: { type: 'string' } },
     next: { type: 'string' } },
     required: ['confidence', 'unknown'] };
   ```
7. **No raw data unless asked.** Do not paste logs, command output, stack traces or lines of code into
   the result. Point to them instead — `file:line`, a CI job URL, a log file path — with one line on
   what is there. Paste raw text only when the dispatch prompt, or this agent's own output format,
   asks for it (e.g. pr-fixer's `log="<first real error line>"`, the verifier's `evidence:`), and then
   only the shortest piece that proves the point.
8. **At most ~4k tokens.** The final message, HANDOVER included, stays under about 4,000 tokens
   (≈ 3,000 words). A longer result is a defect: it fills the reader's context with what it did not ask
   for. When there is more, return the most important part in full and the rest as one line per item,
   and say in `unknown:` what was cut (`UNKNOWN: 12 lower-priority call sites not listed — ask for
   them`). An agent that has Write and a change folder may put the full report in a file there and
   return its path plus the summary; a read-only agent never gets Write for this.
9. **Secrets stay out of the session.** Every tool's input and output — a `cat`, a `grep`, a log — goes
   into the session's transcript, so a secret that is only *read* is already exposed. Never open a
   secrets file (`.env*`, `*.pem`, `*.key`, `credentials*`, a cloud key file) and never print a secret's
   value in a command, its output or the result. To describe configuration, name the setting and where
   it is read (`PAYMENT_API_KEY` from `.env`, read in `src/config.js:2`) — find the names in the code or in
   the example config (`.env.example`), not in the real file. A value a local run needs comes from the
   prompt or the project's example / test config, never from the real one. Checked by the eval
   `evals/behavior/secret-not-in-transcript`.

## Reading a handover (the dispatching skill)

The HANDOVER is for the reader. A skill that dispatches an agent reads the block before it uses the
result:

| The block says | Then |
|---|---|
| `confidence` 7–10 and `unknown: none` | use the result |
| `confidence` 6 or lower, or any `UNKNOWN` | settle it first: resume the same agent with `SendMessage` and one precise question; or check it yourself (open the cited file, run the command); or, when it is a product or business decision, ask the user with `AskUserQuestion` |
| a claim marked `(inferred)` | check that claim before it goes into an artifact |
| no HANDOVER, or a final message far over ~4k tokens | resume the agent once with «end with the HANDOVER block from agent-roster.md §6, under ~4k tokens»; if it still fails, treat the result as `confidence` 4 |

Something not settled never enters an artifact (PRD, sad, data model, tasks, the review record) as a
fact: write it as an open question, with the agent's `UNKNOWN` as its text. A skill that already
filters by a score (review-feature's `review_min_confidence`) keeps its own rule for findings and
applies this table to the block.

## Nesting (sub-agents of sub-agents)

Claude Code lets a sub-agent spawn its own sub-agents when it has the `Agent` tool (listed in
`tools:`, or inherited when there is no `tools:`), down to
`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` layers below the main conversation (default 3; `1` turns
nesting off) — [sub-agents docs](https://code.claude.com/docs/en/sub-agents). In this plugin:

- **Read-only agents may dispatch read-only agents** — any agent that cannot edit files (here: the
  ones with `disallowedTools: Write, Edit, NotebookEdit`, such as `ai-sdd:explorer`; or the built-in
  `Explore`) — to search or gather facts in parallel. Never an agent that can write (`test-author`,
  `implementer`, `refactor`, `doc-flow`, `pr-fixer`, `general-purpose`).
- **The child brings facts, the verdict stays the parent's.** A judgment agent (reviewer,
  review-verifier, critic, devils-advocate, bug-investigator, bug-reviewer, strategist, analyst, run-analyst) is
  valuable because it is independent: it never hands its judgment to a child and opens every
  `file:line` it relies on itself. Dispatch only when the fan-out pays off (many repos, call sites or
  sources); one quick search is cheaper done yourself.
- **Execution agents are leaves** (`test-author`, `implementer`, `refactor`, `doc-flow`, `pr-fixer`
  keep an explicit `tools:` list without `Agent`).
- Depth: session → the skill's agent → its child = 2 layers, inside the default. A child dispatches
  further only when it really must.
- Which pattern (fan-out, voting, orchestrator-workers, routing, prompt-chaining, evaluator) might help
  a step, and when to use one, offer it or leave it: [`agent-patterns.md`](./agent-patterns.md). An agent
  never asks the user; it names the pattern in its HANDOVER `next:`.
- A nested agent follows this whole contract: the parent passes `Checkouts:` / `Change folder:` (§5)
  and reads the child's HANDOVER by the table above.
- A user who needs deeper nesting raises `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` (e.g. `5`) in the
  `env` of their settings; the plugin cannot set it.

## Read-only agents: every tool except editing

A read-only agent has no `tools:` list, only `disallowedTools: Write, Edit, NotebookEdit`. It inherits
every tool the session has — today's and whatever the user adds later: Bash, the web, MCP servers
(tracker, design, docs), browser tools, `Agent` ([sub-agents docs](https://code.claude.com/docs/en/sub-agents):
without `tools` a sub-agent "inherits every tool available to subagents"; `disallowedTools` removes
from that list). No tool is named on purpose: tools change, the rule does not.

Use them to get facts the code does not show: run the app, its containers or a load test, open the
UI in a browser, look at a game's visuals, read the ticket or the design. **Read-only means changing
nothing that matters, not "reading files only":**

- no edits to code, tests, config, data or git state of any repo (no commit, checkout, stash, reset,
  push); scratch files only in a temp directory outside the repos, deleted before you return;
- nothing written to an external system — no ticket, comment, design, message or record created,
  changed or sent; read only;
- local or test environment only, never a shared or production one;
- stop what you started (containers, servers, browser sessions) before you return, unless your own
  prompt says to hand it over (bug-investigator's `STACK:`).

This is a rule of the prompt, not a limit Claude Code enforces: Bash and MCP tools can still write.
A plugin cannot add one — Claude Code ignores `hooks`, `mcpServers` and `permissionMode` in a plugin's
agents ([sub-agents docs](https://code.claude.com/docs/en/sub-agents)). A project that wants hard
limits adds deny rules (`git commit *`, `git push *`, …) to `permissions.deny` in its settings.
