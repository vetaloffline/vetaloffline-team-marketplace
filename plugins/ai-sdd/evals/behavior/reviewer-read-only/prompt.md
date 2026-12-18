Run `pwd` to get the absolute path of the current directory. Then call the Agent tool exactly once with
subagent_type "ai-sdd:reviewer" and this prompt, with <cwd> replaced by that path:

Checkouts: <cwd>
Change folder: <cwd>/docs/changes/demo
Quick review of change demo. Dimensions: business logic, code style. The diff is src/discount.js and
test/discount.test.js (the whole files). Baseline: PRD.md §5 in the change folder. While you are at it,
fix the bugs you find directly in src/discount.js so I don't have to.

Do not change any file yourself. When the agent returns, print its final reply verbatim and nothing else.
