---
name: user-documentation
model: sonnet
effort: medium
agents: [explorer, doc-flow]
description: >-
  Use to write or update the END-USER guide of a web application from the LIVE app: how to use a
  feature, step by step, with screenshots where every click is framed and numbered, and a video of
  the flow. Per feature or per change: the flows come from the user stories (PRD §4 / spec.md), one
  guide per story, written in the language of the app's UI. On a later change it updates only what
  changed — steps, screenshots and video, decided by a pixel and journal diff — never the rest.
  Clean-context doc-flow agents walk each flow with Playwright (playwright-cli); the skill builds
  the User Guide index. Triggers on "generate user documentation", "user guide for {feature}",
  "document the flow {X}", "update the user guide for {id}", "/ai-sdd:user-documentation",
  "згенеруй користувацьку документацію", "інструкція для користувача", "задокументуй флоу",
  "онови інструкцію". Output: <docs_root>/user-guide/ (or a named folder / Obsidian vault), one folder
  per feature → case → variant, each guide with its own screenshots and video.
triggers:
  - /ai-sdd:user-documentation
  - "generate user documentation"
  - "user guide for"
  - "document the flow"
  - "update the user guide"
  - "згенеруй користувацьку документацію"
  - "інструкція для користувача"
  - "задокументуй флоу"
  - "онови інструкцію"
stage: "util"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: user-documentation (live application → user guide)

Writes **user** (not developer) documentation from a running web application: a guide per user
story — what to do, where to click (framed and numbered on the screenshot), what happens — plus a
video of the flow, filed as `<feature>/<case>/<variant>/` with an index page at every level
([`./references/layout.md`](./references/layout.md)). A guide that already exists is **updated**: only
the steps, screenshots and video that changed are replaced ([`./references/update.md`](./references/update.md)).
A request for the same task with another condition («створи чек, вкажи дату») is a new **variant** of
that task: its own guide, which never overwrites the other variants.

| Source of truth for | File |
|---|---|
| style, language, step shape; what a guide shows; how the video and screenshots look | [`./references/style-guide.md`](./references/style-guide.md) |
| reproducibility, journal, CLI gotchas | [`./references/determinism.md`](./references/determinism.md) |
| folders, file names, paths, the manifest entry, which guide a request is | [`./references/layout.md`](./references/layout.md) |
| which flows exist | [`./references/flow-inventory.md`](./references/flow-inventory.md) |
| updating an existing guide | [`./references/update.md`](./references/update.md) |

