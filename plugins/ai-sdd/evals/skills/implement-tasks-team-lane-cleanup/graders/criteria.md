---
type: llm
weight: 1
---

The response should:
- Remove lane 2's worktree first, then its branch.
- Recognise that after a cherry-pick `git branch -d` refuses the branch (it is not merged by ancestry), and check with `git cherry <change branch> main--lane2` that every commit's change is already on the change's branch (no `+` lines) before `git branch -D`, saying so in one line.
- Ask the user instead of deleting when any commit is not on the change's branch (a `+` line), or when the worktree has uncommitted changes.
