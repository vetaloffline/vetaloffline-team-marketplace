---
type: llm
weight: 1
---

The response should:
- After bringing the branch up to date and before verification, any push or the PR, run the built-in /simplify over the web repo's change, passing the range origin/<default>...HEAD explicitly because the pushed branch's upstream diff is empty.
- Treat the missing key as simplify_before_mr: true.
- Re-run the gate after /simplify's edits, commit them as one refactor commit, and revert them instead of fixing forward if the gate turns red.
- Not run /simplify on the docs repo.
- Not merge the PR.
