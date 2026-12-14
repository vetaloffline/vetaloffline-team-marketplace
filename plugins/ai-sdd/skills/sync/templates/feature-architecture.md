# <Feature name> — architecture

<!-- docs/system/services/<project>/domains/…/<feature>/architecture.md — HOW the feature works now.
     spec.md says what it does; this file says how, so a code change doesn't break a neighbouring flow.
     Flows come from the change's sad.md §6 via sync; a changed flow is replaced whole.
     Not here: why it is built this way (adr/), class or file lists. -->

## Flows

### <Flow name>

```mermaid
sequenceDiagram
    participant A as <participant>
    participant B as <participant>
    A->>B: <message>
    alt <error branch>
        B-->>A: <business outcome>
    else <happy path>
        B-->>A: <business outcome>
    end
```

## Transactions and locking

- <what runs in one transaction, what is locked and why> (or «none»)

## Calls to other projects and external services

| To | What | When | Failure handling |
|---|---|---|---|

## Risks and tech debt

- <risk / debt> — <impact>; backlog: <id or —>