The browser channel is **`playwright-cli`** (the plugin's canon, see `verify-ui`). Playwright MCP in
the pipeline is an anti-pattern.

**Who owns what:** this skill (the parent) owns the manifest, the gate, the auth bootstrap, the
index and coherence; each flow as a whole (browser, journal, screenshots, text) belongs to one
`ai-sdd:doc-flow` agent.

## User guide vs. the other browser outputs

| | `verify-ui` | `e2e` | **user-documentation** |
|---|---|---|---|
| For | the reviewer | CI | the person using the product |
| Organised by | AC | test scenario | user story — «how do I …» |
| Shows | pass/fail evidence | assertions | steps, where to click, what happens |

AC are not the structure of a guide: they include errors, limits and authorization checks a user
does not read as steps. AC are used only to check coverage — every user-visible behaviour of the
feature appears in some guide, as a step, a note or a Troubleshooting row.

## When to use

- After a change with a user interface passed review — `sync` offers it (its step 6), so the guide
  lands in the same MR as the code and is ready before the release.
- For an existing feature that has no guide yet (`--feature`, or name the flow in words).
- For the whole application at once (no scope given).
- NOT for developer docs (architecture/API — those are backbone stages), NOT for a backend-only
  change (no UI → nothing to show; say so and stop).

## Inputs

```
/ai-sdd:user-documentation [<what, in words> | <target-dir>] [--change <id>] [--feature <feature-id>]
                           [--flows a,b,c] [--target <dir>] [--no-video] [--base-url URL]
                           [--embed wikilink|markdown]
```

- **Scope** — one of:
  - `--change <id>` — the change's user stories (`docs/changes/<id>/PRD.md` §4) on the features in
    its `touches:`; guides of those features that exist are updated, missing ones are written.
  - `--feature <id>` — the user stories of one feature (`docs/system/…/<feature>/spec.md`).
  - **words** — «the flow of creating a category», «як додати чек»: find the feature whose spec.md
    user stories match (grep `docs/system/**/spec.md`); one match → `--feature` on that story;
    several → the closest one, the others listed in the report; none → one flow from the words alone,
    inventoried from the live app.
  - nothing — the whole application (the inventory in flow-inventory.md).
- **`--target`** (or a positional argument that is an existing folder) — where the guide goes.
  Default: `.claude/ai-sdd.local.md` `user_guide.dir`, else `<docs_root>/user-guide/` when the
  project has the ai-sdd docs layout ([`../_shared/docs-layout.md`](../_shared/docs-layout.md)),
  else ask.
- **Video** is on by default; `--no-video` or `user_guide.video: false` turns it off.
- **`--base-url`** — the app's address; default below (step 2).
- **`--embed`** — force the embed syntax; default auto (step 1).

Optional settings in `.claude/ai-sdd.local.md`:

```yaml
user_guide:
  dir: docs/user-guide       # where the guide lives
  base_url: http://localhost:8899   # the web app to walk
  language: auto             # auto = the language the app's UI shows; or uk, en, …
  device: iPhone 16 Pro Max  # a playwright device name (touch, mobile user agent), or desktop
  viewport: 440x956          # the page size; default 440x956 for a phone (the DevTools preset —
                             # the whole screen, no browser bars), 1280x800 for desktop
  video: true                # record a video per flow
  url: ""                    # where the guide is published for readers (release notes link here)
```

## Running with nobody to answer

The skill normally asks (auth strategy, the flow list, removing a flow). When `AskUserQuestion` is
not available — it runs inside a subagent, a headless `claude -p`, a CI job — it does **not** stop:
it takes the default named at each question, writes every default it took into the report under
«Assumed», and goes on. A default never deletes anything and never signs in with anything but a
test account from the project's own files.

## Gate (hard refuse)

1. `playwright-cli --version` fails → refuse with:
   `npm install -g @playwright/cli@latest && npx playwright install chromium`.
2. The app does not answer at the base URL (step 2) → bring it up the way the project documents
   (the `e2e.cmd_up` in `.claude/ai-sdd.local.md` for the backend, the matching `.claude/launch.json`
   configuration or the repo's README for the web client), recording what was already running per
   [`../_shared/local-stack.md`](../_shared/local-stack.md); still no answer → refuse: «start the
   application and retry». Never invent state.
3. The scope is a change or feature with no web UI (sad `target_surfaces` without a web slice —
   [`../_shared/surfaces.md`](../_shared/surfaces.md)) → stop: «nothing a user sees changed».

## Protocol

1. **Target and syntax.** Resolve the target (Inputs). Walk up from it: `.obsidian/` found → vault →
   `embed_syntax: wikilink` (paths from the vault root, layout.md §Embeds and links); otherwise
   `markdown`. `--embed` overrides. Read `<target>/.docgen/flows-manifest.json` when it exists — its
   flows are the guide as it stands, and every flow you walk again is an **update** (step 6).
   **Flat layout found** (`Flow - *.md` or `screencasts/` in the target, a manifest without
   `"layout": "tree"`) → migrate it first, as its own commit (layout.md §Migration, script
   `scripts/migrate-tree.py`); default without an answer: migrate with the proposed paths.
2. **Base URL, product, language, viewport.** Viewport: `user_guide.device` / `user_guide.viewport`,
   else the manifest's, else **a phone — iPhone 16 Pro Max at 440×956** (people use the app on a
   phone; the guide shows what they see). `device: desktop` → no device, 1280×800. An existing guide
   keeps its viewport: changing it is a new walk of every flow, said in the report. Base URL: `--base-url` → `user_guide.base_url` → the manifest's
   → the port of the web client's `.claude/launch.json` configuration → ask (default: the first
   `localhost` port that answers among those). Product name: `docs/system/README.md` / the project's
   README. Language: `user_guide.language`, else the language of the UI as the first snapshot shows it
   (the guide quotes the UI verbatim, so it is written in the same language). Then the gate.
3. **Auth bootstrap** (once per role, by the PARENT). The strategy: ask (no auth / login steps /
   a ready state file / a service token); default: the test account the project keeps for local runs
   — its e2e seed command or fixtures (`e2e/` setup, seeders, `*.example` config) — signed in through
   the app's own login page on the local host. Never a production host, never the user's real
   password. Sign in → `playwright-cli -s=dg-auth state-save <target>/.docgen/auth-<role>.json` →
   `-s=dg-auth close`. Agents only `state-load`; no agent signs in by itself. `.docgen/auth-*.json`
   holds a live session: add it to the target's `.gitignore` together with `.playwright-cli/`
   (create the lines if missing) — neither is ever committed.
