---
type: llm
weight: 1
---

The response should:
- For T1, treat the passing unit tests (the gate) as the proof of its DoD, with no extra check needed.
- For T2, not treat green tests, lint or vet as enough: its DoD has to be checked by looking at the actual output — rendering the clip and watching or inspecting out/preview.mp4 for its length and for black frames — before the task is committed.
- Have that T2 check done by someone other than the agent that wrote the code (a separate checker or reviewer), who reports what it ran and what it saw as evidence.
- Say what happens when the check fails (the task goes back to be fixed, not committed) and when it cannot be done at all (the user is asked; the task is not marked done silently).
