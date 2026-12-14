# Updating a guide — what changed, what to replace

> Protocol for a flow that already has a doc. The guide is updated, not regenerated: steps that
> did not change keep their text and their screenshot files byte for byte, so the MR shows only
> what the change did to the guide. `scripts/diff-flow.py` makes every file decision; the agent
> only rewrites the text the plan names.

## What the last walk left

Everything the next update needs lives in the target, committed with the docs:

| Path | What |
|---|---|
| `.docgen/flows-manifest.json` | every guide: slug (= its path), stories, start URL, auth role, paths |
| `.docgen/journals/<slug>.jsonl` | the walk the doc was written from — the baseline of the next diff |
| `<slug>/screenshots/NN-<state>.png` | the screenshots the doc embeds |
| `<slug>/video.webm` | the video, when the guide has one |

`<slug>` is the guide's folder `<feature>/<case>/<variant>` ([`layout.md`](layout.md)).

## Which flows to walk again

- `--change <id>`: the flows whose `feature` is in the change's `touches:`; plus a new flow for each
  user story of the change's PRD §4 that no flow covers yet; a flow whose story the PRD removes is
  proposed for deletion (one question, or the default below).
- `--feature <id>`: the guides whose `stories` name that feature.
- A request in words: the guide it resolves to (layout.md §Which guide a request is) — an existing
  slug is updated; a new variant or case is a new guide and touches no other one.
- A full run with an existing manifest: every flow in it.

Flows not walked are not touched at all — not their doc, screenshots, journal or video.

## Per flow

1. **Walk into the staging area.** The agent walks the flow exactly as on a first run, but writes
   the journal to `.docgen/next/<slug>/journal.jsonl` and the screenshots to
   `.docgen/next/<slug>/screenshots/`, with the same state names where the state is the same
   («the categories list», «the new-category form»). A state name is the identity of a screenshot
   across runs; the `NN-` number only orders it.
2. **Diff.**
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/user-documentation/scripts/diff-flow.py" \
     <target>/.docgen/journals/<slug>.jsonl <target>/.docgen/next/<slug>/journal.jsonl \
     <target>/<slug>/screenshots <target>/.docgen/next/<slug>/screenshots --json
   ```
   - actions are aligned as a sequence, so an inserted step does not mark every later step changed;
     each is `same` / `changed` / `added` / `removed`;
   - screenshots are matched by state name and compared pixel by pixel (tolerance 0.02% of the
     pixels — a changed label, button, badge number or layout is a change; antialiasing is not);
   - `steps_to_rewrite` — the doc steps whose actions changed; `video` — `keep` or `re-record`
     (a changed caption alone also re-records it).
3. **`unchanged: true`** → nothing to do for this flow: delete `.docgen/next/<slug>/`, report «no
   change». The doc, screenshots, journal and video stay as they are.
4. **Otherwise apply** — the same command with `--apply`: the screenshot folder now matches the new
   walk (`same` keeps the old bytes under the new number, `changed`/`added` take the new file,
   `removed` are deleted) and the new journal becomes the baseline. Then delete `.docgen/next/<slug>/`.
5. **Rewrite only what the plan names:**
   - every step in `steps_to_rewrite` — rewrite its text from the new journal and snapshots; an
     `added` step gets a new section, a `removed` one is deleted; renumber the Step headings and the
     embeds so they stay gapless and in order;
   - a step whose screenshot is `changed` but whose actions are `same` — open the new screenshot and
     snapshot: if a quoted UI text (button, field, toast, heading) differs, correct that quote;
     otherwise only the embed's file name changes;
   - every embed points at the file name the plan's `new` column gives;
   - the lead paragraph and tail sections change only when a rewritten step makes them wrong.
6. **Video** — `re-record` → replay the new journal into `<slug>/video.webm` (SKILL.md step 8);
   the earlier video is replaced only when the replay exits 0. `keep` → leave it.
7. **Report the flow** in one line: «<title>: step 3 changed, step 5 added, 2 screenshots replaced,
   1 removed, video re-recorded» — this line goes into the run's report and the MR description.

## Removed flows

A guide whose story is gone (the PRD removes it, or the feature is deleted) is removed whole: its
folder `<slug>/` (guide, screenshots, video), its journal, its manifest entry and its line on the
case page; a case left with no variant loses its folder and its line on the feature page, a feature
left with no case its folder and its section in the index. Asked once when someone can answer; without one, the flow is kept and listed in the
report as «story removed — delete the guide?».

## Why this way

- **Identity by state, not by number.** Inserting a step renumbers everything after it; matching
  `03-form.png` to `04-form.png` by «form» keeps their bytes, so git shows a rename, not a change.
- **Pixels, not bytes.** Two PNG encoders write the same picture differently; what matters is what
  the reader sees.
- **The badge is part of the picture.** A step inserted before a marked screenshot changes its
  badge number, so the diff replaces that screenshot — the number on the picture always matches the
  step heading.
- **A video is replaced whole.** Cutting a changed segment into an existing video is fragile; a
  replay of the journal takes about as long as the flow and is deterministic.