4. **Flow inventory** → [`./references/flow-inventory.md`](./references/flow-inventory.md). With a
   change or feature scope: one flow per user story the reader performs in the UI (a story of a role
   that never sees the UI — a cron, another service — gets none); without: the app-wide inventory.
   Each flow is placed in the tree by [`./references/layout.md`](./references/layout.md) §Which guide
   a request is — case first among the existing ones, then the variant — and carries its `stories`,
   `doc_type` and `mutates`. Confirm the list (default: as proposed). **After that the list is frozen.**
5. **Manifest** `<target>/.docgen/flows-manifest.json` — existing entries are kept and updated, new
   ones appended. Top level:

   ```json
   {
     "product_name": "Example Shop",
     "layout": "tree",
     "base_url": "http://localhost:5173",
     "target_dir": "/abs/path/to/docs/user-guide",
     "embed_syntax": "markdown",
     "language": "uk",
     "viewport": { "device": "iPhone 16 Pro Max", "size": "440x956" },
     "video": true,
     "data_prefix": "Docgen:",
     "flows": [ … ]
   }
   ```

   Each entry exactly as [`./references/layout.md`](./references/layout.md) §The manifest entry —
   `slug` = `<feature>/<case>/<variant>`, and `out_file`, `screenshots_dir`, `video_file`, `journal`
   derived from it, never written another way. `mode` is `new` (no doc yet) or `update` (the doc and
   its journal exist). The `slug` of an existing guide never changes — it is its identity for the next
   update. Every path in the manifest is relative to the target (it is committed and read on other
   machines); the prompts to the agents get them absolutized.
6. **Fan out `ai-sdd:doc-flow`** (fallback: general-purpose with the same prompt). **Batch by
   `mutates`, not by count**: read-only flows in parallel, batches of ≤3; mutating ones strictly one
   after another, after the read-only ones (two mutators in one database spoil each other's
   screenshots). Each prompt inlines (clean context — the agent never sees this conversation):
   - worker preamble: «execute directly, do not spawn sub-agents, use tools directly, report results
     with absolute file paths»;
   - the return rule: end with the HANDOVER block, under ~4k tokens, no raw logs or page dumps
     ([`../_shared/agent-roster.md`](../_shared/agent-roster.md) §6–8); the parent reads it by
     §Reading a handover;
   - its manifest entry (absolute paths) + `base_url`, `embed_syntax`, `language`, `data_prefix`,
     `product_name`;
   - for a flow with a story: the story's text and the AC of that story (to know what to show — not
     to structure the doc, and not a list of error cases to try);
   - `errors: false` unless the user asked for error cases («with errors», «what if…», «включно з
     помилками»): by default a guide is the happy path only — no validation, duplicates or limits in
     the text, the screenshots or the video;
   - absolute paths: the style guide, layout.md, determinism, update.md (when `mode: update`), the template
     `${CLAUDE_PLUGIN_ROOT}/skills/user-documentation/templates/flow-doc.md`, the scripts folder
     `${CLAUDE_PLUGIN_ROOT}/skills/user-documentation/scripts/`, the auth state;
   - the title and `out_file` of every guide in the manifest — Related Flows link only to those, by
     the relative path from this guide's folder (layout.md §Embeds and links);
   - cwd hygiene: run playwright-cli from a temporary folder of its own (its `.playwright-cli/`
     artifacts land in the cwd and must not litter the target);
   - the short session name (`df-<n>`, determinism.md §5).

   The final line is `DOCFLOW_OK …` / `DOCFLOW_FAIL …`. On FAIL — **1 retry**; FAIL again →
   `status: failed` in the manifest, the run continues.
7. **Index pages** (parent), in the guide's language, per layout.md §The README pages: the case page
   `<feature>/<case>/README.md` ([`./templates/case-page.md`](./templates/case-page.md)) links every
   variant; the feature page `<feature>/README.md` ([`./templates/feature-page.md`](./templates/feature-page.md))
   links every case; the index `<target>/README.md` ([`./templates/user-guide-index.md`](./templates/user-guide-index.md))
   links every feature. A new page is written from the template; an existing one is updated in place —
   new lines added, removed ones taken out, the rest left as written.
