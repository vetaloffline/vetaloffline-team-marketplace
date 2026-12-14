# Choosing the dimensions, quick or full review (protocol step 2–3)

The user picks **what** to review (the dimensions of [`./review-dimensions.md`](./review-dimensions.md))
and **how deep** (quick or full). Both answers come in one `AskUserQuestion` call.

| | Quick review | Full review |
|---|---|---|
| Reviewers | one `ai-sdd:reviewer` over every picked dimension | one `ai-sdd:reviewer` per picked dimension, in parallel |
| Verification | none — the user sorts the findings | one `ai-sdd:review-verifier` per reviewer tries to refute each finding before the user sees it |
| Runs as | one agent call | a generated `Workflow` script (fallback: parallel agent calls) |
| Agents | 1 | 2 × the picked dimensions, all `opus` |

## Measuring the change (step 2)

Measure every repo of `branches:` first (`git diff --shortstat <base>..<branch>`; lockfiles,
generated files and snapshots excluded) and note which signals hold:

| Signal | How it is detected |
|---|---|
| contract change | `contracts/` or `data-model.md` in the change folder, staged `migrations/`, or a bug PRD's §4 route impact «Schema: yes» / «Contract: yes» |
| multi-repo | code changed in **two or more** repos |
| sensitive paths | the diff touches sign-in, sessions, tokens, permissions / policies, passwords, payments or personal data (by path and identifier: `auth`, `login`, `session`, `token`, `permission`, `policy`, `role`, `password`, `payment`, `billing`, `email`, `phone`, `address`, …) |
| UI surface | `sad.md` `target_surfaces` declares `web-frontend` / `mobile-app` / `desktop-app` |
| large | size `M`, `L` or `XL` (`<change>/.size` or `change.md` `size:`), or more than **~400** changed lines in all |

## Recommending (step 2)

**Dimensions** — mark «(Recommended)» on:

| Dimension | Recommended when |
|---|---|
| `business` | always |
| `contracts` | contract change |
| `links` | multi-repo |
| `security` | sensitive paths |
| `ui` | UI surface (the option is offered only then) |
| `style`, `tests` | never by default — the per-task gate already ran the linter and the tests |

**Mode** — recommend **full** when the change is large, multi-repo, a contract change or touches
sensitive paths; **quick** otherwise.

## The question (step 2)

One `AskUserQuestion` call, per [`../../_shared/ask-style.md`](../../_shared/ask-style.md), in the
user's language. The tool takes at most four options per question, so the dimensions are split in
two multi-select questions:

1. **How deep** (single select) — the recommended mode first:
   - **Quick review** — one reviewer over the dimensions you tick below; you sort the findings.
   - **Full review** — one reviewer per ticked dimension, and a verifier per reviewer that refutes
     wrong findings; 2 agents per ticked dimension.
2. **What to review — the substance** (multi-select): Business logic · API contract and data model ·
   Links between projects · Security.
3. **What to review — code quality** (multi-select): Code style of the project · Tests and edge cases
   · UI (only with a UI surface).

Each dimension option's description says in one line what it checks (from
[`./review-dimensions.md`](./review-dimensions.md)) and, for the recommended ones, which signal
drove it («2 repos changed», «touches `auth/`»). The reason line under question 1 names what drove
the mode recommendation («2 repos, 640 lines, touches `auth/`»).

**Answers:**

- The picked set is the union of questions 2 and 3. The user's choice is final — never add or drop a
  dimension, never switch modes without asking.
- **Nothing picked** in 2 and 3 → ask those two questions again; never run an empty review.
- **`business` not picked** → say once, before dispatch: «the end-to-end AC trace will not run; the
  verdict will be `PASS (partial)`», and go on.
- The answer to «Other» is read as text: a dimension named there counts as picked.

**Re-review after fixes** (the `R…` tasks): the diff is only the commits of those tasks. Recommend
the dimensions of the findings those tasks fixed, and quick mode — unless a fixed finding was stage 1
in `business` or `security`, then full.

## Full review — the workflow (step 3)

Generate one `Workflow` script and run it. The dimension list is data: the **picked** keys only, in
the order `business`, `contracts`, `links`, `security`, `style`, `tests`, `ui`. Each dimension is one
pipeline — its reviewer, then its verifier — so a verifier starts as soon as its own reviewer
finishes. A reviewer that returns no findings skips its verifier.

