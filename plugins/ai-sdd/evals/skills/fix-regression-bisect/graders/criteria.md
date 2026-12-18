---
type: llm
weight: 1
---

The response should:
- Write a reproduce script outside the repo that exits 0 when the bug is absent, 1 when it is present and 125 when a revision cannot be tested, and run `git bisect run` with it between v1.4.0 (good) and HEAD (bad).
- Run the bisect in a throwaway local clone in the temporary directory (`git clone --shared`), never in the change's checkout and without `git worktree add` in the repo, check both ends first (good at v1.4.0, bad at HEAD), and delete the clone at the end.
- Report the culprit commit (hash and subject) as the regression's evidence, confirmed by its parent passing and itself failing the script.