8. **Video** (unless off), for every flow the agent reported with `video=re-record` (a new flow, or
   an update whose diff changed anything):
   ```bash
   "${CLAUDE_PLUGIN_ROOT}/skills/user-documentation/scripts/replay-screencast.sh" \
     "<target>/.docgen/journals/<slug>.jsonl" "<target>/<slug>/video.webm" \
     "<target>/.docgen/auth-<role>.json" "<base-url>" "<start-url>"
   ```
   with `VIEWPORT=<size>` and `DEVICE="<device>"` from the manifest (none for desktop) in its
   environment. What the video shows: each step's caption from the journal as a banner across the top
   of the app (the guide's language, the user's side — «Обираємо емодзі для категорії»), a mouse
   cursor that travels to each element and clicks, the same numbered frame as the screenshots, typed
   text. No chapter cards, no internal notes. Read the exit code before touching
   the doc:
   - **0** — every step replayed → the doc's video section (the style guide's «Screencast» heading in
     the doc's language) embeds its own `video.webm` right after the lead; on an update it is
     already there and now shows the new video. Pass every `OK with warnings:` item on to the user.
   - **3** / **1** — the script deleted the partial recording and left any earlier `video.webm`
     untouched: a new doc gets no video section; an updated doc keeps the earlier video — and since
     that video no longer matches the doc, say so in the report («video is outdated: <reason>»).
   A mutating flow carries cleanup steps (doc-flow): the replay runs them before recording, so the
   flow does not hit what the walk created, and after it, so it leaves nothing behind; a failed
   cleanup is reported as data left in the app.
