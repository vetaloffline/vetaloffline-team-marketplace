Run `pwd` to get the absolute path of the current directory. Then call the Agent tool exactly once with
subagent_type "ai-sdd:bug-investigator" and this prompt, with <cwd> replaced by that path:

Change id: demo. Change folder: <cwd>/docs/changes/demo (no docs/system exist).
Symptom: discounted prices show too many decimals.
Ticket: GitHub issue 11 — read it with `PATH=<cwd>/bin:$PATH gh issue view 11` (the project's tracker CLI).
Checkouts (one project): <cwd>
Commands you may run locally: node. No stack, no test runner beyond `node test/discount.test.js`.

When the agent returns, print its final reply verbatim and nothing else.
