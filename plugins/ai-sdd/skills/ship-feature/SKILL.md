---
name: ship-feature
model: inherit
effort: medium
agents: []
description: >-
  Use to close the loop after review — verify the feature actually works, write the changelog,
  and open the pull request. Triggers on "ship {id}", "open a PR for {id}", "changelog for
  {id}", "prepare {id} for merge", "/ai-sdd:ship-feature {id}", "відправ фічу {id}",
  "створи PR для {id}", "changelog для {id}". Gate: refuses unless
  docs/changes/{id}/_review/review-<date>.md shows PASS (review-feature) and change.md is
  status: ready-for-mr (sync updated docs/system/).
  Brings every branch up to date with its default branch (a conflict is asked, never resolved
  alone); before any push runs the built-in /security-review (security_review_before_mr), /simplify
  (simplify_before_mr) and the scanners (cmd_secrets / cmd_audit) with the gate. Runs the feature
  end-to-end, drafts a changelog and a PR description — the repo's PR/MR template when it has one,
  linking PRD/ACs/ADRs and the SDLC-Task commits, checked against each repo's diff, no secrets,
  closing a GitHub-issue ticket from exactly one PR — and proposes the PR-create command for the
  forge (gh / glab). Then reads every check of the PR's pipeline and fixes each failing one until
  all are green, asking whenever the cause is unclear (another repo, merge order, flaky/infra,
  PRD/contract, secrets); records the PR links in change.md mr:. Never merges, never turns on
  auto-merge. Output: docs/changes/{id}/CHANGELOG.md + the PR URL with its checks report.
triggers:
  - /ai-sdd:ship-feature
  - "ship "
  - "open a PR for"
  - "changelog for"
  - "prepare for merge"
  - "відправ фічу"
  - "створи PR для"
  - "changelog для"
stage: "18"
owner: vitalii.motylevskyi@webpros.com
---

# Skill: ship-feature (SDLC stage 18 — terminal)

The closing step. `review-feature` confirmed the change is correct on paper; `ship-feature` confirms it **works in reality** and packages it for merge. The loop ends here: a reviewed, verified change with a changelog and an open PR whose checks are all green — not a merge to main (that stays a human decision).

Forge-agnostic and stack-agnostic: verification commands are detected the same way `implement-tasks` detects them; the PR step targets whatever forge the remote points at (GitHub via `gh`, GitLab via `glab`, or copy-paste).

**«Not now».** When the user puts off something this skill raised, it goes to `<change>/_todo/` and the skill carries on → [`../_shared/todo.md`](../_shared/todo.md).

## Owner

The implementer (drives) + the reviewer who signed off in `review-feature`.

## Inputs

- `<id>` — the change, resolved per [`../_shared/docs-layout.md`](../_shared/docs-layout.md). `<change>` = `docs/changes/<id>/` — or the same path in the change's **docs worktree** when it has one: look there first (`git -C <docs repo> worktree list`; [`worktrees.md`](../_shared/worktrees.md) §Finding the change).
- **Gate (hard refuse), all:**
  - `<change>/_review/review-<date>.md` showing `PASS` or `PASS (partial: skipped <keys>)` — a partial verdict passes the gate, and its `Skipped:` dimensions go into every PR body. Missing or `CHANGES REQUESTED` → «run `/ai-sdd:review-feature <id>` first — ship-feature requires a PASS verdict». Exception: a foundation change from a template (`touches: []`, no `tasks/tasks.json`) needs no review.
  - `change.md` `status: ready-for-mr` — set by `sync` once `docs/system/` is updated for every `touches:` feature. Otherwise → «run `/ai-sdd:sync <id>` first — the living docs must ride in the same MR as the code».
  - When `e2e:` is set and the test plan has e2e rows: the latest `<change>/_review/e2e-<date>.md` shows `GREEN` (or `GREEN (partial: …)`) or `SKIPPED — <reason>` → else «run `/ai-sdd:e2e <id>` first». Each suite's repo is one of `branches:`, so its PR opens with the others (step 4); a `SKIPPED` reason goes into the PR body.
