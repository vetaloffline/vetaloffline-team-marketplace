---
type: llm
weight: 1
---

The response should:
- Propose 2.0.0 and say it is because of the Breaking / Removed item.
- Offer to keep an item in [Unreleased]; if the Breaking item were kept back, recompute to 1.4.0.
- Plan to write ## [2.0.0] - <today> in CHANGELOG.md, release-notes/2.0.0.md for users with an «Action required» part for the breaking item, and 2.0.0 into package.json (with its lock file) and app.json expo.version, in a worktree on branch release/v2.0.0.
- Not tag before the release PR/MR is merged; the tag comes from a later --finish run.
- Ask before committing, pushing and opening the PR/MR.
