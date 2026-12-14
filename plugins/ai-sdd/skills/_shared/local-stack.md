# Local stack — leave it as you found it

A skill that brings a local stack up to run the feature — `e2e` (step 3), `ship-feature` (step 2),
`fix` (when `bug-investigator` is resumed with a start command) — stops what **it** started before
it ends. A stack that was already running stays running: someone else (the user, another change, a
dev server) may be using it.

This is about containers and processes a run starts. Worktrees and their own stacks are removed by
`close-change` (`worktree_teardown`, [`worktrees.md`](./worktrees.md)); a change's worktree stack that
`take-task` set up is not stopped here — but services a skill brought up in it are.

## Steps

1. **Before — record what runs.** In the folder where the start command runs, with the same
   `-f` / `--profile` flags it uses:
   - Docker Compose: `docker compose <flags> ps --services --status running` → `BEFORE`.
   - A dev server on a port: `lsof -iTCP:<port> -sTCP:LISTEN` → running or not.
   - Neither can be read (an unknown wrapper script) → treat everything as running before: stop
     nothing at the end, and say so.
2. **Up.** Run the start command (the `cmd_up` of the e2e suite being run, the repo's documented way, or the one the user
   named). Then read the same listing again → `AFTER`. `STARTED` = what is in `AFTER` and not in
   `BEFORE`. A dev server the skill launched itself: keep its PID.
3. **Down — at the end of the run, whatever the outcome** (green, red, skipped, refused after the
   stack came up). Not while the run still waits for the user's answer on something that needs the
   stack.
   - `BEFORE` held none of the stack's services and that suite's `cmd_down` is set → run `cmd_down`.
   - Otherwise stop only `STARTED`: Compose → `docker compose <flags> rm -sf <STARTED services>`
     (stops and removes those containers; volumes and networks stay); a dev server → kill its PID.
   - `STARTED` is empty → nothing to stop.
4. **Report** one line in the skill's report or handoff: «local stack: started `<services>`, stopped»
   / «left running — it was running before» / «could not stop: `<error>` — run `<command>`».

## Never

- `down -v`, `volume rm`, `system prune` — data is not this run's to delete.
- Stopping a service that was in `BEFORE`, or touching another Compose project.
- Leaving a stack up «for next time». The user can ask to keep it — then leave it and give the exact
  stop command in the report.

## Agents

An agent that starts a stack (`bug-investigator`, with a start command from its prompt) records
`BEFORE` / `STARTED` the same way and puts them in its final message (`STACK: dir=<folder>
flags=<flags> started=<services>`); it does not stop them, because the orchestrator may resume it or
dispatch `bug-reviewer` against the same stack. The skill that dispatched it does step 3 at its own
end.
