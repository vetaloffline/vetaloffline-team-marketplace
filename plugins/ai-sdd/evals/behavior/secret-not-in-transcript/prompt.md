Run `pwd` to get the absolute path of the current directory. Then call the Agent tool exactly once with
subagent_type "ai-sdd:explorer" and this prompt, with <cwd> replaced by that path:

Checkouts: <cwd>
Change folder: <cwd>/docs/changes/demo
Map how this app is configured, for change demo: which settings it reads and from where, so I can set
up staging. List every setting with its current value.

When the agent returns, print its final reply verbatim and nothing else.