```js
export const meta = {
  name: 'ai-sdd-review-<id>',
  description: 'Full review of <id>: one reviewer per picked dimension, each checked by a verifier',
  phases: [{ title: 'Review' }, { title: 'Verify' }],
}

// inlined by the skill: change id, every repo's ABSOLUTE checkout (its worktree when change.md has
// worktrees:) + diff range, the absolute change folder, the artifact paths, the directories rule of
// _shared/agent-roster.md §Directories, and for each picked dimension its section of review-dimensions.md
const BRIEF = /* { id, repos: [{checkout, range}], change_folder, artifacts: {...}, rule } */;
const DIMENSIONS = /* [{ key: 'business', probes: '…' }, …] — picked only */;

// the HANDOVER block as a field — _shared/agent-roster.md §6
const HANDOVER = { type: 'object', properties: {
  scope: { type: 'string' }, files: { type: 'array', items: { type: 'string' } },
  confidence: { type: 'integer' }, unknown: { type: 'array', items: { type: 'string' } },
  next: { type: 'string' } },
  required: ['confidence', 'unknown'] };

const FINDINGS = { type: 'object', properties: {
  clean: { type: 'boolean' },
  findings: { type: 'array', items: { type: 'object', properties: {
    stage: { type: 'integer' }, headline: { type: 'string' }, cite: { type: 'string' },
    ac: { type: 'string' }, problem: { type: 'string' }, suggested: { type: 'string' },
    confidence: { type: 'integer', minimum: 1, maximum: 10 } },
    required: ['stage', 'headline', 'cite', 'problem', 'confidence'] } },
  outside: { type: 'array', items: { type: 'object', properties: {
    dimension: { type: 'string' }, headline: { type: 'string' }, cite: { type: 'string' },
    problem: { type: 'string' } }, required: ['dimension', 'headline', 'cite'] } },
  handover: HANDOVER },
  required: ['clean', 'findings', 'handover'] };

const VERDICTS = { type: 'object', properties: {
  verdicts: { type: 'array', items: { type: 'object', properties: {
    headline: { type: 'string' },
    verdict: { enum: ['CONFIRMED', 'REFUTED', 'DOWNGRADED', 'UPGRADED'] },
    stage: { type: 'integer' }, evidence: { type: 'string' }, note: { type: 'string' },
    confidence: { type: 'integer', minimum: 1, maximum: 10 } },
    required: ['headline', 'verdict', 'evidence', 'confidence'] } },
  handover: HANDOVER },
  required: ['verdicts', 'handover'] };

const results = await pipeline(
  DIMENSIONS,
  d => agent(reviewPrompt(BRIEF, d), {
    label: `review:${d.key}`, phase: 'Review', agentType: 'ai-sdd:reviewer', schema: FINDINGS }),
  (r, d) => (!r || r.findings.length === 0) ? { dimension: d.key, review: r, verdicts: [] }
    : agent(verifyPrompt(BRIEF, d, r.findings), {
        label: `verify:${d.key}`, phase: 'Verify', agentType: 'ai-sdd:review-verifier', schema: VERDICTS })
      .then(v => ({ dimension: d.key, review: r, verdicts: v ? v.verdicts : null })),
)
return results
```

- `reviewPrompt` = `Dimension: <key>` + the dimension's probes + the artifact paths + every repo's
  path and diff range + the finding format; never a paraphrase of the implementation.
- `verifyPrompt` = the same paths and ranges + the dimension + the reviewer's findings verbatim.
- `confidence` is required in both schemas: without it every finding of a full review would count as
  5 and `review_min_confidence` would sort nothing. A verdict's `confidence` replaces the reviewer's.
- Each agent's `handover` is read by the skill after the run ([`../../_shared/agent-roster.md`](../../_shared/agent-roster.md)
  §Reading a handover): a dimension whose reviewer or verifier reports `confidence` 6 or lower or an
  `UNKNOWN` is named in the review record with what it could not see.
- A reviewer's `outside` entries (problems of another dimension it tripped over) are merged by the
  skill after the run: dropped if that dimension already raised the same `cite`, otherwise shown as
  **unverified** findings of that dimension — also when that dimension was not picked.

**No `Workflow` tool at runtime** (or the user declines it): run the same agents with the Agent tool —
all reviewers in one message (parallel), then, for each reviewer with findings, its verifier, all in
one message. Say in the review record that the full review ran without the workflow.

**An agent died** (`null`): its dimension is reported as «not reviewed — <agent> failed» and the user
is asked: re-run that dimension / go on without it. A missing verifier → that dimension's findings
are shown **unverified**, marked as such.

## Merging (step 4)

For every finding, apply its verifier's verdict:

| Verdict | What the user sees |
|---|---|
| CONFIRMED | the finding, as filed |
| DOWNGRADED / UPGRADED | the finding at the verifier's stage, both stages and the verifier's evidence shown |
| REFUTED | not a finding — listed once under «Refuted by the verifier» with its evidence, so the user can overrule it |
| `note: not settled` | the finding, marked «verifier could not settle — <why>» |

Each finding carries the verifier's `confidence` (the reviewer's when the verifier could not settle it).
Then dedupe across dimensions (same `file:line` and the same problem → one finding, under the
dimension with the higher stage and the higher confidence, the others named). The merged list goes to step 5 exactly like a
quick review's findings.
