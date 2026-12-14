# Style guide — the reference flow-document dialect

> Codified from a reference user-documentation corpus (19 flow docs + index). This file is the
> single source of style truth for `doc-flow` agents and the index builder. When in doubt, the
> rule here wins over taste.

## File & document frame

- Where it lives: `<feature>/<case>/<variant>/guide.md`, next to its own `screenshots/` and
  `video.webm`; the index and the feature and case pages are `README.md` files
  ([`layout.md`](layout.md) — the one source for folders, names and paths).
- **H1 equals the manifest's `title`** (`# Створення чека вручну`), first line of the file — no
  `Flow - ` prefix.
- **No frontmatter.** These are user-facing docs, not vault records.
- Language: **the language of the app's UI** (the manifest's `language`) — the doc quotes the UI
  verbatim, so mixing an English text with Ukrainian buttons reads badly. Second person ("you" /
  «ви»), present tense ("A dialog opens", not "A dialog will be opened"). The examples below are in
  English; the shape is the same in any language.
- Lead paragraph directly under H1: one or two sentences, pattern
  `This guide explains how to <goal> in <Product>.` (uk: `Ця інструкція пояснює, як <мета> у
  <Продукт>.`) — plus the role restriction when one exists:
  `Only users with the **Mentor** role can create sessions.`
- Fixed words in the doc's language — the validator accepts these:

  | | en | uk |
  |---|---|---|
  | step heading | `## Step N: …` | `## Крок N: …` |
  | state heading | `### State N: …` | `### Стан N: …` |
  | video section | `## Screencast` | `## Відео` |
  | tail sections | Prerequisites, Troubleshooting, Permissions Summary, Status Reference, Error Handling, Related Flows, Notes | Що потрібно, Якщо щось не так, Права доступу, Статуси, Помилки, Пов'язані інструкції, Примітки |
  | callout | `> **Note:**` | `> **Примітка:**` |

  File and folder names are fixed and ASCII in every language (`guide.md`, `README.md`,
  kebab-case folders — layout.md §Names); the titles are in the doc's language.
- `---` horizontal rule between **every** pair of top-level (`##`) sections.

## Body — type A (`doc_type: task-flow`)

- Sections `## Step N: <Imperative Phrase>` — numbered from 1, no gaps
  (`## Step 2: Click "Create session"`).
- Each step: 1–2 short paragraphs. What to do, where the control is, what happens next.
- **One interactive control the user must operate = one step.** A dropdown/select with options
  gets its own step, an open-state screenshot (`06-type-dropdown-open.png`) and the options
  enumerated as bullets; the same for pickers and multi-field groups (Date + Time may share
  one step). Collapsing the whole form into a single "fill everything" step is the main way
  generated docs drift from the reference density.
- UI element names bold-quoted exactly as rendered: click **"Create session"**; field names
  bold without quotes when referred to generically (the **Title** field).
- Toasts and other transient UI text in italic quotes: _"Session created"_.
- URLs and paths in backticks: `/mentorship`, `https://meet.google.com/abc-defg-hij`.
- Field/option enumerations as bullet lists: `- **Title** (required) — The name of the session`.
- **Where to click is shown, not only told.** A step that operates a control has a screenshot taken
  just before the action, with that control framed in red and a red badge carrying the step number
  (`shot.sh --mark`). The text still names the control and where it is — the picture confirms it.
- The marked screenshot goes at the **end of the step** it illustrates; a result screenshot (the
  saved item, the toast) goes in the step whose action produced it, after the sentence describing
  the result. Optional caption: one italic line directly under the embed
  (`_The Mentorship sessions list showing status badges._`).
- Each step ends with what the reader sees happen — «a form opens», «the category appears at the
  top of the list» — so they know the click worked.

## Body — type B (`doc_type: state-reference`)

For flows whose value is "what states exist and what you see in each" (badge on/off, status
matrix), use condition-scoped H3 blocks instead of a strict step chain:

```md
### State 1: Member WITH Mentor Badge

When a user is a mentor, you will see:
- A **"Mentor"** badge next to their name
- A **"Remove Mentor"** button to the right
```

- `### State N: <Condition>` headings, numbered from 1, each with a bullet list of observable
  facts (button text / icon / what the action does) and its own screenshot.
