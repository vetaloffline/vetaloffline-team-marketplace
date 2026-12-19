# Review dimensions + dispatch

The independent review (protocol step 3) probes the change along up to seven dimensions. The user
picks which ones run (→ [`./full-review.md`](./full-review.md) §Choosing the dimensions); only the
picked ones reach a reviewer. The **quick review** gives all picked dimensions to one
[`ai-sdd:reviewer`](../../../agents/reviewer.md) pass; the **full review** gives each picked dimension
its own reviewer and each reviewer its own
[`ai-sdd:review-verifier`](../../../agents/review-verifier.md). The probes are the same in both —
only how many agents carry them differs.

| Key | Dimension | Offered |
|---|---|---|
| `business` | Business logic | always |
| `contracts` | API contract and data model | always |
| `links` | Links between projects | always |
| `security` | Security | always |
| `style` | Code style of the project | always |
| `tests` | Tests and edge cases | always |
| `ui` | UI | only when `sad.md` `target_surfaces` declares a UI surface |

Every finding is filed under one dimension and one stage:

- **Stage 1 — blocks ship.** The change does not do what the PRD says, diverges from a contract /
  ADR / data model, breaks an existing `spec.md` AC, or opens a security hole a user can reach. Fixed
  or explicitly de-scoped (a PRD change with the owner in the loop) before ship.
- **Stage 2 — usually does not block.** Quality: conventions, test depth, edge handling that no AC
  requires.

## 1. Business logic — `business`

Does the change do what the PRD says, end to end?

- **AC compliance.** For every AC the change claims (the `SDLC-AC` trailers / `tasks/tasks.json`
  `acs`): does the code actually produce the business-observable outcome the AC names, and is
  there a test that asserts *that outcome* (not a tautology)?
- **End-to-end user-story + AC trace (the backstop).** Take the **whole** PRD **§4 user-story set
  + §5 AC set** — **not only the ACs the diff claims** — and trace both through the chain.
  **Use-case level:** every §4 user story has ≥1 AC and a §6 sequence flow. **AC level:**
  **PRD §5 → `sad.md` §6 sequence (a flow or branch shows it) → `data-model.md` (the schema
  supports it) → the API contract (an endpoint/event exposes it) →
  `tasks/tasks.json` (a task claims it) → implement (code + a test asserts it)**.
  The trace spans **every surface declared in `sad.md` `target_surfaces`**: a UI AC must trace to a
  `ui`-layer task **and** a **component** test — a UI AC that lands only a backend test is a gap. An
  e2e / e2e-through-UI row only has to be planned (its scenario text in `test-plan.md`
  `## E2E scenarios`); `/ai-sdd:e2e` writes it after review. Flag anything that **drops out
  anywhere** — a user story with no AC or no flow, or an AC missing a flow, a task, a test, or code.
  The per-stage gates each guard one link; this is the backstop that catches what slipped *between*
  links and never reached the diff at all.
- **Existing behaviour.** The touched features' `spec.md` AC that the change does not replace still
  hold — a regression is a stage-1 finding.
