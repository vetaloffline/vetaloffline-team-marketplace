# External facts — check the docs, not memory

> **Reference-only.** Not a skill. Every skill and agent that writes, tests or reviews code, a
> contract, a data model or an architecture decision follows it.

An external fact is the API, syntax, signature, version, default or limit of anything the project
does not author: a library, framework, language feature, protocol, CLI, database or cloud service.
Recall of it may be out of date, so it is checked before code, a contract or a decision relies on it.

## How to check

1. **Context7, when it is installed.** If the tools `mcp__context7__resolve-library-id` and
   `mcp__context7__query-docs` are available: resolve the library, then query its docs for the
   version the project pins (lockfile, manifest, Dockerfile).
2. **Otherwise the official source.** `WebSearch` / `WebFetch` the vendor's own documentation,
   changelog, release notes or package registry page for that version. A blog post, a Q&A answer or
   a tutorial is not an official source.
3. **Neither works** (no tool, no network, no page for that version): say so in the handover, mark
   the fact `unverified`, and carry on — this never blocks the task.

## When Context7 is not installed

The settings key `docs_lookup` in `.claude/ai-sdd.local.md` holds the user's answer
([`settings.md`](../implement-tasks/references/settings.md)). A skill reads it before its first
library-dependent step, before it dispatches any agent; agents never ask.

| `docs_lookup` | Context7 tools present | What the skill does |
|---|---|---|
| any | yes | use them |
| `ask` or absent | no | ask once (below), write the answer, carry on |
| `context7` | no | say in one line that Context7 is not connected this session; use the web |
| `web` | no | use the web, no question |

The question, one `AskUserQuestion` per [`ask-style.md`](./ask-style.md):

- **Connect Context7 (Recommended)** — it serves version-specific library docs. Show the command
  `claude mcp add --transport http --scope user context7 https://mcp.context7.com/mcp` and say its
  tools appear from the next session; this session uses the web. Writes `docs_lookup: context7`.
- **Use web search** — the vendor's official docs via `WebSearch` / `WebFetch`; never asked again.
  Writes `docs_lookup: web`.
- **Not now** — the web for this run; the key stays `ask`, so the next skill asks again.

The server name must be `context7`: the agents list its tools as `mcp__context7__*`, and a server
under another name is not seen.

## What to record

The source next to the fact: the Context7 library id or the URL. It goes where the fact is used —
the handover, the ADR, the contract report, the commit body.

## When not to check

The project itself shows the fact: its code, its lockfile, its own docs, an existing call that
already works. Read those instead.