- A type-B doc may still open with 1–2 `## Step N:` sections for navigation ("get to the
  Members list"), then the state blocks.

## Screenshots

- Location: `screenshots/NN-<state-name>.png` inside the guide's own folder (`<feature>/<case>/<variant>/`).
- Name pattern `^\d{2}-[a-z0-9-]+\.png$`; `NN` zero-padded, monotonically increasing in the
  order the doc embeds them. The part after `NN-` is the screenshot's identity across runs — an
  update matches screenshots by it (update.md), so the same state keeps the same name.
- The name describes the **state pictured**, never the action: `06-type-dropdown-open.png`,
  not `06-clicking-dropdown.png`.
- Two legitimate shapes: a full-viewport shot — **440px wide on a phone** (the default viewport,
  published as captured) or **780px** for a desktop guide (scaled from 1280) — or a tight element
  crop. Nothing wider than 780 ever ships.
- Budget: 1–10 screenshots per document; the corpus median is ~4. If a flow wants more than
  10, the flow is too big — split it.

## Embed syntax (target-dependent)

| Target | Embed | Link to another guide |
|--------|-------|----------|
| Repo `docs/` | `![](screenshots/01-x.png)` — relative to the guide | `[Створення категорії](../../../categories/create-category/basic/guide.md)` |
| Obsidian vault | `![[<vault-path>/<slug>/screenshots/01-x.png]]` — from the vault root | `[[<vault-path>/categories/create-category/basic/guide\|Створення категорії]]` |

The full table (pages, video, the vault path) is [`layout.md`](layout.md) §Embeds and links. One
document uses ONE syntax throughout; the mode comes from the flows manifest (`embed_syntax`), never
from per-case judgment. A guide embeds only files of its own folder.

## What a guide shows — and what it does not

- **The flow asked for, the happy path only.** «How to create a category» shows creating one: the
  steps a user takes when everything goes right. No validation, duplicates, empty fields or limits —
  in the text, the screenshots or the video — unless the user asked for error cases; then they go to
  the Troubleshooting / Error Handling sections only, never into a step, never into the video.
- **No extra steps.** Every step is a step of the flow. No detours to check something, no
  close-and-reopen, no recovery from a problem the walk ran into: the walk is redone from a clean
  start instead, so the journal, the screenshots and the video are one clean run.
- **Nothing unexplained on screen.** If something unexpected cannot be avoided, its step's caption
  says what is happening.
- **Test data only, and it is cleaned up.** Typed values start with `Docgen:`; the record the flow
  creates is deleted through the UI afterwards. Data that was already in the account may be visible
  but is never typed or used.
- **Device.** A phone by default — iPhone 16 Pro Max at 440×956 (the DevTools preset): screenshots
  and video show what a phone user sees. Desktop only when the project sets it.

## Video

- `## Screencast` (uk `## Відео`) directly after the lead, before Step 1: one embed of
  the guide's own `video.webm` and one line saying it shows the whole flow, with the same numbered
  frames as the screenshots. Added by the parent after the replay succeeded — never by hand.
- **What plays:** the journal's happy path from its start page, at the guide's viewport (440×956 on
  a phone). Error checks (`aside`) and cleanup are never recorded. The last screen is held ~1.5 s.
- **Caption banner, one per step** (`scripts/overlay.js`):

  | | |
  |---|---|
  | where | across the top of the app, full width; moves to the bottom only while the element acted on is under it |
  | colour | amber `#FFB020`, text `#1c1c1e` — never red: red reads as an error |
  | step number | a white circle, the number in `#1c1c1e`, before the text — the same number as the step heading and the click frame |
  | text | bold, 19px on a phone / 24px on desktop; slides in when the step changes and stays while the step runs |
  | wording | the guide's language only; what we do, from the user's side, one short sentence — «Обираємо емодзі для категорії», «Зберігаємо категорію»; no button labels in quotes, no technical words |

- **Cursor:** a white arrow travels to each element (~0.65 s), then the click frame flashes, a red
  ring marks the click, then the action. Typed text appears character by character.
- **Click frame:** the same red frame with the step number as on the screenshots (`scripts/mark.js`),
  ~0.9 s before each action.
- **Never:** chapter cards (`video-chapter` — they blur the screen and show internal notes), internal
  notes or English captions in a non-English guide, error states nobody asked for.

## Callouts

- `> **Note:** <text>` — plain blockquote with bold label. **Never** the Obsidian
  `> [!note]` form: these docs must render on GitHub and in any Markdown viewer.

## Tail sections (only the applicable ones — an empty table is a defect)

Order after the last step; each still separated by `---`:

| Section | Shape |
|---------|-------|
| `## Prerequisites` | bullet list of role/data preconditions (may open the doc instead when critical) |
| `## Troubleshooting` | table `\| Problem \| Solution \|` |
| `## Permissions Summary` | table: action rows × role columns, values Yes / No / qualified (`Yes (own)`) |
| `## Status Reference` | table: status / badge colour / meaning / allowed transitions |
| `## Error Handling` | table or bullets: error state → what the user sees → what to do |
| `## Related Flows` | bullet list of links to other flow docs |
| `## Notes` | short free-form bullets that fit nowhere else |

Every cell must come from an observed state or journal line. If nothing was observed for a
section — omit the section.

## The index and the pages (`README.md` at three levels)

- `<target>/README.md` — H1 `<Product> - User Guide`; optional `> Platform: <url>` /
  `> Last updated: YYYY-MM-DD` lines; numbered `## N. <feature_title>` sections, one short
  paragraph each and the link to the feature page. No screenshots.
- `<feature>/README.md` — H1 `feature_title`; a short paragraph; one line per case: link + what the
  user achieves.
- `<feature>/<case>/README.md` — H1 `case_title`; the task in a sentence; one line per variant:
  link + when to use it, `basic` first.
- A page that does not link one of its child folders is a validator error. Templates:
  `templates/user-guide-index.md`, `templates/feature-page.md`, `templates/case-page.md`.