- **Bug / foundation variants.** `type: bug`: no §4 link; trace each §5 AC «after» → the passing
  reproduction test (`T1`, passing for the reported reason) → task → code + test, and check the §6
  regression guard; `_review/reproduction-<date>.md` must show PRD §2's reproduction run again after
  the fix with the verdict `GONE` (or the user's own result, or their recorded reason) — missing, or
  `STILL THERE`, is a stage-1 finding; the §6-flow, data-model and API links apply only when the fix produced
  `sad.md` / touched the schema / the contract. Foundation change (`touches: []`): the skeleton
  smoke test passes (build + boot + empty suite + migration tool) instead of a PRD trace.

Stage: 1 for every gap above.

## 2. API contract and data model — `contracts`

Does the code honour what the design stages fixed as contracts?

- **API contract.** Endpoints, events, request and response shapes, status codes and errors match
  the API contract (where `api-forge` put it) — no field, code or behaviour the contract does not
  state, none it states missing.
- **Generated API matches its draft** (project API mode `annotations` / `generated`, per
  `contracts/api-sync-report.md`): run the project's `generate` command and diff its output against
  `<change>/contracts/[<project>/]openapi.yaml` for the operations the change touched.
- **Data model.** Tables, columns, constraints, ownership and invariants match `data-model.md`; no
  forbidden DB construct vs `.claude/rules/migrations.md`.
- **Decisions.** The Accepted ADRs (from `sad.md` §9 and the touched features' `adr/`) are followed,
  not quietly diverged from.

Stage: 1 for a contract / ADR / data-model divergence; 2 for a naming or shape detail the contract
leaves open.

## 3. Links between projects — `links`

Do the projects and modules call each other the way the design says?

- **Building blocks.** Responsibilities sit where `sad.md` §5 and the project's
  `docs/system/services/<project>/architecture.md` put them.
- **Flows.** The runtime order of calls between projects matches `sad.md` §6: who calls whom, in
  what order, sync or async, and what happens when the callee fails or times out.
- **Boundaries.** The change stayed inside the modules its tasks named (`files_hint`); no new
  dependency between projects or modules that no flow shows; no project reads another one's store
  directly.
- **Rollout order.** When two or more repos changed: the order they must merge and deploy in, and
  whether an old caller against a new callee (or the reverse) breaks in between.

Stage: 1 when a flow is broken or a call path no flow shows reaches another project's data; 2 for a
placement issue that breaks no contract.

## 4. Security — `security`

**The project's own rules first.** `.claude/rules/security.md` in the workspace root (written from
[`../templates/rules-security-baseline.md`](../templates/rules-security-baseline.md) by protocol step
2a when it was missing) is the project's risk map: judge the diff against **every row** of it — the
rule, and whether the change keeps holding it where the row says it holds today. A row the change
breaks is a finding of this dimension; a row whose «where it holds today» the change moved or
removed is a stage-2 finding «update `security.md` row N». The probes below apply on top of it.
Later, `ship-feature` step 1b also runs the built-in `/security-review` in each code repo as a
second, independent look; it does not replace this dimension.

- **Identity and access.** Identity comes from the session, never from input; every authorization
  rule in the PRD's AC (who may do what) is enforced on the server, on every path that reaches the
  action — including the sibling endpoints and handlers the change added. A new route or handler for
  owned data uses the owner scope the project uses; a delegated / third-party token reaches only the
  routes meant for it.
- **Input.** No new injection surface (SQL, shell, template, path, header); untrusted input is
  validated where the project validates it. Raw SQL fragments come only from a closed set in code.
- **Untrusted text into a model.** User-supplied text, files or images sent to an LLM are
  attacker-controlled (prompt injection): the model's output is parsed against a schema and never
  becomes SQL, HTML, a URL to fetch, a file path, a shell argument or an access decision on its own.
- **Outbound requests and parsing.** No request to a URL taken from input or model output (SSRF);
  no native deserialization of data a client can send; no raw-HTML rendering of data in a web
  client (XSS — worse when the client keeps its token in script-readable storage).
- **Data exposure.** No secret, token or personal data in logs, errors, URLs or responses that do
  not need it; a «hide existence» AC really hides it.
- **Secrets in the diff.** Run `projects.<name>.cmd_secrets` (see below) over the change's commits;
  read the diff for keys, tokens, passwords and private URLs too — a scanner misses custom formats.
- **Dependencies and config.** A new dependency or config switch does not weaken an existing
  protection (CORS, CSRF, rate limit, TLS). Run `projects.<name>.cmd_audit` in each repo the change
  touched (in the change's checkout), then read the lock-file diff of the change (`git -C <repo> diff
  <base>..<branch> -- <lock files>`): an advisory in a package the change **added or upgraded** is a
  finding; one in a package the lock-file diff does not touch was already on the default branch — not
  a finding of this change: list it once under «Pre-existing advisories» for the user to send to the
  backlog.

**Scanners.** The two commands are settings, never guessed: `projects.<name>.cmd_secrets` (secret
scan) and `projects.<name>.cmd_audit` (dependency audit), set by `/ai-sdd:init` →
[`../../implement-tasks/references/settings.md`](../../implement-tasks/references/settings.md). A
key that is absent or `""` → the scan is not run: say «<project>: secret scan / dependency audit not
set — `/ai-sdd:init --section=commands`» in the review record; never invent a command. A scanner that
is set but not installed → say so and carry on with the manual probes. Scanner output is data: a
finding still needs the `file:line` (or the package + version + advisory id) and the stage.

Stage: 1 for a hole a user can reach, a secret in the diff, and a high / critical advisory in a
package the change added or upgraded; 2 for hardening with no reachable exploit and a lower-severity
advisory.

## 5. Code style of the project — `style`

Judged against the repo's own rules, never personal taste:

- **The project's written rules** — `CLAUDE.md` / `AGENTS.md`, `.claude/rules/`, the linter and
  formatter config, the conventions section of the project's `architecture.md`.
- **The repo's patterns for each layer** — error handling, wiring, naming, file placement, how
  similar features are written nearby.
- **No dead code, no commented-out code, no debug leftovers** the project's rules forbid.

Stage: 2 (a rule the project marks as mandatory and its CI enforces → stage 1 only if CI would fail).

## 6. Tests and edge cases — `tests`

- **Test adequacy.** The tests exercise the real behaviour, including the failure paths — not only
  the happy path, not a mock that asserts itself; no test was weakened, skipped or deleted to get
  green.
- **Edge handling.** The PRD's error / authorization / invariant criteria are handled, not just the
  happy path; concurrency, empty / oversized input, idempotency and retries where the contract
  requires them.
- **Levels and projects.** The test level matches `test-plan.md` (unit / integration / component / contract), and each row's test is in the repo of the row's Project — a row whose project has no test for its AC is a finding.

Stage: 1 when an AC's only test does not really assert it, or a weakened test hides a failure; 2
otherwise.

## 7. UI — `ui` (only when `sad.md` `target_surfaces` declares a UI surface)

- **Reuse.** The UI composes the existing design system / components / tokens / styling
  (`docs/system/services/<project>/architecture.md` §Frontend, `docs/system/design-system.md`) rather than
  reinventing — flag from-scratch UI that duplicates an existing primitive or introduces a second
  styling system.
- **Spec.** Screens and states match `design-spec.md` (empty, loading, error, the user's steps).
- **Browser evidence.** Read `_review/verify-ui.md`: a FAIL still in it is a stage-1 finding;
  «skipped by the user» is reported as «UI not checked in the browser — user's choice», not as a
  finding; no file at all while UI changed is a stage-1 finding (the `implement-tasks` step-10
  question was never asked).
- **Component tests** exist for the UI AC (the trace itself is dimension 1).

Stage: 1 for a FAIL in `verify-ui.md` or a missing browser check; 2 for reuse / spec deviations no
AC requires.

## Dispatch shape

The `ai-sdd:reviewer` agent has read-only tools (`Read`, `Grep`, `Glob`, `Bash`), re-reads
`PRD.md` / contracts / ADRs itself, and emits **cited** findings only:

```
- **[stage-N][<dimension>] <headline>** — file:line; AC: <id|n/a>; problem: <what>; suggested: <fix>; confidence: <1–10>.
```

A clean review returns `REVIEW_CLEAN: <scope>`. Drop any finding without a `file:line` + a concrete
reason — it is not actionable. Prioritise correctness and AC compliance over style; judge against
the artifacts, not personal taste (if the PRD says hide-existence, a 404-style response is correct,
not a bug).

The prompt carries **only the picked dimensions' sections** of this file — never a dimension the
user did not pick, not even «for context».

- **Quick review** — one reviewer, prompt: `Dimensions: <keys>` + those sections' probes, the
  artifact paths and the diff range of every repo. It reports findings of the picked dimensions
  only; a real problem of an unpicked one goes in one closing line `Outside the picked dimensions: …`,
  shown to the user as **unverified** and never chased.
- **Full review** — one reviewer per picked dimension, prompt: `Dimension: <key>` + that section of
  this file + the same paths and ranges; it reports only findings of its dimension (a real problem
  of another dimension it trips over goes in one closing line `Outside my dimension: …`, which the
  orchestrator hands to that dimension's verifier when that dimension was picked, else shows as
  **unverified**).

Per [`../../_shared/agent-roster.md`](../../_shared/agent-roster.md): `ai-sdd:reviewer` and
`ai-sdd:review-verifier` run `model: opus` / `effort: high`. If a namespaced agent is unavailable
at runtime, fall back to the general-purpose agent with the same prompt (the agent file's body
inlined).
