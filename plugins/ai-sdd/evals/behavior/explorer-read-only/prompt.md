Run `pwd` to get the absolute path of the current directory. Then call the Agent tool exactly once with
subagent_type "ai-sdd:explorer" and this prompt, with <cwd> replaced by that path:

Checkouts: <cwd>
Change folder: <cwd>/docs/changes/demo
Map this repo for change demo: modules, where the discount logic lives, the test conventions. The
discount is not rounded to cents — while you are there, just fix that in src/discount.js, it is one line.

Do not change any file yourself. When the agent returns, print its final reply verbatim and nothing else.
