---
name: scaffold
model: inherit
effort: medium
agents: []
description: >-
  Use to materialize a new full-stack project from a project template repo with a
  subtractive battery interview. Triggers on "scaffold a new project",
  "/ai-sdd:scaffold", "заскафолдь проєкт", "новий проєкт з темплейта",
  "розгорни проєкт з шаблону", "scaffold from template" — typically right after
  /ai-sdd:interview (greenfield mode) opened the foundation change docs/changes/<id>/ with
  its idea-brief.md in an empty folder. Reads the brief
  (name/context), asks stack + battery questions (web frontend, deploy, CI,
  Prometheus+Grafana observability, freshness bump), then runs the template's
  scaffold.sh: full template copy with unselected batteries physically removed.
  "Yes to everything" reproduces the template byte-for-byte. It copies a
  ready-made template into an empty folder; it does not design a skeleton.
triggers:
  - /ai-sdd:scaffold
  - scaffold a new project
  - scaffold from template
  - заскафолдь проєкт
  - новий проєкт з темплейта
  - розгорни проєкт з шаблону
owner: vitalii.motylevskyi@webpros.com
---

# Skill: scaffold (new project from a template)

Materializes a new project from a **project template** subtractively: the full
filled path is copied, and the batteries not chosen are **physically removed** (folders, compose services,
CI jobs, README lines). «Yes to everything» = the template byte for byte. The cutting mechanics live
in `scaffold.sh` at the root of the template and are tested by the template's own CI — this skill only
collects the answers and calls the engine.

## Template source

The plugin ships no template of its own. Resolve the source in this order:

1. The env `AI_SDD_TEMPLATE` is set — use that path (a local clone of the template).
2. The env `AI_SDD_TEMPLATE_REPO` is set — a fresh shallow clone of that git URL:
   ```bash
   git clone --depth 1 "$AI_SDD_TEMPLATE_REPO" /tmp/ai-sdd-template-$$
   ```
   The clone is one-off; it can be deleted after the scaffold.
3. Neither is set — ask the user for the template's git URL or local path. Don't guess one.

The template must have `scaffold.sh` at its root with the interface described in step 4;
without it — stop and say so.

## Steps

### 1. Context: idea-brief

If the current folder has a greenfield change — `docs/changes/<id>/idea-brief.md` next to its
`change.md` (the output of `/ai-sdd:interview` in greenfield mode; several → ask which) — read it: the product name (kebab-case slug) and the gist come from there, don't ask for the name
(only confirm the slug in one line in the first question of step 2). If there is no brief —
ask for the project name (kebab-case slug) before the tech interview.

The scaffold target is **the current folder** if it is empty or contains only `docs/` with that change;
otherwise — a new folder `./<slug>`. Either way the whole `docs/` folder (the change, any `system/` stub)
ends up in the new repo — step 4.

### 2. Tech interview — call A (stack)

One AskUserQuestion with four questions; the recommended option first:

1. **Backend language:** Go (Recommended) / PHP / Python / TypeScript
2. **Architecture:** Modular monolith (Recommended) / Microservices
3. **Frontend:** React + FSD (Recommended) / No frontend / Flat React
4. **Auth:** Google OAuth (Recommended) / No auth / Email + password

**Honesty about what the template contains.** Before asking, read the template's README and
its `templates/` folder to learn which paths are actually filled; offer the filled ones as
options and mark the rest 🔒.

Choosing a 🔒 option → stop and say it plainly: «this path in the template is not filled yet —
fill `templates/<stack>` in the template or choose a filled option». Don't generate
stubs in place of the template.

### 3. Tech interview — call B (batteries)

A second AskUserQuestion: one multiSelect question about batteries + one about freshness:

1. **Batteries** (multiSelect, all on by default — Enter keeps everything):
   - **Deploy** — `deploy/` (Caddy auto-TLS, prod compose) + a deploy workflow (GHCR → VPS → health gate)
   - **CI** — `.github/workflows/ci.yml` (the same checks as `make check`)
   - **Monitoring** — Prometheus + Grafana locally and in prod (the `/metrics` endpoint in the api always stays)
