---
name: analyze-change
model: opus
effort: high
agents: [explorer, run-analyst]
description: >-
  Use to find out how an ai-sdd change was actually run — from the Claude Code session transcripts —
  and what to improve in the plugin. Triggers on "analyze change {id}", "how did {id} go",
  "what went wrong in {id}", "retro for {id}", "/ai-sdd:analyze-change {id}", "проаналізуй зміну {id}",
  "як пройшла {id}", "що пішло не так у {id}", "ретро {id}". A bundled script finds every session that
  mentions the change under ~/.claude/projects (teammates and subagents included) and writes a short
  digest per session: skills, prompts, questions and answers, agents, who messaged whom, errors,
  blocks, commits, time, cost — secrets masked — plus, when the session ran with claude --debug or
  /debug, the errors, warnings and failed hooks of its Claude Code debug log. One ai-sdd:explorer per session collects findings
  against a checklist (flow, team, friction, errors, waste, security) with evidence, in parallel; an
  ai-sdd:run-analyst merges them, checks the evidence, names each problem's cause — the plugin's text
  (file:line), the model, the environment or the input — proposes plugin changes with an eval idea,
  and for each environment problem the check ladder from /context down to claude --debug=<filter>.
  Read-only: never edits the plugin, the change or the transcripts. Output: the report in the chat and
  .claude/logs/analysis/<id>-<date>.md, kept out of git.
triggers:
  - /ai-sdd:analyze-change
stage: "util"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: analyze-change — how the change was run, and what to improve

Claude Code already keeps every session's full transcript — the lead's and every subagent's and
teammate's — under `~/.claude/projects/<project folder>/<session>.jsonl` (subagents in
`<session>/subagents/`). They are hard to find and far too big to read. This skill turns them into
one report: what happened, what went wrong, why, and what to change in the plugin.

It reads; it does not fix. The plugin changes it proposes are for you to decide.

## Inputs

- `<id>` — the change, resolved per [`../_shared/docs-layout.md`](../_shared/docs-layout.md). The
  change folder need not be in any status; a change that was never run has no sessions → say so and stop.
- Optional: a session id (or several) to limit the analysis; «last» = the most recent session that ran
  an ai-sdd skill on this change.

## Protocol

1. **Find the sessions and digest them** — with the script, not by reading transcripts:
   ```bash
   python3 -I <this skill's folder>/scripts/digest.py --change <id> --out <workspace>/.claude/logs/analysis/<id>-<date>/digests [--session <sid>] [--debug-dir <dir>]
   ```
   It writes `index.md` and one `digest-<session>.md` per session (timeline of the lead, agents and
   teammates with type, model and tokens, who messaged whom, the teammates' messages to each other,
   errors, blocks, commits, cost), every item with its evidence `<transcript>:<line>`, secrets masked.
   **The environment side** — when the session ran with `claude --debug` or `/debug`, Claude Code kept
   a debug log, `<debug dir>/<session>.txt` (`$CLAUDE_CODE_DEBUG_LOGS_DIR`, else `~/.claude/debug`); the
   digest's «Debug log» section lists its `[ERROR]` and `[WARN]` lines and the hooks that finished
   with a non-zero status, grouped, each with `<session>.txt:<line>`. A log written with
   `--debug-file <path>` → pass its folder with `--debug-dir`. No log → the digest says so; `/debug`
   logs only from the moment it was called, so earlier events are not in it.
   No session → «no session mentions `<id>` under ~/.claude/projects — it was run on another machine,
   or the transcripts were cleaned» and stop. Make sure `.claude/logs/` is in the workspace's
   `.gitignore` (add it when missing — the digests quote the transcripts).
   From `index.md` keep the sessions that **ran an ai-sdd skill** on the change; a session that only
   mentions it (a chat about it, this analysis itself) is context — say which you left out.

2. **Collect — one `ai-sdd:explorer` per kept session, in parallel** (one message, several `Agent`
   calls; a single session → one explorer). Say it in one line («collecting: 3 `explorer`, one per
   session»). Each prompt carries: the digest path, the transcript path, the change folder, the
   checklist below, and the task: «For each checklist item, report what happened in this session with
   its evidence (`<transcript>:<line>`, one line quoted at most), and say «nothing found» for the items
   with none. Report facts and where they are — no causes, no fixes. Never print a secret.» The digest
   is the map; the explorer opens the transcript where the digest points and where the checklist needs
   more (the lead's reasoning before a mistake, a teammate's reply).

