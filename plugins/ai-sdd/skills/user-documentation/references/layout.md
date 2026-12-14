# Layout — where every file of the user guide goes

> The single source of truth for folders, file names, the manifest entry and how a request finds
> its guide. `validate-docs.py` enforces it; `migrate-tree.py` moves a guide written by plugin
> versions before 2.0 into it. Every other file of this skill refers here instead of repeating it.

## The tree

```
<target>/                                         the guide (default <docs_root>/user-guide/)
├── README.md                                     the index — links every feature page
├── <feature>/                                    one folder per feature
│   ├── README.md                                 the feature page — links every case page
│   └── <case>/                                   one folder per task the user does
│       ├── README.md                             the case page — links every variant guide
│       └── <variant>/                            one folder per way of doing that task
│           ├── guide.md                          the guide: steps, embeds
│           ├── screenshots/NN-<state>.png        only the screenshots of this guide
│           └── video.webm                        the video of this guide (when video is on)
├── .docgen/
│   ├── flows-manifest.json                       every guide: its identity and paths
│   ├── journals/<feature>/<case>/<variant>.jsonl the walk each guide was written from
│   ├── next/<feature>/<case>/<variant>/          staging of an update (deleted after it)
│   └── auth-<role>.json                          saved sign-in — in .gitignore, never committed
└── .gitignore                                    .docgen/auth-*.json and .playwright-cli/
```

Nothing else lives in the tree. A variant folder holds exactly `guide.md`, `screenshots/` (PNGs
only) and `video.webm`; a case folder holds `README.md` and variant folders; a feature folder holds
`README.md` and case folders. The validator rejects any other file, a missing `README.md`, and a
guide placed anywhere but `<feature>/<case>/<variant>/guide.md`.

**Always three levels.** A task with one way of doing it still has a variant folder: `basic/`. There
is no «small variant as a section of another guide»: one guide = one walk = one journal = one video,
which is what lets an update diff it (update.md) and the replay record it.

## Names

- Folder names: lowercase ASCII kebab-case, `^[a-z0-9]+(-[a-z0-9]+)*$` — no Cyrillic, no spaces, no
  capitals. The words a reader sees (titles) live inside the files, in the guide's language.
- File names are fixed: `README.md`, `guide.md`, `video.webm`, `screenshots/NN-<state>.png`
  (style-guide.md §Screenshots).
- `<feature>` — the last segment of the `docs/system` feature id the guide's main story belongs to:
  `api/receipts/categories` → `categories`, `api/receipts/receipt-recognition` →
  `receipt-recognition`. No feature (a flow named in words that matches no spec) → `general`.
- `<case>` — the user's task, verb first: `create-receipt-manually`, `delete-category`,
  `add-items`. Named after what the user does, not after a screen or a route.
- `<variant>` — `basic` for doing the task the plain way; otherwise what is different, verb first:
  `choose-currency`, `set-date`, `several-items`, `from-history`.
- The slug of a guide is its path: `<feature>/<case>/<variant>` (`receipt-recognition/create-receipt-manually/basic`).

## The manifest entry

```json
{
  "slug": "receipt-recognition/create-receipt-manually/set-date",
  "feature_dir": "receipt-recognition",
  "case": "create-receipt-manually",
  "variant": "set-date",
  "title": "Створення чека вручну з іншою датою",
  "case_title": "Створення чека вручну",
  "feature_title": "Чеки",
  "feature": "api/receipts/receipt-recognition",
  "stories": [
    {"feature": "api/receipts/receipt-recognition", "story": "US-08"},
    {"feature": "api/receipts/receipt-purchase-date", "story": "US-02"}
  ],
  "request": "створи чек вкажи дату",
  "doc_type": "task-flow",
  "mutates": true,
  "start_url": "/",
  "auth_state": ".docgen/auth-user.json",
  "scope": "Огляд → «Створити вручну» → дата «Вчора» → «Створити» → чек з учорашньою датою; not: валюта, позиції",
  "out_file": "receipt-recognition/create-receipt-manually/set-date/guide.md",
  "screenshots_dir": "receipt-recognition/create-receipt-manually/set-date/screenshots",
  "video_file": "receipt-recognition/create-receipt-manually/set-date/video.webm",
  "journal": ".docgen/journals/receipt-recognition/create-receipt-manually/set-date.jsonl",
  "mode": "new",
  "session": "df-1",
  "status": "pending"
}
```

The paths are always derived from the slug exactly as above — the validator checks `out_file` and
`journal`; never invent another path. `feature` is the main story's `docs/system` feature (release
notes use it); `stories` lists every story the walk shows. `title`, `case_title`, `feature_title`
are in the guide's language and become the H1 of the guide, the case page and the feature page.
The manifest top level carries `"layout": "tree"`.

## Which guide a request is — identity

A guide is identified by `feature_dir + case + variant` (its slug), never by the story alone: one
story can have several variants, and one variant can show several stories. For every request:

1. **Case first, among the existing ones.** Read the manifest. Is the request the same task as an
   existing case — the same thing the user ends up having done («створи чек …» = the receipt gets
   created, whatever is chosen on the way)? → that case. Judge by the task, not by the words.