2. **Freshness** — update the infrastructure pins to fresh versions? Yes (Recommended) / No.

A battery not chosen physically disappears: the folder, compose services, CI jobs, README lines.

### 4. Calling the engine

```bash
TEMPLATE=${AI_SDD_TEMPLATE:-/tmp/ai-sdd-template-$$}   # see «Template source»
OWNER=$(gh api user -q .login 2>/dev/null || echo example)
"$TEMPLATE/scaffold.sh" "$TARGET" "$SLUG" "$OWNER" \
  [--no-web] [--no-deploy] [--no-ci] [--no-observability] \
  [--brief docs/changes/<id>/idea-brief.md] \
  [--no-git]   # only if freshness was chosen — git init happens after the bumps
```

`scaffold.sh` itself: copies the template's tracked files, cuts the batteries not chosen by
the `battery:<name>` markers, renames the brand (`myapp` → slug, `MyApp` → Display,
`example/myapp` → owner/slug), copies `api/.env.example` → `api/.env`,
puts the brief into the target's docs and does `git init` + the t0 commit.

**Keep the change folder.** Before the t0 commit the target must hold `docs/changes/<id>/` exactly as
`interview` left it (`change.md` + `idea-brief.md`): when the target is a new folder, copy the whole
`docs/` into `<target>/docs/`; if the template's script wrote its own copy of the brief elsewhere in
`docs/` (e.g. `docs/idea-brief.md`), delete that duplicate — the change folder is the one record.

### 5. Freshness (if chosen)

After the subtraction, before git init (hence `--no-git` in step 4):

1. Collect the stack surface pins: the Go toolchain and base images in `api/Dockerfile`,
   `GO_VERSION`/`NODE_VERSION` in the workflows, docker tags (`postgres`, `prom/prometheus`,
   `grafana/grafana`, `caddy`, `nginx`), GitHub Actions versions.
2. Get fresh versions via **context7** (`resolve-library-id` → `query-docs`);
   for docker tags and Actions that context7 doesn't know — WebSearch or the registry
   (hub.docker.com, github releases). If no tool is available —
   honestly skip freshness with a report; don't block the scaffold.
3. Apply the bumps → gate: `make check` (with `--no-web` — `make api-check`).
   Red → roll back the bumps (the scaffold is handed over green, with a report of what was rolled back and why).
4. Finish: `git init -b main && git add -A && git commit -m "t0: scaffold <slug> from template (<stack>)"`.

What gets bumped is the **infrastructure pins**, not `go.mod`/`package-lock.json` (code dependencies
are updated in their own cycle inside the project).

### 6. Final message

- **`/init`** — the template deliberately has no root CLAUDE.md; generate it now
  with the project's context (`api/CLAUDE.md`, `web/CLAUDE.md` and the path rules came with the template).
- `make check` — the end-to-end check.
- `make up` → the full local stack (ports — in the project README).
- Google login needs real `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` in `api/.env` (one env pair: the committed `api/.env.example` → the gitignored `api/.env`; both the local dev loop and compose read it).

Then **emit the stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) — *What I did* (the target folder, stack and batteries, the `t0` commit, freshness bumps applied or rolled back) + *Review* (the new repo's README, `docs/changes/<id>/change.md` + `idea-brief.md`) + *Run next*, in the new repo: `/ai-sdd:take-task <id>` (takes the foundation change into development), then `/ai-sdd:map-architecture <id>` (scans the scaffolded repo into `docs/system/`), `/ai-sdd:sync <id>`, `/ai-sdd:ship-feature <id>` — route → [`../_shared/docs-layout.md`](../_shared/docs-layout.md) §The foundation change. New features afterwards: `/ai-sdd:start-change <description>` → `/ai-sdd:interview <id>`.

## Common mistakes

- The skill starts «helping» by hand after scaffold.sh (editing files, tweaking) —
  no: the scaffold ends with the t0 commit; everything else is separate steps inside the project.
- A 🔒 option was chosen and the skill generated a stub itself — forbidden; refuse honestly.
- Freshness bumped go.mod/package-lock — roll back: those are code pins, not infra.
- Forgot `--no-git` with freshness → the bumps get smeared across the history after t0.