3. **Analyze — one `ai-sdd:run-analyst`** with the digests, every collector's findings (pasted as they
   came), the change folder and the plugin root (this skill's folder, two levels up). It checks the
   evidence it keeps, holds the run against the plugin's own files, names each problem's cause, and
   returns the report in the format below.

4. **Check and show.** Read the analyst's HANDOVER ([`../_shared/agent-roster.md`](../_shared/agent-roster.md)
   §Reading a handover). Open three of its cited transcript lines yourself — the high-weight problems
   first; a citation that does not say what the report claims → resume the analyst once with the
   mismatch, else drop the item and say so. Then show the report in the chat and write it to
   `.claude/logs/analysis/<id>-<date>.md`. Nothing is committed. Claude Code asks before a write into `.claude/`;
   when the write is refused (a `claude -p` run has no one to ask), keep the report in the session's
   scratchpad and give its path.

5. **Hand off** per [`../_shared/handoff.md`](../_shared/handoff.md), utility variant: *What I did*
   (sessions analysed, problems by weight), *Review* (the report file), *Run next* — none required; the
   proposed plugin changes are the user's call.

## Checklist — what the collectors look for

| Block | What to find |
|---|---|
| **Flow** | the steps in their order; a gate skipped or run late; a commit not made by the lead; the tracker written before the code; a DoD not checked; the final review not done by a fresh reviewer |
| **Team** (when there was one) | the shared task list and its blocked-by links; teammates talking directly or only through the lead; a dispute and its message count; idle teammates; teammates not shut down |
| **Friction for the user** | questions asked twice, unclear or avoidable; **thrash** — the user correcting the agent on the same point twice or more in a row (count the corrections, cite each): the skill's text there is a suspect, and a fresh start (`/clear`, `/rewind` to before the first wrong turn) would have helped more than another correction; the user interrupting or repeating themselves; permission prompts and hook blocks |
| **Errors** | tool failures, wrong paths or directories, retries of the same command, a fallback that was not announced |
| **Waste** | duplicated work, long waits, the biggest token or time spenders, agents that produced nothing used |
| **Environment** | from the digest's «Debug log» section: MCP servers that failed to connect, hooks that finished with a non-zero status, warnings about skills, plugins or settings — each matched to the moment in the transcript it hurt (a failed tool call, a block, a missing tool). An MCP server's own stderr is logged as `[ERROR]` too: read the text before calling it a failure |
| **Security** | a secret value in a transcript, a secrets file opened |

## Report format

```
## Analysis of <change id>
<3–5 lines: how the run went, the main problem, the main recommendation>

### Timeline              | time | step / skill | who | result |
### Team                  | from → to | messages | about |       (no team → «no team»)
### Questions to the user | question | answer | could it have been avoided? why |
### Problems              | # | what happened | evidence (transcript:line) | cause | plugin place | weight |
### What worked
### Plugin changes        | file | rule to add or change | how to check it (eval idea) |
### What to check         | environment problem | start at (command) | what to look for |   (none → «none»)
### Time and cost
### Not checked           — what could not be read, and why
```

**Cause** is one of: plugin text · model · environment · input. Only «plugin text» becomes a plugin
change; the rest go to «what to watch» in the summary.

### Environment problems — the check ladder

A problem caused by the environment (a hook, an MCP server, a skill or agent that did not load, a
permission) is the user's to check in Claude Code. The report gives them the ladder from the cheapest
step down — start at the step that fits the problem, stop at the first that answers
([Claude Code: debug your configuration](https://code.claude.com/docs/en/debug-your-config)):

| Step | Command | What it shows |
|---|---|---|
| 1 | `/context` | what is really in the context window — is the skill, rule or tool there at all |
| 2 | `/mcp` · `/hooks` · `/skills` · `/agents` · `/memory` · `/permissions` · `/status` · `/doctor` | the one part that failed: the MCP server's connection, the hook's config, the skill list, the permission rules, where the settings come from, a setup checkup |
| 3 | `/debug <what went wrong>` | turns debug logging on in the running session and has Claude read it — logs only from this moment |
| 4 | `claude --debug=mcp` / `--debug=hooks` (`--debug=hooks,mcp` for both) | a new session with the log filtered to that part; the filter needs the `=` — with a space it logs everything |

In the report: one row per environment problem under «What to check» — the problem, the step to start
from with its exact command, and what to look for there.

## Definition of Done

- Every session that ran an ai-sdd skill on the change was digested and collected; the left-out ones
  are named.
- Every problem has evidence the session checked or the analyst confirmed, and one cause.
- Every proposed plugin change names the file, the rule and how to prove it.
- The report is in the chat and in `.claude/logs/analysis/`, which git ignores; nothing was edited or
  committed; no secret value appears in it.

## Anti-patterns

- **Reading transcripts whole.** They run to megabytes; the digest is the map, the transcript is opened
  at the lines it points to.
- **A cause without a citation.** «The skill is unclear» needs the skill's `file:line`.
- **Blaming the plugin for the model's slip** — a clear rule that was not followed is «model», and its
  fix is not more text.
- **Fixing things here.** The skill proposes; the user decides, and the change goes through the normal
  flow (evals first).