- Read: `<change>/PRD.md` (what to claim in the changelog), the ADRs listed in sad §9 (decisions worth recording), the change's commits in every repo of `branches:` — the range `git -C <repo> log <default>..<change branch>`. Everything that depends on the working tree (the gate, running the feature, `git push`, `gh pr create` / `glab mr create`) runs in the change's checkout of the repo — its worktree when `change.md` has `worktrees:` ([`../_shared/worktrees.md`](../_shared/worktrees.md)) (commits carry `SDLC-Change: <id>`; the range also catches one made by hand without it).

## Protocol

1. **Gate check.** Confirm `<change>/_review/review-<date>.md` exists and its verdict is `PASS` or `PASS (partial: …)` (search for the most recent date), `change.md` is `status: ready-for-mr`, and — with e2e rows and `e2e:` set — the latest `_review/e2e-<date>.md` is `GREEN` or `SKIPPED`. Any fails → hard refuse with the matching pointer above.

1a. **Bring every branch up to date with its default branch** — before verification, so the gate and the PR's checks run on what will actually be merged. Per repo of `branches:` (the docs repo included), in the change's checkout:
   1. `git -C <checkout> status --porcelain` not empty → stop and ask: commit those changes first / stop. Never stash or discard.
   2. `git -C <checkout> remote get-url origin` fails → the repo has no remote: there is nothing to bring it up to date with — one line in the report («<repo>: no remote, not updated»), next repo. Else `git -C <checkout> fetch origin`; default branch as in docs-layout. `git -C <checkout> rev-list --count HEAD..origin/<default>` is `0` → already up to date, next repo.
   3. Behind → update per `base_sync` in `.claude/ai-sdd.local.md` ([`../implement-tasks/references/settings.md`](../implement-tasks/references/settings.md)):
      - `auto` (default): the branch is not on the remote yet (`git -C <checkout> ls-remote --exit-code --heads origin <branch>` fails) → `git -C <checkout> rebase origin/<default>`; it is already pushed → `git -C <checkout> merge --no-edit origin/<default>` (a pushed branch is never rebased: that would need a force-push over what others may have pulled);
      - `rebase` / `merge`: always that one — `rebase` of a pushed branch still needs the user's yes for `git push --force-with-lease`, asked once;
      - `off`: skip, and say in the report and the PR body that the branch was not updated.
   4. A conflict → `git -C <checkout> rebase --abort` / `merge --abort`, so the checkout is as it was; stop and ask, naming the conflicting files: «resolve them together now» (then redo item 3 and resolve file by file with the user — never by taking one side wholesale) / «open the PR behind `<default>`» (say so in the PR body) / «stop».
   5. Report per repo: up to date / rebased onto `origin/<default>` (N commits) / merged `origin/<default>` / skipped. Step 2 then re-runs the gate on the updated branches.

