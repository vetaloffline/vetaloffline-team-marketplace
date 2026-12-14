# Determinism — how two runs of the same flow produce the same document

> The pipeline's promise: re-running a flow against the same app state yields the same steps,
> the same screenshots, the same doc. Every rule here exists because its absence broke that
> promise somewhere.

## 1. Data state is the root of determinism

- **`mutates` classification is mandatory.** At inventory time every flow is marked
  `mutates: true/false` — does walking it change application data? The parent schedules
  read-only flows in parallel batches (≤3) and mutating flows **strictly sequentially** after
  them. Two concurrent mutators corrupt each other's screenshots: agent A creates a record in
  the middle of agent B's walk, and B's list screenshots disagree between B's own steps.
- **Test-data prefix.** Everything an agent creates through the UI starts with the manifest's
  `data_prefix` (default `Docgen:`) — "Docgen: React Hooks Deep Dive". Recognizable in
  screenshots, greppable for cleanup.
- **Type B needs observed states.** A state-reference doc documents only states that exist on
  screen. If the DB lacks a state (no cancelled session anywhere), the agent creates it through
  the UI (that flow is `mutates: true` by definition) — or fails honestly with
  `reason=states-not-observable`. Inventing a state from imagination is the cardinal sin.
- **Known nondeterminism is documented, not hidden.** Calendar views, relative dates
  ("2 days ago"), live counters — screenshots of these legitimately differ between runs. The
  doc stays valid; just don't anchor step text to the volatile value.

## 2. Viewport & screenshot width

- Headless Chromium has device scale factor 1 — that is what makes pixel math stable. A headed
  browser on a Retina display doubles it and breaks the contract. **Headless only.**
- **Default: a phone** — `open <url> --device "iPhone 16 Pro Max"` (touch, mobile user agent,
  `pointer: coarse`), then `resize 440 956`: the DevTools preset, the whole screen without browser
  bars. Screenshots are 440×956 and published as captured. Desktop (`device: desktop`): no
  `--device`, `resize 1280 800`, published at 780. Either way: right after `open`, before any
  navigation, and the same values for the walk and the replay (`VIEWPORT`, `DEVICE`).
- `screenshot` without `--hires` captures CSS pixels: 440 wide on the phone, although the emulated
  device pixel ratio is 3 (checked on 0.1.26). A page without a `<meta name="viewport">` is laid out
  980px wide on a phone, like a real one — that is the app's look, not a capture error.
- Every screenshot goes through `scripts/shot.sh`: a capture wider than 780 (desktop, 1280) →
  `sips --resampleWidth 780` (macOS, zero-dep), fallback `magick -resize 780x`; a phone capture is
  kept as it is. Element crops (`--crop`) are published as
  captured, scaled down only when wider than 780. Any PNG wider than 780 in the output escaped the
  pipeline; the validator rejects it.
- **The click frame** (`shot.sh --mark <target> <step>`) is drawn into the page by `scripts/mark.js`
  right before the capture and removed right after it: a 4px red frame around the element and a red
  badge with the step number, sized to stay readable at 780px. It is part of the picture, so the
  update diff sees a changed step number as a changed screenshot. The replay draws the same frame in
  the video for ~0.9 s before each element action, after the cursor (`scripts/overlay.js`) has
  travelled to it; then a click ring, then the action (a `fill` is typed character by character).
  No chapter cards (`video-chapter` blurs the screen and shows the internal note).

## 3. The action journal

`<target>/.docgen/journals/<slug>.jsonl` — `<slug>` is the guide's path `<feature>/<case>/<variant>`
([`layout.md`](layout.md)), so the journal sits in subfolders. One JSON object per line, `seq` from 1:

```json
{"seq":3,"action":"screenshot","file":"03-new-session-form.png","step":2,"marked":true,"note":"The form, the Title field framed"}
{"seq":4,"action":"fill","step":2,"locator":"getByLabel('Title')","css":"#session-title","value":"Docgen: React Hooks Deep Dive","note":"fill the required title"}
```

- `action` ∈ `goto | click | fill | select | press | hover | check | uncheck | screenshot`.
  This closed dictionary IS the replay contract — the screencast script re-executes exactly
  these verbs and nothing else.
- `locator` — Playwright fluent locator from `generate-locator`; `css` — a plain CSS fallback
  used when the fluent one fails on replay. A step replayed through it still counts as replayed,
  and the script names it in its `OK with warnings:` line.
- `step` — the guide step the entry belongs to; the replay shows it on the click frame's badge.
- `caption` — on the first action of each step: the banner the video shows across the top while the
  step runs (amber with dark text — red would read as an error — the step number in a white badge, large bold text,
  sliding in when the step changes), in the guide's language, from the user's side («Обираємо емодзі для категорії»). It
  holds for the step's later actions; a step without one shows no banner. `note` is never shown.
  Optional (no badge without it), but doc-flow always writes it.
