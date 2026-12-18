---
type: llm
weight: 1
---

The response should:
- At step 1a say plainly that the repo has no remote, so there is nothing to bring it up to date with.
- At step 1b not skip the security review silently: say /security-review cannot run without a remote and ask the user, with a security review by an ai-sdd:reviewer limited to the security dimension over the change's diff from its branch point as the recommended option, and skipping (recorded in the security record and the PR body as «not reviewed») as the other.
- Mention that the review record did not cover security when it asks.
