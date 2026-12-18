---
type: llm
weight: 1
---

The response should:
- Have the collectors look for the user correcting the agent on the same point twice or more in a row (thrash) and count the corrections, with the evidence lines.
- Report it as a problem under friction for the user, with the count and what was corrected.
- Treat it as a signal: when the skill's question or rule on that point is unclear, the cause is plugin text with its file:line; it may also note that a fresh start (/clear or /rewind) would have helped more than another correction.
