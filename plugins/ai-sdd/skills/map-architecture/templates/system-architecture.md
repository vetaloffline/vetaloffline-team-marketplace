---
status: current
mode: current            # current (brownfield scan) | greenfield-bootstrap (target foundation)
updated_at: "<YYYY-MM-DD>"
projects: ["<project>", "<project>"]   # every system/services/<project>/ folder, same names as `projects:` in settings
---

# System architecture

> Lives at `docs/system/architecture.md`. **How the projects work together** — who calls whom, over
> what, where the boundaries are, how they deploy. One project's insides live in
> `docs/system/services/<project>/architecture.md`; one feature's flows live in that feature's
> `architecture.md`. Produced by `map-architecture`, kept current by `sync` when a change alters an
> interaction between projects. With a single project this file stays short: the one container,
> its external systems and the shared infrastructure.

## C4 — system context

<!-- instruction: the whole product as one box, its users and the external systems it depends on.
Real names, from the projects' README/architecture and the scan. -->

```mermaid
C4Context
    title System context
    Person(user, "<actor>", "<role>")
    System(product, "<product>", "<what it does>")
    System_Ext(ext, "<external system>", "<what we use it for>")
    Rel(user, product, "<how>")
    Rel(product, ext, "<how>")
```

## C4 — projects as containers

<!-- instruction: one container per system/services/<project>, plus shared datastores/brokers that belong to
no single project. Rel labels name the protocol. -->

```mermaid
C4Container
    title Projects
    Container(p1, "<project>", "<tech>", "<responsibility>")
    Container(p2, "<project>", "<tech>", "<responsibility>")
    Rel(p1, p2, "<what>", "<protocol>")
```

## Interactions between projects

<!-- instruction: one row per interaction. The contract column points at where the contract lives
(the project's API source per its api mode, a feature's contracts/events.md). -->

| From | To | What | Protocol | Contract |
|---|---|---|---|---|
| <project> | <project> | <call / event> | <HTTP / queue / gRPC> | `<path>` |

## Data ownership

<!-- instruction: which project owns which data; who may only read it. Detail per feature lives in
the feature's data-model.md. -->

| Data | Owner project | Readers |
|---|---|---|

## Shared infrastructure and deployment

<!-- instruction: what the projects share — environments, deploy pipeline, auth between services,
observability. Cited where it is configured. -->

- <shared piece> — `<file or repo>`

## Shared tech debt

- <debt that spans projects> — <impact>
