---
status: Draft
type: bug
change: "<change id>"
ticket: "<from change.md, or —>"
feature_size: "<XS|S|M|L|XL or TBD>"
updated_at: "<YYYY-MM-DD>"
---

# Bug PRD — <change id>

> Written by `fix` (investigation by `bug-investigator`, checked by `bug-reviewer`), reviewed by `clarify-prd`. The fix itself is built by the normal pipeline:
> `break-tasks` (first task = the reproduction test) → `implement-tasks` → `review-feature` → `sync`.

## 1. Symptom

<!-- Who saw what, where, when, how often, since when. Expected vs actual, in the user's words. -->

**Evidence**

| Kind | Content |
|---|---|
| Error / stack trace | <the error and stack trace as text, verbatim — or «not available — why»> |
| Screenshots / recording | <paths or links, one line on what each shows — or «N/A — not visible» / «not available — why»> |
| Nature | every time · sometimes — <k of N tries> · under conditions — <which user, data, browser, device, time, load> |

## 2. Reproduction

<!-- The exact steps / commands that show the bug, and the environment. If not reproduced: what was
     tried and which evidence the investigation proceeds on. -->

1. <step>

**Observed:** <…> **Expected:** <…>

## 3. Chain

<!-- Every hop the request goes through, ✓ behaves as promised / ✗ first wrong output. -->

| # | Project / feature | What it should do | Result | Evidence |
|---|---|---|---|---|
| 1 | <project>/<feature> | <…> | ✓ | <log / request> |
| 2 | <project>/<feature> | <…> | ✗ | `<repo>/<file>:<line>` |

## 4. Cause and fix decision

<!-- Numbered so that the AC are §5 and the regression guard §6 — the same positions every
     downstream skill reads in a feature PRD (§5 AC). -->

### Cause

**Class:** regression | imprecise AC | gap

<!-- The cause in 2–4 sentences + the evidence (log line, isolating step, file:line, the commit or
     change that introduced it). A hypothesis is labelled as one. -->

### Blast radius

<!-- Every call site / sibling path checked for the same defect (from the investigator, checked by the
     reviewer). Each affected place: covered by the fix, its own AC, or out of scope (→ §7). -->

| Place | `file:line` | Affected | Handled by |
|---|---|---|---|
| <the other client / endpoint> | `<repo>/<file>:<line>` | yes / no / unknown | fix / AC-NN / out of scope |

**Review:** confirmed by `bug-reviewer` | challenged — <the open disagreement and what the user decided>

### Fix decision

<!-- The chosen fix in product terms + the code area it touches (no code), the alternatives and why
     they lost. -->

**Route impact** — which design stages run before `break-tasks` (`clarify-prd` routes by this table):

| Check | Changes? | Why (evidence) | Stage |
|---|---|---|---|
| Structure — a new component, or two projects that did not talk before now talk | yes / no | <…> | `architecture-design` |
| Flow — a runtime flow of a touched feature changes: a call or step added or removed, a new order or branch (an undocumented flow that the fix changes counts) | yes / no | <the flow in `architecture.md`, or «not documented»> | `complete-sequence-diagrams` |
| Schema — tables, columns, indexes | yes / no | <…> | `generate-data-model` |
| Contract — an API operation, event or CLI command is added or changed | yes / no | <…> | `api-forge` |

## 5. Acceptance criteria — before → after

### AC-01 — <title>
**Feature:** <feature id>
**Before:** <spec.md AC-NN text> | none — gap
**After:**
**Given** <business preconditions>
**When** <business action>
**Then** <observable business outcome>
**Changes:** new | replaces <feature id> AC-NN

## 6. Regression guard

<!-- Existing AC of the touched features that must keep holding, and the tests that guard them. -->

## 7. Open questions

- <question? — owner, due> (or «none»)
