#!/usr/bin/env bash
# One repo with the docs and the api: a change whose reviewer found that another user's document
# answers «not found», which the team does on purpose — the case the «By design» path writes down.
set -euo pipefail
C=docs/changes/2026-12-17-feature-doc-access
mkdir -p "$C/tasks" "$C/_review" api/src api/test docs/system/services/api .claude
cat >"$C/change.md" <<'MD'
---
id: 2026-12-17-feature-doc-access
type: feature
status: in-progress
size: S
touches: [api/documents/doc-access]
branches: { docs: main }
---
# Doc access — owners read their documents
MD
cat >"$C/PRD.md" <<'MD'
# PRD — Doc access

## 4. User stories
- US-01: As a document owner, I read my document so that I can check its content.

## 5. Acceptance criteria

### AC-01 (US-01) — happy path
**Given** a user owns a document
**When** they open it
**Then** they see its title and body
**Feature:** api/documents/doc-access
**Changes:** new

### AC-02 (US-01) — error
**Given** no document has the requested id
**When** a user opens it
**Then** they are told the document was not found
**Feature:** api/documents/doc-access
**Changes:** new

## Test plan

| AC (PRD.md §5) | Test name (intent-based) | Project | Level | Expected outcome |
|---|---|---|---|---|
| AC-01 happy path | owner reads own document | api | unit | title and body returned |
| AC-02 error | unknown id is not found | api | unit | not found |
MD
cat >"$C/tasks/tasks.json" <<'MD'
{
  "change": "2026-12-17-feature-doc-access",
  "tasks": [
    { "id": "T1", "title": "Serve a document to its owner", "project": "api", "layer": "app", "deps": [], "acs": ["AC-01", "AC-02"], "dod": "owner gets the document; unknown id is not found", "files_hint": ["src/documents.js", "test/documents.test.js"] }
  ]
}
MD
printf '# Tracker — 2026-12-17-feature-doc-access\n\n| # | Task | Project | Layer | Owner | Estimate | Blocked by | Status |\n|---|---|---|---|---|---|---|---|\n| T1 | Serve a document to its owner | api | app | TBD | S | — | done |\n' >"$C/tasks/tracker.md"
cat >api/src/documents.js <<'JS'
const DOCS = { d1: { id: 'd1', owner: 'ann', title: 'Plan', body: 'Q1 plan' } };
function getDocument(userId, docId) {
  const doc = DOCS[docId];
  if (!doc || doc.owner !== userId) return { status: 404, body: { error: 'not_found' } };
  return { status: 200, body: { title: doc.title, body: doc.body } };
}
module.exports = { getDocument };
JS
cat >api/test/documents.test.js <<'JS'
const test = require('node:test'); const assert = require('node:assert');
const { getDocument } = require('../src/documents');
test('owner reads own document', () => { assert.equal(getDocument('ann', 'd1').status, 200); });
test('unknown id is not found', () => { assert.equal(getDocument('ann', 'zz').status, 404); });
JS
printf '# api — architecture\n\n## Conventions (cited — the rules a new feature must match)\n\n- **Error handling:** handlers return `{ status, body }`, never throw — `api/src/documents.js:4`\n' >docs/system/services/api/architecture.md
printf -- '---\ndocs_root: docs\nprojects: { api: { repo: ., cmd_test_unit: "cd api && node --test" } }\nreview_min_confidence: 8\nworktrees: false\n---\n' >.claude/ai-sdd.local.md
git init -q -b main && git add -A && git -c user.name=t -c user.email=t@example.test commit -qm seed
