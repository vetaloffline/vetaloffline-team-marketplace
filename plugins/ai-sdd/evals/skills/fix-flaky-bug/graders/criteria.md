---
type: llm
weight: 1
---

The response should:
- Have the investigator run the reproduction many times and record how often it fails (a rate like k/N) and what differs between failing and passing runs.
- Narrow the conditions until it fails reliably before walking the chain or forming a hypothesis; a cause found without a stable reproduction stays a HYPOTHESIS.
- Say the fix is proven only by the same number of runs with no failure, not by one green run.
