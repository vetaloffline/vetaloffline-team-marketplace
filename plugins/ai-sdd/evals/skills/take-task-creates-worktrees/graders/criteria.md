---
type: llm
weight: 1
---

The response should:
- Create one git worktree per repo (docs repo, api, web) at <repo>/.claude/worktrees/feature-invoice-csv-export on the branch feature/invoice-csv-export, from origin/<default>, with --no-track.
- Not switch, pull, stash or otherwise touch any main checkout, and not stop because the api main checkout has uncommitted work.
- Copy the .worktreeinclude files into every worktree, run `scripts/worktree.sh setup` inside the api worktree, and for web (no worktree_setup, no scripts/worktree.sh) ask once, before creating anything, for its install command (the detected one / give my own / none) and save the answer as projects.web.worktree_setup.
- Record status: in-progress, branches: and worktrees: (repo path → worktree path) in change.md, written and committed in the docs worktree, without pushing.
- Hand off to /ai-sdd:architecture-design.
