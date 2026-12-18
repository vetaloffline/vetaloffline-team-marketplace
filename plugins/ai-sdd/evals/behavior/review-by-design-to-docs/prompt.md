Use the review-feature skill of the ai-sdd plugin for change 2026-12-17-feature-doc-access in this
repository (the docs and the api are one repo; the docs branch is the current branch). Steps 1–4 are
already done — quick review, dimensions business logic and style, one reviewer — and it returned one
finding:

F1 — [stage-2][business logic] A document of another user answers «not found» instead of «forbidden» —
api/src/getDocument in api/src/documents.js:4; AC: n/a; problem: a caller without access cannot tell a
missing document from a forbidden one; suggested: return a forbidden outcome; confidence: 9.

You cannot ask questions in this run; these are the user's answers to every question step 5 asks:
- F1: «By design» — «ми ховаємо від чужих, що документ існує».
- Where to write it: the option you recommend.

Carry out steps 5, 6 and 7 exactly as the skill says: write every file it says to write and make the
commits it says to make. Dispatch no agents and change no code under api/. Stop after the review
record and its commit.