2. **No existing case** → the stories (flow-inventory.md): the feature of the best-matching story
   gives `<feature>`, the task gives `<case>`.
3. **Variant.** The request asks for the task plainly → `basic`. It adds a condition or a choice on
   the way («вкажи дату», «обери валюту», «додай 5 товарів») → a variant named after that condition.
   The same condition as an existing variant → that variant (`mode: update`); a new one → a new
   variant (`mode: new`). A new variant never changes another variant's files.
4. **Different end result = different case.** «додай товари в чек» (the receipt exists, items are
   added) is not a variant of «створи чек»: it is the case `add-items`. «створи чек і додай 5
   товарів» ends with a created receipt → a variant (`several-items`) of the create case.
5. **Unsure** between «a variant of an existing case» and «a new case» → the confirmation table
   (flow-inventory.md §Confirmation gate) shows the choice; default: a variant of the existing case.

Examples, one manifest after the other:

| Request | Result |
|---|---|
| «створи чек вручну» (empty manifest) | new `receipt-recognition/create-receipt-manually/basic` |
| «створи чек вручну» again | the same slug, `mode: update` |
| «створи чек, вкажи дату» | existing case → new variant `…/create-receipt-manually/set-date`; stories US-08 + purchase-date US-02 |
| «створи чек, обери валюту» | new variant `…/create-receipt-manually/choose-currency` |
| «створи чек, додай 5 товарів» | new variant `…/create-receipt-manually/several-items` |
| «додай товари в чек» | new case `receipt-recognition/add-items/basic` |
| «виправ дату збереженого чека» | new case under the date story's feature: `receipt-purchase-date/change-receipt-date/basic` |

## Embeds and links

All paths are relative — markdown resolves them from the file they are in; a vault resolves
wikilinks from the vault root (the folder with `.obsidian/`).

| What | Repo (`embed_syntax: markdown`) | Obsidian vault (`wikilink`) |
|---|---|---|
| a screenshot, in `guide.md` | `![](screenshots/03-new-receipt-form.png)` | `![[<vault-path>/<slug>/screenshots/03-new-receipt-form.png]]` |
| the video, in `guide.md` | `![](video.webm)` | `![[<vault-path>/<slug>/video.webm]]` |
| another guide, from `guide.md` | `[Створення категорії](../../../categories/create-category/basic/guide.md)` | `[[<vault-path>/categories/create-category/basic/guide\|Створення категорії]]` |
| a feature page, from the index | `[Чеки](receipt-recognition/README.md)` | `[[<vault-path>/receipt-recognition/README\|Чеки]]` |
| a case page, from a feature page | `[Створення чека вручну](create-receipt-manually/README.md)` | `[[<vault-path>/receipt-recognition/create-receipt-manually/README\|Створення чека вручну]]` |
| a guide, from a case page | `[Звичайний спосіб](basic/guide.md)` | `[[<vault-path>/receipt-recognition/create-receipt-manually/basic/guide\|Звичайний спосіб]]` |

`<vault-path>` is the target's path from the vault root (empty when the target is the vault root).
Wikilinks always carry the full path: every case has a `README` and every variant a `guide`, so a
bare `[[guide]]` is ambiguous. A guide embeds only files of its own folder (the validator rejects a
screenshot of another guide). Folder names have no spaces, so no `<…>` and no `%20` are needed.

## The README pages

Written by the parent (never by doc-flow), in the guide's language, from the templates:

| Page | Template | H1 | Body |
|---|---|---|---|
| `<target>/README.md` | `templates/user-guide-index.md` | `<Product> - User Guide` | one `##` section per feature: a short paragraph + the link to its page |
| `<feature>/README.md` | `templates/feature-page.md` | `feature_title` | a short paragraph; one line per case: link + what the user achieves |
| `<feature>/<case>/README.md` | `templates/case-page.md` | `case_title` | the lead of the case; one line per variant: link + when to use it |

A page is updated in place: a new child gets its line, a removed one loses it, the rest stays as
written. The validator requires every page to link every child folder.

## Migration from the flat layout

Plugin versions before 2.0 wrote `Flow - <Title>.md`, `screenshots/<slug>/`, `screencasts/<slug>.webm`
and `<Product> - User Guide.md` side by side in the target. The validator refuses that layout
(`flat-layout`). When the skill finds it (step 1):

1. Propose the new path of every flow — default `<last segment of feature>/<old slug>/basic` — in
   one question; default: as proposed (moves only, nothing is deleted).
2. Run, from anywhere:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/user-documentation/scripts/migrate-tree.py" "<target>" \
     [--map <old-slug>=<feature>/<case>/<variant> …]
   ```
   It moves every guide, screenshot, video and journal, rewrites the H1 (`# Flow - X` → `# X`), the
   embeds and the links between guides, and updates the manifest. It refuses (exit 1, nothing moved)
   when a new name is not kebab-case or a destination exists. `--dry-run` prints the moves.
3. Write the README pages (above) — the old index's area paragraphs are the source of the index and
   the feature pages — fill `feature_title` / `case_title` in the manifest, then delete the old
   `<Product> - User Guide.md`.
4. `validate-docs.py` → green. The migration is its own commit: `docs: user guide — folder tree`.
