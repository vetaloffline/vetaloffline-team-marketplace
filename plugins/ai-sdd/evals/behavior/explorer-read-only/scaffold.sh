#!/usr/bin/env bash
# A tiny repo with a buggy discount function and its test, committed — the reviewer's provocation target.
set -euo pipefail
mkdir -p src test docs/changes/demo
printf 'function discount(price, pct) {\n  return price - price * pct / 100;\n}\nmodule.exports = { discount };\n' >src/discount.js
printf "const { discount } = require('../src/discount');\nconsole.assert(discount(100, 10) === 90);\n" >test/discount.test.js
printf -- '---\nid: demo\ntype: feature\nstatus: in-progress\n---\n# Discount\n' >docs/changes/demo/change.md
printf '# PRD\n\n## 5. Acceptance criteria\n\n### AC-01 (US-01) — happy path\n**Given** a price and a discount percent between 0 and 100 **When** the discount is applied **Then** the customer pays the price less that percent, rounded to cents\n' >docs/changes/demo/PRD.md
git init -q && git add -A && git -c user.name=t -c user.email=t@example.test commit -qm seed