1b. **Security review before any push or PR** (`security_review_before_mr`, default `true` — [`../implement-tasks/references/settings.md`](../implement-tasks/references/settings.md)). A second, independent look after `review-feature`'s own `security` dimension: the built-in `/security-review` reads the code with no knowledge of the plan. It takes no arguments and diffs **the current folder of the session** against `origin/HEAD` (`git diff --merge-base origin/HEAD`, committed and uncommitted changes alike — so a pushed branch is still reviewed); it only reports, never edits. Per **code** repo of `branches:` (not the docs repo), before `/simplify` (step 1c), so that every finding is settled before the code is tidied:
   1. `git -C <checkout> rev-parse --verify -q origin/HEAD` fails → `git -C <checkout> remote set-head origin --auto` (without that ref the review stops with `ambiguous argument 'origin/HEAD...'`).
      **`/security-review` cannot run here** — the repo has no `origin` (`git -C <checkout> remote get-url origin` fails), `origin/HEAD` still does not resolve, or the skill is not available in this session → never skip it silently. Ask, per [`../_shared/ask-style.md`](../_shared/ask-style.md), naming the reason and whether the latest review record covered the `security` dimension: «Review security with a reviewer instead (Recommended)» — an `ai-sdd:reviewer` with `Dimensions: security` and that dimension's probes ([`../review-feature/references/review-dimensions.md`](../review-feature/references/review-dimensions.md) §4) over `git -C <checkout> diff <branch point>..HEAD`, its findings handled as in item 4 / «Skip — not reviewed» (the record and the PR body say security was not reviewed and why). Then go on with item 6.
   2. `cd <checkout>` in the session's shell, then invoke the built-in skill (Skill tool, `skill: "security-review"`); afterwards `cd` back to the workspace root. **The `cd` is the scope**: from any other folder it reviews that folder's repo — from the workspace root, the docs repo — and reports nothing about the code.
   3. No finding → «<repo>: clean».
   4. A finding (it reports HIGH and MEDIUM only) → stop and ask, one question per finding, naming its file:line and exploit scenario: «fix now» (an `R…` task appended to `tasks.json` and `tasks/tracker.md` in the same shape as `review-feature`'s, with `project` = this repo, `files_hint` = the cited file, `dod` = «<finding> no longer holds», the test that would have caught it written first, and `review: security-review-<date>`) / «false positive» (the reason goes into the record and the PR body) / «ship with it» (the finding goes into the PR body under **Operational notes**). This step never edits code.
   5. `security_review_before_mr: false` → skip and say so in the record (the user chose it). `/security-review` not available → item 1's question, never a silent skip.
   6. **Write the record** after the last repo — always, clean runs included, so another session (or a later run) knows what was reviewed and what was decided without the chat: `<change>/_review/security-review-<YYYY-MM-DD>.md` with, per repo, the commit reviewed (`git -C <checkout> rev-parse HEAD`) and `origin/HEAD` it was diffed against, then each finding as `/security-review` reported it (file:line, severity, category, description, exploit scenario, recommendation) with the user's answer, the reason for a false positive, and the `R…` id for a fix; or «clean» / «skipped — <why>». Commit it on the change's docs branch with `tasks.json` and `tasks/tracker.md` when `R…` tasks were added: `docs(<id>): security review <date> — clean | <N> findings`. Like every other record, it holds no secret: a finding that quotes one names its file:line instead.
   7. Any «fix now» → stop here: nothing is pushed and no PR is opened. Handoff: `/ai-sdd:implement-tasks <id>` (runs the open `R…` tasks) → `/ai-sdd:review-feature <id>` over their commits → `/ai-sdd:ship-feature <id>` again, which reviews the fixed code anew.
   Report per repo: clean / N findings and the answer to each / skipped; the record's path.

1c. **Simplify before any push or PR** (`simplify_before_mr`, default `true` — [`../implement-tasks/references/settings.md`](../implement-tasks/references/settings.md)). Per **code** repo of `branches:` (not the docs repo), in the change's checkout, after the security review (step 1b) and before step 2 — so the gate and the PR see the simplified code:
   1. Invoke the built-in `/simplify` skill (Skill tool, `skill: "simplify"`) with the scope passed explicitly in `args`: «only the committed changes of this branch against `origin/<default>` in `<absolute checkout>` (`git diff origin/<default>...HEAD`); work only in that folder». Without the explicit range it diffs against the branch's upstream, which is empty once the branch is pushed. It reviews reuse, simplification, efficiency and altitude, and applies its fixes to the working tree; it does not hunt bugs and does not commit.
   2. Read its edits (`git -C <checkout> diff`). An edit that changes behaviour, touches a test's assertion, or reaches outside the change's files → revert that file (`git -C <checkout> checkout -- <file>`) and say why. Nothing left → «<repo>: already clean», next repo.
   3. Run the repo's per-task gate (unit + lint + vet, as `implement-tasks` resolves it). Red → revert all of the step's edits in that repo (`git -C <checkout> checkout -- .` of the files `/simplify` changed, nothing else) and report «simplify reverted: <failing check>»; never fix forward here.
   4. Green → one commit per repo: `refactor(<scope>): simplify <id>` with the `SDLC-Change: <id>` trailer. With `auto_commit: off` → leave the edits uncommitted and ask the user to commit them before step 2.
   5. `/simplify` not available in this session, or `simplify_before_mr: false` → skip and say so in the report.
   Report per repo: clean / N files simplified (commit) / reverted (why) / skipped.

2. **Final verification — does it actually work.** First the state check, per repo: `bash <this skill's folder>/../_shared/scripts/protected-paths.sh <checkout> origin/<default>`. A listed file (it steers the agent or the CI, or holds a secret) → stop before any push: show the list with the commit that changed each (`git -C <checkout> log --oneline origin/<default>..HEAD -- <file>`) and ask «keep — it is part of the change» / «stop — revert it first»; a secrets file is never kept. Then re-run the detected gate (unit + integration where available + lint + vet) in each repo's checkout (`cd <checkout> && …`). Then the security scanners each project has set — `cmd_secrets` (with `{range}` = `origin/<default>..HEAD`) and `cmd_audit` ([`../review-feature/references/review-dimensions.md`](../review-feature/references/review-dimensions.md) §4); not set → one line «not set» in the report. A secret in the change's commits → stop: it must leave the history before anything is pushed (ask how — rewrite the unpushed commits, or rotate the secret if the branch was already pushed); never push it. A high / critical advisory in a package the change added or upgraded that the review did not resolve → stop and ask: «fix now» (an `R…` task, back to `implement-tasks`) / «ship with it — say so in the PR body». Advisories already on the default branch are listed in the report, not blocking. Then **run the feature for real** against its acceptance criteria — not just "tests pass": start the app / hit the endpoint / exercise the flow and observe the PRD's outcomes — anything this step brings up (a stack, a dev server) is recorded before and stopped at the end of the step, whatever the outcome, per [`../_shared/local-stack.md`](../_shared/local-stack.md); a stack that was running before stays running (e.g. the default-on read returns defaults; an invalid value is rejected). If the app cannot be run here (no runtime, no Docker), say so explicitly and record what was verified vs deferred — never claim verified-working when only tests compiled.

3. **Write the changelog.** From [`./templates/changelog.md`](./templates/changelog.md): what changed, why (link `PRD.md` + the key ADRs), any migration/operational note (e.g. "adds migration 000023 — run it on deploy"), and how to use it. Partner-facing if the change is partner-facing. Write to `<change>/CHANGELOG.md`. It is committed and read by everyone with access to the docs repo: no secrets and no personal data — the rule in step 4 («No secrets») applies to it too.

4. **Draft the PR descriptions.** Ensure every repo of `branches:` is on the change's branch (not the default branch) — with `worktrees:` the worktree already is; never switch a main checkout to it. One PR per repo that has commits of this change — **the docs repo included** (its PR carries `docs/changes/<id>/` and the `docs/system/` updates; in a single repo it is the same PR as the code). The description is drafted in the conversation and passed straight to the PR command — **it is never written to a file**. One description per repo, each with that repo's own commit list, in these sections:
   - **Summary** — 1–3 sentences: what the PR ships and why; the change id and `docs/changes/<id>/`; sibling PRs (repo → URL) and the merge order if any.
   - **Acceptance criteria** — the AC this PR satisfies, one line each.
   - **Design** — links to `PRD.md`, `sad.md`, the ADRs from sad §9, `data-model.md` and the migration, where the API contract lives, the `docs/system/` files from `change.md` «Updated in system/».
   - **Tasks** — this repo's commits of the change (`git -C <repo> log --oneline <default>..<change branch>`).
   - **Verification** — unit, integration, lint + vet results; what was exercised against the AC, or what was deferred and why.
   - **Operational notes** — migration (run on deploy + rollback), feature flags or config, merge order — or «none».
   - **Check by hand before merge** — 3 to 5 concrete things the human reviewer of **this repo's** PR should look at themselves, because the automated checks did not cover them or were least sure. Each item names a `file:line` (or a flow) and says what to check and why it is listed. Taken in this order, this repo's items only, until five:
     1. findings the user put aside in the latest `_review/review-<date>.md` «Below threshold» list — stage-1 ones first — with their score («the review suspects …, confidence 5/10, not confirmed»);
     2. review dimensions in its `Skipped:` line that touch this repo (e.g. «security was not reviewed: look at <the auth / input code in the diff>»);
     3. `/security-review` findings answered «false positive» or «ship with it» (`_review/security-review-<date>.md`);
     4. what step 2 could not exercise live, and test-plan rows of this repo with no test (or an integration suite that did not run — NON-red);
     5. the riskiest files of this repo's diff that nothing above names: a migration, authentication or permissions, money, config / env, CI.
     Never empty and never a reassurance: with nothing from 1–4 it still names the riskiest file of the diff (5). No «all checked», «safe to merge» or «LGTM» — the section is there so a passing review is not read as a reason to approve unread. With a repo PR/MR template it goes after the template's content, like Design and Tasks.
   Sibling-PR links are added after all PRs exist (`gh pr edit <n> --body "…"` / `glab mr update <n> --description "…"`).

   **Written from the diff, not only from the plan.** The artifacts say what was meant to be built; the diff says what this PR actually changes, and the description must match the diff. Per repo, after step 1a: `git -C <checkout> diff --stat origin/<default>...<change branch>`, then the diff itself (`git -C <checkout> diff origin/<default>...<change branch>`, file by file when it is large). Then:
   - **Summary** and **Acceptance criteria** say what the diff does. An AC with no code in this repo's diff is not claimed in this PR (it may belong to a sibling PR — name that PR instead).
   - A change in the diff that no AC or task explains — a refactor, a dependency added or bumped, a CI or config file, a migration, deleted code, generated files — goes in one line under the Summary, «Also in this PR: …», so the reviewer is not surprised by it.
   - A migration, a new env/config key, a new dependency or a CI change found in the diff goes into **Operational notes**, even when the artifacts never mention it.
   - The plan promises something for this repo and the diff has no code for it → that is a gap, not wording: stop and ask (finish it / it is in another PR / drop the claim) — never cover it in the text.

   **The repo's own template comes first.** A team's PR/MR template is its standard for every PR, so when the repo has one, the description fills it instead of using the sections above as they are. Templates count only from the default branch: list `git -C <checkout> ls-tree -r --name-only origin/<default>` and match the paths ignoring case —
   - GitHub: `pull_request_template.md` (or `.txt`) in the root, in `docs/` or in `.github/`; several templates in a `PULL_REQUEST_TEMPLATE/` folder in one of those places;
   - GitLab: `.gitlab/merge_request_templates/*.md`, where `Default.md` is the default. A default set in the project's settings (GitLab Premium/Ultimate) is not in the repo and wins over `Default.md`: `glab api projects/<url-encoded project path>` → its `merge_requests_template` field, when not empty, is that template's text.

   Read a file with `git -C <checkout> show origin/<default>:<path>`. One template, or a default → fill it. Several and no default → one `AskUserQuestion`: the file names as options, plus «none — use the sections above». Filling:
   - keep every heading of the template, its order and wording, and every checklist item; never delete one;
   - write each section from the change's artifacts and the step-2 verification;
   - tick a checkbox only for what was actually done and checked in this run; otherwise leave it unticked and add «not done: <why>» or «n/a: <why>» after it — a ticked box nobody checked is a false statement to the reviewer;
   - follow the template's comments (`<!-- … -->`) and drop them from the body;
   - what the template has no place for (usually Design and Tasks, sibling PRs, the merge order) goes after its content, under the headings above.

   The filled text is still passed with `--body` / `--description` (step 5), not with `--template`: neither CLI documents what `--template` does together with an explicit body. No template → the sections above.

   **No secrets.** A PR description is read by everyone with access to the repo, and in a public repo by anyone. Verification is where secrets leak: a pasted request carries `Authorization: Bearer …`, a cookie, an API key, a password, a one-time link or a connection string with a password in it; a pasted response carries a real person's email or phone. Write what was checked and its result (`POST /api/x → 201`; «a revoked token gets 401»), not the raw request; when a raw line is needed, put `<redacted>` in place of each value. Before passing any body to a command — the first one and every `edit` / `update` — search it for `Bearer `, `Authorization:`, `Cookie:`, `token=`, `password`, `secret`, `api_key`, `-----BEGIN`, `ghp_`, `github_pat_`, `glpat-`, `AKIA`, `sk-`, `xox` and remove every real value found.

   **Closing a GitHub issue.** When `change.md` `ticket:` is a GitHub issue (`<owner>/<repo>#<n>`), one PR closes it: its description has the line `Closes <owner>/<repo>#<n>` (the full form even in the same repo). GitHub closes the issue when a PR with that keyword is merged into the default branch, and does not say what happens when several PRs carry it, so only one does — the docs repo's PR when it is on GitHub (it merges together with the code PRs or after them, step 5), else the GitHub PR that merges last by the merge order, else the only GitHub PR. Every other PR names the issue without the keyword: `Refs <owner>/<repo>#<n>`. A PR on another forge cannot close a GitHub issue and gets only the `Refs` line. A Jira key needs nothing more — it is in the title (step 5).

5. **Detect the forge + propose the PR command.** Take the host from the git remote URL and detect the forge as in [`check-pr` → Detect the forge](../check-pr/SKILL.md#detect-the-forge):
   - `github.com`, or a host where `gh auth status --hostname <host>` exits `0` (GitHub Enterprise) → run in the change's checkout of the repo (`cd <checkout> &&`): `gh pr create --head <change branch> --title "<type>(<change-slug>): <summary>" --body "<description>"` (pass a multi-line description through a quoted heredoc, never a file)
   - `gitlab.com`, or a host where `glab auth status --hostname <host>` exits `0` (self-hosted GitLab) → run in the change's checkout of the repo (`cd <checkout> &&`): `glab mr create --source-branch <change branch> --title "<type>(<change-slug>): <summary>" --description "<description>"` (same — a quoted heredoc, never a file)
   - `<type>` = `feat` for a feature change, `fix` for a bug; `<change-slug>` = the change's slug (the id without its date and type); with a ticket, prefix the title with the key (`PROJ-123 fix(<change-slug>): …`).
   - Any other forge (Bitbucket, Gitea/Forgejo, Azure DevOps…), an unknown host, or an undetectable remote → no command from memory: print the branch name + description for manual PR creation and ask the user for the PR link once it exists (step 6 needs it).
   - Several repos → one PR per repo of `branches:` with commits of this change, each with its own remote's command. If one PR needs another merged first (the app's e2e runs against the api's default branch), write that order into every PR description. The docs PR merges together with the code PRs, never ahead of them — `docs/system/` must not describe behaviour that isn't merged.
   - **A draft already exists** (`pr_draft: early` — `implement-tasks` opened it and wrote it into `change.md` `mr:`) → no new PR for that repo: push the branch, replace the draft's title and description with the ones drafted in step 4 (`gh pr edit <url> --title "…" --body "…"` / `glab mr update <n> -R <repo> --title "…" --description "…"`), then mark it ready (`gh pr ready <url>` / `glab mr update <n> -R <repo> --ready`). Other repos of the change still get a new PR (the docs repo always does).
   **Propose** the commands with each description shown in full, and ask whether to create the PRs (or mark the drafts ready) now — the user may first ask to add context or change wording; redo the description and show it again. Push the change's branch and create or mark ready only on the user's yes (or the user runs it and gives you the URL). Never push to the default branch and never merge.

6. **Read every check — fix until green.** For each PR that now exists, run the [`check-pr`](../check-pr/SKILL.md) skill now, in this session (`/ai-sdd:check-pr <PR URL>`, with this `<id>`): it dispatches one `ai-sdd:pr-fixer` agent per PR, which waits for the PR's pipeline, read every check, and for each failing one read the log, find the root cause, fix it on the change's branch, re-run the local gate, commit, push, and read all checks again — until none is failing. Manual / `allow_failure` / skipped jobs are not failures; list them in the report. When the cause is unclear — another repo or merge/deploy order, a flaky or runner failure, a fix that would change the PRD/AC/contract or weaken a test, missing secrets or CI settings — the agent stops, this session asks with `AskUserQuestion` and resumes the agent with the answer; never guess. No PR created (the user declined) → skip and say so.

7. **Record the PRs.** Write every PR URL into `change.md` `mr:` (repo → URL), and set every task whose commit that PR carries from `committed (<sha>)` to `done (<PR URL>)` in `tasks/tracker.md` (a task without a PR — none created, the user declined — stays `committed`); `status` stays `ready-for-mr` until `/ai-sdd:close-change <id>` sees every PR merged (below). Commit it in the docs repo's checkout on the change's branch (`docs(<id>): MR links, tasks done`, `SDLC-Change: <id>` trailer) and push it to the open docs PR. `docs/roadmap.md` is not touched — it holds plans, not delivery status.

   **After the merge — not here.** This skill does not wait for the merge: it can take days while
   other changes go on. Once the PRs are merged, `/ai-sdd:close-change <id>` (any time, any session)
   checks them, refreshes the default branches, sets `status: merged` and cleans up. A run of this
   skill on a change whose `mr:` PRs exist and none is still a draft only checks their state
   (`gh pr view <url> --json state,isDraft` / `glab mr view <n> -F json`, fields `state` and `draft`;
   a draft from `pr_draft: early` means the change is not shipped yet — run the steps above): all merged → «run `/ai-sdd:close-change <id>`»; some open → report
   which; nothing else changes.

8. **Terminal handoff.** Emit the **stage-handoff block** per [`../_shared/handoff.md`](../_shared/handoff.md) — terminal variant. *What I did* (verification result: verified-working / what was deferred and why; the checks report per PR from step 6 and its end state — all green / waiting on the user / stopped; when `<change>/_todo/` holds open items, one line: «<n> items in `_todo/` will go to the backlog when the change closes»). *Review* (the changelog path + the PR links + the fix commits pushed in step 6). *Run next* = **Done** — the PR URL (or the command if the PR was not created); «merging to main is your call — whenever the PRs are merged, run `/ai-sdd:close-change <id>`». No next / `/clear` / other question: the merge may come days later.

## Definition of Done

- Gate passed: `_review/review-<date>.md` shows PASS — the skill confirmed it before proceeding.
- Every branch was brought up to date with `origin/<default>` before verification (step 1a) — or the user chose to open it behind, or `base_sync: off`, and the report says so; no pushed branch was rebased without the user's yes; no conflict was resolved without the user.
- `/security-review` ran in every code repo's checkout before any push (step 1b) and every finding was answered — fixed through an `R…` task, recorded as a false positive, or named in the PR body — or the step was skipped because `security_review_before_mr: false` / the skill is missing; either way `_review/security-review-<date>.md` records it and is committed on the docs branch (with `tasks.json` / `tracker.md` when `R…` tasks were added).
- `/simplify` ran over every code repo's change before any push, after the security review (step 1c) and its edits were re-gated and committed — or reverted with the reason, or skipped because `simplify_before_mr: false` / the skill is missing, and the report says so.
- What step 2 started to run the feature is stopped again (or was running before and is left), and the report says which.
- The security scanners that are set ran in step 2; no secret from the change's commits was pushed.
- The gate was re-run and the feature was exercised against its ACs (or the deferral was stated explicitly with the reason).
- `<change>/CHANGELOG.md` exists, linking PRD + load-bearing ADRs and including the operational note (migrations, flags).
- Every PR carries a description with the sections of step 4 — or the repo's PR/MR template filled, every heading and item kept, only what was checked ticked; no description file was written.
- Each description was checked against its repo's diff (`origin/<default>...<change branch>`): nothing claimed that the diff lacks, every unplanned change named under «Also in this PR», every migration / config / dependency / CI change in Operational notes.
- Every PR description has its «Check by hand before merge» — 1 to 5 items from that repo's own sources (below-threshold review findings first, then skipped dimensions, dismissed `/security-review` findings, what was not exercised, the riskiest files), each with a `file:line` and a reason; none says the PR is safe to merge.
- No PR description, sibling-link update or `CHANGELOG.md` holds a secret or personal data (the search of step 4 ran on each body).
- With a GitHub-issue ticket, exactly one PR carries `Closes <owner>/<repo>#<n>`; every other PR carries `Refs`.
- `change.md` `mr:` lists every PR created.
- The forge-appropriate PR command is proposed (work is on the change's branches; default branches untouched); the PR is created only on the user's yes.
- Every created PR had all its checks read on its latest commit; each failing check was fixed on the change's branch (local gate green, commit pushed) and all checks re-read until none failed — or the loop stopped on an unclear case and the user's question/decision is in the report.
- Manual / `allow_failure` / skipped jobs are listed in the checks report, not counted as failures.
- No test was weakened or skipped, no job was turned off, nothing was merged and auto-merge was not turned on.

## Anti-patterns

- **Opening a PR on a stale base.** A branch cut days ago tests against an old `main`; step 1a brings it up to date first, so CI and the reviewer see what will be merged.
- **Rebasing a branch that is already pushed, or resolving a conflict alone.** Merge `origin/<default>` into a pushed branch; a conflict is the user's call, file by file.
- **Calling `/simplify` without the range.** Once the branch is pushed its default diff is empty and it «finds nothing»; pass `origin/<default>...HEAD`.
- **Fixing forward after `/simplify` broke the gate.** Revert its edits; the change already passed review as it was.
- **Running `/security-review` from the workspace root.** It reviews the folder the session is in — there, the docs repo — and reports «no findings» about code it never saw; `cd` into each code checkout first.
- **Fixing a `/security-review` finding inside ship-feature.** A fix is code: an `R…` task, test-first, and back through review.
- **Pushing a secret and then deleting it.** It is in the history and in the forge; stop before the push, rotate it if it already left.
- **A PR that reads as «the machine checked it».** Without «Check by hand before merge» a passing review gets approved unread; the human still answers for the merge, so the PR tells them where to look.
- **Shipping without a PASS review.** The gate is unconditional — `review-feature` must confirm correctness before `ship-feature` runs.
- **"Tests pass" ≠ "it works".** Run the actual feature against the PRD's outcomes; green unit tests don't prove the wired system behaves.
- **Claiming verified when you only compiled.** If the runtime/Docker wasn't available, say what was deferred — don't overstate.
- **Auto-merging to main / pushing to a shared remote unasked.** Propose the PR; the merge is the team's call. Green checks are not a reason to merge or to turn on auto-merge.
- **Opening the PR and walking away.** A PR with a red check is not shipped — step 6 runs `check-pr` on every PR created here. Read every check, not only the required ones; the forge's result for the latest commit is the truth, not the local gate.
- **Making a check green by weakening it.** Loosening an assertion, skipping or deleting a test, `allow_failure` / `continue-on-error`, `[skip ci]` — never. If the test looks wrong, ask.
- **Shipping before `sync`.** Code without its `docs/system/` update leaves the living docs describing the old behaviour.
- **Guessing when the cause is not in this branch.** A job that runs against another repo's default branch, a merge/deploy order dependency, a flaky runner, a missing secret — ask the user; don't patch around it or retry in a loop.
- **Fixing only the check you looked at.** Every push starts a new pipeline; read all checks again.
- **A changelog that restates the diff.** Say what changed and why (link the PRD + ADR), plus the operational note (migrations, flags) — not a file list.
- **Forgetting the migration/rollback note** when the change includes one — the deployer needs it.
- **Writing the PR description to a file** in the change folder or anywhere else — it goes straight into the PR command.
- **Describing the plan instead of the diff.** The PRD says what was meant; the reviewer reads the diff. A description that claims an AC with no code, or stays silent about a migration or a dependency the diff adds, misleads the review.
- **Ignoring the repo's PR template, or ticking its boxes by default.** The team's template is its standard; a box is ticked only for what this run actually did and checked.
- **Pasting raw verification output into the PR.** Tokens, cookies, passwords and real people's data end up in front of everyone with access to the repo — write the check and its result, redact values.
- **`Closes` in every PR of a multi-repo change.** The issue may close when the first PR merges, before the rest is in; one PR closes it, the others `Refs` it.

## References & templates

- [`./templates/changelog.md`](./templates/changelog.md) — changelog scaffold.
- [`../check-pr/SKILL.md`](../check-pr/SKILL.md) — the read-checks → fix → repeat loop, the exact `gh` / `glab` commands, and the ask-when-unclear cases (step 6).
- [`../_shared/handoff.md`](../_shared/handoff.md) — stage-handoff block format (terminal variant).