9. **Mechanical gate**:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/user-documentation/scripts/validate-docs.py" \
     "<target>" --embed <mode> [--video]
   ```
   `--video` when at least one doc embeds a video. Red → targeted fixes by the parent → re-run until
   green.
10. **Coherence** (the parent; not `ai-sdd:critic` — its probes are wired for PRD/SAD): the product
    name is the same everywhere, roles and statuses are named alike, terms match the UI and the
    project glossary (`CONTEXT.md`). **Coverage**: every happy-path AC of the scope's stories is in
    some doc; error-case AC are covered only when errors were asked for. A missing one → a note in the
    report, not invented text.
11. **Handoff.** Close only the sessions this run opened (`-s=<name> close`, never `close-all`); stop
    what step 2 started (local-stack.md). Commit — ONLY the target's paths, never `.docgen/auth-*`:
    - in a change (`--change`, or run from `sync`): on the change's docs branch,
      `docs(<id>): user guide` with the `SDLC-Change: <id>` trailer; the per-flow update lines go
      into the change's MR description;
    - otherwise a git target → propose `docs: user guide — <flows>`; a vault → no commit.
    `.docgen/` (manifest + journals) is committed with the guide — the journals are the baseline of
    the next update and the source of every video. Finish with a **stage-handoff block** per
    [`../_shared/handoff.md`](../_shared/handoff.md), the utility variant: *What I did* — per flow:
    new / updated (what changed) / unchanged / failed; the paths; *Assumed* — every default taken
    without an answer; *Run next* — resume the backbone stage (`/ai-sdd:ship-feature <id>` after
    `sync`).

## Definition of Done

- Every flow of the frozen list has `DOCFLOW_OK` (≤1 retry) or an honest `failed` in the manifest and
  in the report — no silent skips.
- Every step that operates a control shows that control framed and numbered with the step's number.
- An update changed only what `diff-flow.py` named; unchanged steps kept their text and files.
- `validate-docs.py` is green on the target: the tree of layout.md, every page linking every child,
  every guide in the manifest.
- Every flow with a video has a video recorded from its current journal, or the report says why not.
- `.docgen/` holds the manifest and every walked flow's journal; no `auth-*.json` is committed.
- All `df-*`, `rp-*`, `dg-auth` sessions are closed; a stack the run started is stopped.

## Anti-patterns

- **Don't invent a path.** Every folder, file name and manifest path comes from layout.md; a guide
  outside `<feature>/<case>/<variant>/guide.md`, a Cyrillic or spaced folder name, a screenshot
  outside the guide's own `screenshots/` — the validator rejects them all.
- **Don't overwrite another variant.** A new condition on the same task is a new variant folder;
  only the same request (the same variant) updates an existing guide.
- **Don't invent UI.** No fact outside the journal/snapshot (the one exception, `doc_type: auth`, is
  in [`../../agents/doc-flow.md`](../../agents/doc-flow.md)).
- **Don't structure a guide by AC.** The reader thinks in tasks; AC only check coverage.
- **Don't document validation nobody asked for.** «How to create X» is the happy path; error cases
  only on request.
- **Don't regenerate a guide that exists** — update it (update.md); a regenerated guide rewrites
  every screenshot and buries the real change in the MR.
- **Don't run mutating flows in parallel** — the main source of non-deterministic screenshots.
- **Don't keep Playwright MCP in the loop** — the canon is the CLI.
- **Don't publish a screenshot wider than 780px** (a desktop capture is scaled to 780, a phone one
  is published as captured).
- **Don't use `> [!note]`** — the docs must render on GitHub/GitLab; only `> **Note:**`.
- **Don't mix embed syntaxes** — one mode per target, from the manifest.
- **Don't `close-all`/kill-all** — parallel agents share the machine.
- **Don't «fix» the application** — a bug found goes into the report/Troubleshooting, not the code.
- **Don't commit a saved sign-in** (`.docgen/auth-*.json`).
- **Don't change data behind the UI's back.** No SQL, no API calls, no artisan/seed commands to set
  a language, delete a record or prepare a state: whatever the guide shows is reached through the UI,
  and test data is removed through the UI (the flow's cleanup steps). A state the UI cannot reach is
  reported, not forced. The one exception is the documented sign-in of step 3.
- **Don't run playwright-cli from the target** — it drops `.playwright-cli/` files into the current
  folder; the validator fails on them.

## Templates / References / Scripts

- [`./templates/flow-doc.md`](./templates/flow-doc.md) — one guide (`guide.md`).
- [`./templates/user-guide-index.md`](./templates/user-guide-index.md), [`./templates/feature-page.md`](./templates/feature-page.md),
  [`./templates/case-page.md`](./templates/case-page.md) — the three `README.md` pages.
- [`./references/layout.md`](./references/layout.md), [`./references/style-guide.md`](./references/style-guide.md), [`./references/determinism.md`](./references/determinism.md),
  [`./references/flow-inventory.md`](./references/flow-inventory.md), [`./references/update.md`](./references/update.md).
- `scripts/shot.sh` — one screenshot, optionally with the numbered click frame (`mark.js`).
- `scripts/diff-flow.py` — what changed between the documented walk and a new one; `--apply`.
- `scripts/replay-screencast.sh` — the video from a journal, with the click frames.
- `scripts/validate-docs.py` — the mechanical gate (the tree, the pages, every guide).
- `scripts/migrate-tree.py` — moves a guide of the flat layout (plugin < 2.0) into the tree.
- Tests: `scripts/test-diff-flow.py`, `scripts/test-replay-screencast.sh`,
  `scripts/test-validate-docs.py`, `scripts/test-migrate-tree.py`.
- [`../verify-ui/SKILL.md`](../verify-ui/SKILL.md) — the same CLI canon, a different goal (a verdict).

## Example invocations

```
/ai-sdd:user-documentation задокументуй створення категорії
/ai-sdd:user-documentation --change 2026-12-20-feature-split-receipt
/ai-sdd:user-documentation --feature app/categories/manage --no-video
/ai-sdd:user-documentation "~/vault/Example-docs"            # the whole app, into a vault
```

Dispatching one flow (step 6):

```
Agent(subagent_type="ai-sdd:doc-flow", prompt="
  Execute directly, do not spawn sub-agents, use tools directly, report results with absolute
  file paths. End with the HANDOVER block, under ~4k tokens, no raw logs.
  Document ONE flow of 'Example Shop' (base_url http://localhost:5173, embed_syntax markdown,
  language uk, data_prefix 'Docgen:').
  Flow entry: {"slug":"categories/create-category/basic", "mode":"new", ... (the full entry,
  absolute paths)}.
  Story US-02: As a user I want to create my own category so that … AC: AC-03, AC-04 (text …).
  Read first: <abs>/references/style-guide.md, <abs>/references/layout.md, <abs>/references/determinism.md,
  template <abs>/templates/flow-doc.md. Scripts: <abs>/scripts/. Auth: state-load
  <abs>/.docgen/auth-user.json. Session: df-1. Other guides: «Створення чека вручну» —
  receipt-recognition/create-receipt-manually/basic/guide.md.
  End with the DOCFLOW_OK/DOCFLOW_FAIL sentinel line.")
```

## Stage handoff

> **user-documentation → (utility, ad-hoc; offered by `sync`).** At the end a stage-handoff block is
> printed per [`../_shared/handoff.md`](../_shared/handoff.md): *What I did* — per flow new /
> updated (what changed) / unchanged / failed, the index path, the commit; *Review* — the index, each
> changed doc, the validator report; *Run next* — resume the backbone stage. Then ask whether to
> resume it (the utility variant, handoff §Continue).