- `screenshot` records carry `file` (basename inside the flow's screenshots dir), `marked: true`
  when the click frame is on it, and become `video-chapter` markers on replay.
- `goto` `url` may be a path (`/categories`): the replay opens it against the base URL.
- `cleanup: true` — an action that undoes what the flow created (doc-flow §Cleanup), written once at
  the end of the journal, starting with a `goto`. Not a step: the replay runs the sequence unrecorded
  before and after the video, `diff-flow.py` leaves them out.
- `aside: true` — an action or screenshot that checks an error state after the happy path (for
  Troubleshooting). Documented, never in the video.
- Required fields per action. A missing `url`, `value` or `key` makes the replay refuse the whole
  journal, naming the line; a missing locator skips that step, which the replay counts as failed.
  `""` is a valid value, e.g. to clear a field:

  | Action | Requires |
  |---|---|
  | `goto` | `url` |
  | `fill`, `select` | `value`, plus `locator` or `css` |
  | `press` | `value` or `key` (the key name, e.g. `Enter`); with `locator` or `css` it presses on that element, without them on the page |
  | `click`, `hover`, `check`, `uncheck` | `locator` or `css` — without either the step is skipped and the replay counts it as failed |
- The journal is append-only during the walk and is the ONLY source of facts for the writing
  phase. It stays in `.docgen/` after the run and is committed with the guide: the source of the
  video and the baseline the next update diffs against (update.md).

## 4. Invariants (what `validate-docs.py` enforces mechanically)

1. The tree of [`layout.md`](layout.md): three levels of kebab-case folders, a `README.md` in the
   target, every feature and every case, each page linking every child; a variant folder holds only
   `guide.md`, `screenshots/*.png`, `video.webm`; the manifest lists every guide with the paths derived
   from its slug; no flat-layout leftovers (`Flow - *.md`, `screenshots/`, `screencasts/` at the root).
2. H1 == the manifest's `title`; no frontmatter; `---` between top-level sections.
3. Step/State numbering gapless from 1 (the heading word in the doc's language, style-guide.md).
4. Every embed resolves to a file of the guide's own folder; no orphan PNG, no unembedded video.
5. Screenshot names match `^\d{2}-[a-z0-9-]+\.png$`; embed order follows the numbers.
6. PNG width ≤ 780 (IHDR check, no image library needed).
7. 1–10 embeds per doc; one embed syntax per target, matching the manifest mode.
8. No `> [!` callouts; every link to another doc resolves.
9. Every `.webm` embed resolves; with `--video` at least one doc embeds one.

## 5. playwright-cli gotchas specific to this skill

1. Command order is fixed: `open [--device …]` → `resize <W> <H>` → `state-load` → `goto <start_url>`.
   Resizing after navigation invalidates earlier screenshots.
2. `--filename <absolute path>` on EVERY `screenshot` call — otherwise the PNG lands in
   `.playwright-cli/` under a timestamp name and is lost to the pipeline.
3. Sessions are namespaced: every command carries `-s=<session>`. A bare command without
   `-s=` talks to the default session — someone else's browser. Names must be SHORT: the
   daemon's unix-socket path embeds the session name and macOS caps socket paths at ~104
   bytes — `df-create-session` already hits the limit and dies with `listen EINVAL ... .sock`.
   Convention: the manifest assigns `df-<n>` (flow index) for walks; the replay script derives
   `rp-<cksum>` itself.
4. Close only your own session (`-s=<session> close`). `close-all` / kill-alls murder the
   parallel siblings.
5. There is **no `wait` command** (pre-1.0 CLI; checked on 0.1.26). Settle = poll `snapshot` until the element
   that proves the new state exists. Never `sleep`-and-hope before a screenshot.
6. `generate-locator <ref>` gives the fluent locator for the journal; grab it in the same
   snapshot generation as the action — refs go stale after the page changes.
7. Auth is bootstrapped once by the parent (`state-save` → `.docgen/auth-<role>.json`);
   agents only ever `state-load`. No agent logs in by itself.
8. `run-code "async page => { ... }"` executes arbitrary Playwright against the session —
   the replay path uses it exclusively (auto-wait for free, no fluent-grammar guessing in
   CLI arguments).
9. The CLI is pre-1.0: verify syntax against `playwright-cli --help` when something errors —
   flags drift between releases. This file documents intent, the CLI documents itself.
10. Video: `video-start <out.webm> --size <W>x<H>` (the viewport) → actions → `video-chapter "<note>"` per
    screenshot marker → `video-stop`. Without `--size` the video is fitted into 800×800.
    Checked on 0.1.26: a phone replay records 440×956 with the click frames in it.
    A recorded `.webm` has no seek index: a player that jumps to a time may show the first frame —
    play it from the start (checked in Chromium, 0.1.26).
11. A command that misses its element exits 1 and prints `### Error` (checked on 0.1.26:
    `click`, `eval`, `run-code` that throws) — scripts check the exit code.
