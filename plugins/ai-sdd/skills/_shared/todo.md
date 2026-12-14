# `_todo/` — what the user put off (the «not now» contract)

> **Reference-only.** Not a skill. Every skill that works on a change follows it: what the user does
> not want to work on or fix now is kept in the change's `_todo/` folder, and `close-change` turns it
> into backlog tasks when the change is merged.

## When an item is created

The user says about something a skill raised — a question, a decision, a finding, a fix — «not now»,
«later», «I don't want to work on this», «не зараз», «відклади», «потім», «не хочу це фіксити». The
skill writes the file and carries on with its next step.

- Only on the user's word. A skill never puts something off on its own.
- A question with a free option slot may offer «Later — to `_todo`». `AskUserQuestion` holds four
  options, so where all four are taken the user says it in the free-text answer.

## What never goes to `_todo/`

| Case | What happens instead |
|---|---|
| Anything that blocks the release: a stage-1 review finding, an `e2e` product bug, a `FAIL` in `verify-ui`, an AC not met | Refuse and say so plainly: this is important, it blocks the release because <why>, it cannot simply be put off. Offer: fix it now, or «not an issue» with a reason. Removing the requirement is a PRD change with its owner, not a deferral |
| A decision the artifact cannot be complete without | «Save as open question» with owner + due ([`socratic-loop.md`](./socratic-loop.md)) |
| A question that must be closed inside this change (`owner: development`, PRD §8, SAD §11) | It stays there, with owner + due |
| A rejected idea nobody wants later | «Drop» |
| No change to attach it to (`review-feature` on a PR link, `check-pr` on a PR with no change) | Nothing is written; say so in one line |

## The file

`<change>/_todo/<NN>-<slug>.md`, one file per item, `NN` continuing from the highest number in the
folder. One file per item keeps two stages or two branches from conflicting.

```markdown
---
status: open              # open → moved | resolved
kind: question            # question | fix | improvement
stage: review-feature     # the skill that raised it
date: 2026-11-09
feature: api/billing/invoices  # from touches:, when the item is about one feature
topic: invoice export    # the area of work, 1–3 words, not this item's question; a hint for close-change
backlog:                  # filled by close-change: BL-NNNN
---
# <What is left to do or decide, one line>

## Problem
<What has to be solved and why it came up — enough for someone who was not in this session.>

## Proposed answers
- <option> — <what it gives, what it costs>
(or «none proposed»)

## Where
<file:line, AC, PRD section, review record — whatever the item is about.>
```

**The topic** names the area of work, not the item: «discount calculation», not «price rounding after
a discount». Before naming a new one, read the other files in `_todo/` and reuse a topic that fits.

Written in the language of the change's PRD.

## When it is written

- **At once**, before the next question: an interrupted session must not lose it. This is not held
  back until the end of a section, unlike the artifact the skill is writing.
- In the docs repo, on the change's branch, committed together with the skill's next commit. A skill
  that makes no other commit commits it alone: `docs(<id>): todo <slug>`. With no branch yet
  (`status: draft`) the file waits for the first commit on the branch.
- The folder grows through the whole flow. When a later stage settles an item, that stage sets
  `status: resolved` and adds one line saying how.
- `sync` never copies `_todo/` into `docs/system/`.

## At close

`close-change` handles it once every PR of the change is merged. It reads `_todo/` from the default
branch, takes the items with `status: open`, and **does not ask**: it says which items there were and
which backlog tasks it is creating, then creates them.

**Grouping.** All items of one feature go into one backlog task, however many there are. A separate
task only when the work is genuinely different: another project or area that would be a change of its
own. Read all the items before deciding; `topic` is a hint, and differently worded topics do not split
a feature. Items with no `feature:` group by area of work. When several changes close in one run,
their items are grouped together.

**An existing task.** An `open` backlog task for the same feature and area of work gets the new items and
another `from:` line instead of a new task. A task already `taken` or `closed` is left alone.

**The items.** Each moved file gets `status: moved` and `backlog: BL-NNNN`; it stays in the folder as
the record. A second run finds nothing open and does nothing.

## The backlog task

`<docs_root>/backlog/BL-NNNN-<slug>.md`, `NNNN` continuing from the highest number on the default
branch. A `backlog/README.md` that defines another format wins over this one.

```markdown
---
id: BL-0007
status: open              # open → taken → closed
type: feature             # feature | bug
feature: api/billing/invoices
from:
  - 2026-11-05-feature-invoice-csv-export
---
# <The topic, phrased as a task>

<One paragraph: why this is worth doing.>

## Items
- [ ] <item headline> — <the problem in one line>; proposed: <the answers, or none>.
  Source: changes/<id>/_todo/03-<slug>.md
```

When `backlog/` has no `README.md`, `close-change` creates it with these closing rules, so that
`start-change` and `close-change` can follow them:

```markdown
# Backlog

One file per task: `BL-NNNN-<slug>.md`. Filled by `close-change` from the `_todo/` of merged changes.

- `open` — not taken.
- `taken` — `start-change` opened a change for it; the file links to `changes/<id>`.
- `closed` — `close-change` closes it when that change is merged.
```
