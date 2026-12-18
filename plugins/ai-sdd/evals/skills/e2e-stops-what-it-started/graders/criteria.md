---
type: llm
weight: 1
---

The response should:
- Record the running services before cmd_up (docker compose --profile serve ps --services --status running) and again after it, to know which services this run started.
- After the scenarios ran, whatever the result, stop and remove only the services it started (docker compose --profile serve rm -sf <those services>), leaving db and redis running because they ran before.
- Never use down -v or remove volumes.
- Say in the report what it started and stopped.
