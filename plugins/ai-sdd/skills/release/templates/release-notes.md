# Template — release-notes/X.Y.Z.md

For the people who use the product, not for the people who build it. Same items as the released
section of `CHANGELOG.md`, told differently: what they can do now, why it matters to them. Short —
a reader finishes it in a minute.

```md
# <Product> <X.Y.Z> — <today, YYYY-MM-DD>

<One or two sentences: the main thing this release gives the reader.>

## New

<A short paragraph or a few bullets per thing the reader can now do — what it is and where to find it.>

## Improved

<What works better or differently now, in the reader's terms.>

## Fixed

<What stopped going wrong, described by what the reader saw before.>

## Security

<Security items: what is safer now, never how the hole worked.>

## Action required

<Only when a released item is **Breaking:** — the exact action, one per item. Otherwise omit.>
```

Rules:

- The headings are exactly these English words — `New`, `Improved`, `Fixed`, `Security`, `Action required`
  — in this order, whatever language the notes are written in; only the text under them follows the
  changelog's language. A translated heading reads oddly («Краще», «Безпечніше») and differs from one
  release to the next.
- Leave out a part with nothing in it.
- `<Product>` — the name the project's docs give what this repo ships (`docs/system/services/<project>/`).
- No change ids, backlog ids, file names, class names, hashes, API paths (unless the reader is a
  developer of an API client — then name the endpoint and the change).
- **Link the guide.** When `.claude/ai-sdd.local.md` `user_guide.url` is set and a released item has
  a user guide (a flow in `<user_guide.dir>/.docgen/flows-manifest.json` whose `feature` the item's
  change touches), end that item with «How: <title>» linked to `<user_guide.url>/<out_file>` (the
  guide's path `<feature>/<case>/<variant>/guide.md`, ASCII, no encoding needed). No `url` → no link: the guide lives in a private repo the reader cannot
  open.
