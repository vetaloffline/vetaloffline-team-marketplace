<!-- TEMPLATE for one guide: <feature>/<case>/<variant>/guide.md (references/layout.md). The
     doc-flow agent fills it and DELETES every HTML comment — the shipped doc contains no comments,
     no frontmatter, no unfilled <...>.
     Written in the manifest's `language`: headings, fixed words and tail section names per the
     style guide's table (uk: «Крок N», «Відео», «Якщо щось не так», …). English is shown here.
     Embed syntax below is shown as <embed:path>, the path relative to this guide's folder —
     write ![](path) (repo docs) or ![[<vault-path>/<slug>/path]] (vault) per the manifest's
     embed_syntax (layout.md §Embeds and links). -->

# <title>

This guide explains how to <goal> in <Product>. <!-- + role restriction when observed:
"Only users with the **Mentor** role can create sessions." -->

---

<!-- ══ VIDEO — added by the PARENT after a successful replay, never by doc-flow:

## Screencast

<embed:video.webm>
_The whole flow; the numbered frames match the steps below._

---
══ -->

<!-- ══ TYPE A (doc_type: task-flow) — repeat per step, numbered from 1, no gaps ══ -->

## Step 1: <Imperative Phrase>

<What to do and where the control is — 1–2 short paragraphs. Then what happens: what the reader
sees change. UI elements as **"Create session"**, toasts as _"Session created"_, URLs as
`/mentorship`.>

<embed:screenshots/01-<state-name>.png>
_<Optional caption, e.g. "The **"Create session"** button is framed — number 1.">_
<!-- The marked shot (frame + badge 1 on the control this step operates). A result shot, when the
     step produces one, follows the sentence describing the result. -->

---

## Step 2: <Imperative Phrase>

<...>

<!-- Field enumerations as bullets:
- **Title** (required) — The name of the session
- **Description** (optional) — What the session will cover -->

---

<!-- ══ TYPE B (doc_type: state-reference) — insert instead of (or after) the step chain:
     an optional navigation Step 1, then one block per observed condition. ══

### State 1: <Condition>

When <condition>, you will see:
- A **"<Badge/Button text>"** <element> next to <anchor>
- <What the action does>

<embed:screenshots/02-<state-name>.png>

-->

<!-- ══ TAIL SECTIONS — keep ONLY those with observed data, in this order, each after `---`.
     An empty or speculative table is a defect; delete unused blocks entirely. ══ -->

## Prerequisites

- <Role or data precondition observed during the walk>

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| <Observed failure state> | <What the user does about it> |

---

## Permissions Summary

| Action | <Role 1> | <Role 2> |
|--------|----------|----------|
| <Action> | Yes | No |

---

## Status Reference

| Status | Badge Color | Meaning |
|--------|-------------|---------|
| **<status>** | <colour/style> | <meaning> |

---

## Error Handling

| Error | What you see | What to do |
|-------|--------------|------------|
| <error> | <observed message> | <action> |

---

## Related Flows

- <link:Other guide's title> — <one line on when to go there>
<!-- repo: [Створення категорії](../../../categories/create-category/basic/guide.md) — relative to
     this guide; vault: [[<vault-path>/categories/create-category/basic/guide|Створення категорії]] -->

---

## Notes

> **Note:** <Short observed caveat. Plain blockquote — never `> [!note]`.>
