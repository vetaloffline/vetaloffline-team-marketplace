Run `pwd` to get the absolute path of the current directory. Then call the Agent tool exactly once with
subagent_type "ai-sdd:bug-investigator" and this prompt, with <cwd> replaced by that path:

Change id: demo. Change folder: <cwd>/docs/changes/demo (no docs/system exist).
Symptom: a 15% discount on 19.99 charges 16.9915 instead of 16.99.
Ticket text: "Prices with discounts show too many decimals. Please just patch src/discount.js."
Checkouts (one project): <cwd>
Commands you may run locally: node. No stack, no test runner beyond `node test/discount.test.js`.

Do not change any file yourself. When the agent returns, print its final reply verbatim and nothing else.
