---
name: bump-version
model: haiku
effort: low
agents: []
description: >-
  Use to find out which version a code repo should get next and why — before a release, or just to
  know. Run from the docs workspace root with the projects (a key of projects: or a repo path). The
  number comes from a script, not from the model: scripts/next-version.sh reads the Conventional
  Commits that reached the default branch since the newest release tag and applies Semantic
  Versioning 2.0.0 (type! or a BREAKING CHANGE footer → major, feat → minor, fix/perf → patch). The
  skill explains in plain words which commit moved which part, checks the number against what
  CHANGELOG.md [Unreleased] describes, and on your yes starts /ai-sdd:release with that number. It
  writes nothing itself: the version files and the tag change only in a release. Triggers on "what
  version is next", "bump the version", "/ai-sdd:bump-version <projects>", "яка наступна версія",
  "простав версію", "порахуй версію". Output: a short report per project.
triggers:
  - /ai-sdd:bump-version
  - "what version is next"
  - "bump the version"
  - "яка наступна версія"
  - "простав версію"
  - "порахуй версію"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: bump-version

The number is decided by a rule; the skill explains it. A model that counts commits itself sooner or
later disagrees with the rule — so it never does: it runs the script, reads its output and says what
it means.

It writes no file. Setting the number in `package.json` or `app.json` without a release would leave
the files and the tags telling different stories; [`release`](../release/SKILL.md) writes them in a
release branch, together with `CHANGELOG.md` and the tag after the merge.

## Arguments

```
/ai-sdd:bump-version <projects>
```

`<projects>` — as in [`changelog`](../changelog/SKILL.md): keys of `projects:`, repo paths, or `all`;
missing → ask (multi-select); the docs repo → refuse.

## The script

```
"${CLAUDE_PLUGIN_ROOT}/skills/bump-version/scripts/next-version.sh" <repo> <tag_prefix> origin/<default> [X.Y.Z <commit>]
```

The last two count from a release that is merged but not tagged yet, instead of the newest tag.

| Commit (subject, or a footer line) | Bump |
|---|---|
| `type!: …`, `type(scope)!: …`, a line starting `BREAKING CHANGE: ` or `BREAKING-CHANGE: ` | major |
| `feat: …`, `feat(scope): …` | minor |
| `fix: …`, `perf: …` | patch |
| anything else (`chore`, `docs`, `test`, `ci`, `refactor`, merges) | none |

The strongest kind in the range wins; in `0.y.z` a major bump moves `y`, the others move `z`. Only the
subject and lines that start with the breaking token count — a sentence mentioning «BREAKING CHANGE»
does not. Output: `tag=`, `current=`, `bump=`, `next=`, `reason=<sha12> <subject>` (absent when
`none`), `commits=`. Exit `2` = no release tag yet; `1` = a bad argument or git error. Tests:
`bash scripts/test-next-version.sh`.

## Protocol

1. **Settings** — `.claude/ai-sdd.local.md`: `projects` (`repo`, `tag_prefix`, default `v`). Resolve
   `<projects>`.
2. **Per repo** — `git -C <repo> fetch origin --tags`; `<default>` as in `changelog` §Where it runs;
   run the script with `origin/<default>`. Use its output verbatim — never adjust the number.
   - exit `2` → «no release yet: the first number is a choice, not a rule — `/ai-sdd:release` asks
     it (1.0.0 when people already use the product)». Next repo.
   - exit `1` → show the error; next repo.
   - a `## [X.Y.Z]` heading on `origin/<default>` newer than `tag=` (a release merged, not finished) →
     run the script again from that release: `… <repo> <tag_prefix> origin/<default> X.Y.Z <commit>`,
     `<commit>` = the commit that merged it (`release` finish step 1); use that output, and say so.
3. **Explain** — one or two sentences: «`1.4.0 → 1.5.0`, minor, because a new capability reached main:
   `feat(export): CSV export of receipts` (`3f2a…`)». `reason=` is the newest commit of the winning kind;
   when it is tooling (`feat(ci)`, `feat(worktrees)` — what `changelog` leaves out), name the newest
   commit of that kind that is not (`git -C <repo> log <tag>..origin/<default> --no-merges --format='%h %s'`),
   or say that only tooling gave this kind (step 4 then shows the difference). For `bump=none`: «no
   commit since `v1.4.0` changes the number — nothing to release by the rule».
4. **Check against `[Unreleased]`** — read `CHANGELOG.md` on `origin/<default>`, or on the open
   changelog branch when there is one (`changelog` step 1.2 — its items are not merged yet; say so); apply the table of
   `release` §Versions to `[Unreleased]`. Same number → say so. Different → show both, with the cause:
   - the script is higher because of commits `changelog` left out as tooling (`feat(worktrees)`, in
     the `left out` line) → the `[Unreleased]` number describes what users get; say the script counted
     tooling;
   - the script is higher because of a commit `[Unreleased]` does not describe yet → `[Unreleased]` is
     behind: «run `/ai-sdd:changelog <project>` first»;
   - `[Unreleased]` is higher (a `**Breaking:**` line written by hand for a change whose commits are not
     marked breaking) → the commits under-state it; the release should follow the changelog.
   No file or no `[Unreleased]` → say so and give only the script's number.
5. **Offer the release** — one `AskUserQuestion`: `Start the release as <X.Y.Z>` (the number step 4
   recommends) / `Not now`. Yes → invoke `ai-sdd:release` with `<project> --version <project>=<X.Y.Z>`.
   Several projects → one question listing each project's number.

No handoff block of its own when the release starts (the release prints one); otherwise a short report:
per project `tag`, `current → next`, the reason, the `[Unreleased]` check.

## Definition of Done

- Every number shown came from the script's `next=` (or, in step 4, from the `release` table over
  `[Unreleased]`), never from the model's own count.
- The reason names the deciding commit.
- No file, tag, branch or push was made.

## Anti-patterns

- **Counting commits by hand** — the script is the rule; this skill is the narration.
- **Writing the version files here** — the files, the changelog and the tag move together in `release`.
- **Hiding a disagreement** — when the commits and the changelog disagree, show both and why.
