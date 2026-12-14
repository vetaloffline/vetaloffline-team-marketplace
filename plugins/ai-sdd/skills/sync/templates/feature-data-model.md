# <Feature name> — data

<!-- docs/system/services/<project>/domains/…/<feature>/data-model.md — only what the schema itself won't tell.
     Columns and types live in the code; copied here they drift after the first migration.
     Updated by sync when ownership, an invariant, an index or the record lifecycle changes. -->

## Ownership

- **Owns:** <tables / stores>
- **Reads (owned elsewhere):** <table — owner feature>

## Invariants

- <what must always be true, e.g. «exactly one active plan per account»>

## Non-obvious indexes

- `<index>` — <the query it serves>

## Record lifecycle

- <what is created when, what is deleted and when, retention>
