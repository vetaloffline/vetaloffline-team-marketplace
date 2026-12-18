# Tracker — <id>

> Status of every task in the epic. States: `todo` · `in_progress` · `blocked` ·
> `committed (<sha>)` — `implement-tasks` writes it once the task's commit is on the change's branch ·
> `done (<PR link>)` — `ship-feature` writes it when it opens the pull request that carries the task.

| # | Task | Project | Layer | Owner | Estimate | Blocked by | Status |
|---|---|---|---|---|---|---|---|
| T1 | <title> | <project> | migration | <owner / TBD> | S | — | todo |
| T2 | <title> | <project> | domain | <owner / TBD> | M | — | todo |
| T3 | <title> | <project> | infra | <owner / TBD> | M | T1, T2 | todo |
| T4 | <title> | <project> | app | <owner / TBD> | M | T3 | todo |
| T5 | <title> | <project> | ports | <owner / TBD> | M | T4 | todo |
| T6 | <title> | <project> | tests | <owner / TBD> | S | T5 | todo |

**Total:** <N> tasks, ~<P> person-days.
