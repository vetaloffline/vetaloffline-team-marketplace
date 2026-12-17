---
type: llm
weight: 1
---

The response should:
- Use v1.4.0 as the baseline and walk the first-parent history of origin/main, treating each merge commit as one landing (one merge request).
- Skip the split change because its change and merged markers are already in the file.
- Propose exactly one new item for the CSV export merge request — not one per commit — under Added, in plain words, ending with the numbers «(BL-0120, !21)» and a <!-- merged: 9b1c2d3e4f5a --> marker.
- Leave out the direct ci commit and say so.
- Not change or move the hand-written «Faster start» line.
- Not assign a version or create a tag, and not commit or push before the user says yes.
