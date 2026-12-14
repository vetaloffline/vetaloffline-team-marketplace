# Command detection (step 3)

Resolve four commands — **unit test**, **integration test**, **lint**, **vet/typecheck** — without hard-coding any language. Run the cascade per command; the first hit wins. Print the resolved set so the user can see (and override via settings) what the engine will run. In a multi-repo workspace ([`inputs.md`](./inputs.md) §Repos and branches) the cascade runs **once per owning repo**, inside the change's checkout of that repo (its worktree when `change.md` has `worktrees:` — [`../../_shared/worktrees.md`](../../_shared/worktrees.md)); a single-repo project runs it once, as before.

## Cascade (first match wins)

1. **Settings override.** A non-empty `cmd_test_unit` / `cmd_test_integration` / `cmd_lint` / `cmd_vet` in `.claude/ai-sdd.local.md` short-circuits everything. This is the escape hatch for unusual repos. For a project repo, a non-empty `projects.<name>.cmd_*` (see [`settings.md`](./settings.md)) is checked first and wins over the top-level key.
2. **Makefile targets.** If a `Makefile` exists, grep its targets. Map by convention: `test` / `test-unit` → unit; `test-integration` / `integration` / `test-e2e` → integration; `lint` → lint; `vet` / `typecheck` / `check` → vet. A `Makefile` target wins over a raw tool because it encodes the repo's own wiring (flags, build tags, env).
3. **`package.json` scripts.** If present, read `scripts`: `test` / `test:unit` → unit; `test:integration` / `test:e2e` → integration; `lint` → lint; `typecheck` / `tsc` → vet. Invoke via the repo's package manager (detect `pnpm-lock.yaml` / `yarn.lock` / `package-lock.json`).
4. **Language manifests** (the broad fallback — pick the toolchain the manifest implies):
   - `go.mod` → unit `go test ./...`; integration `go test -tags=integration ./...`; vet `go vet ./...`; lint `golangci-lint run` (if installed).
   - `Cargo.toml` → `cargo test` / `cargo test -- --ignored` / `cargo clippy` / `cargo check`.
   - `pyproject.toml` / `setup.cfg` → `pytest` / `pytest -m integration` / `ruff check` (or `flake8`) / `mypy`.
   - `pom.xml` / `build.gradle` → `mvn test` / `mvn verify` / (checkstyle/spotless) / `mvn -q compile`.
   - other manifests → the analogous conventional commands.
5. **Integration tier — Docker probe.** Whatever produced the integration command, confirm a Docker daemon is reachable (`docker info` succeeds) before trusting it — most integration suites spin up an ephemeral dependency (testcontainers-style). Feed the probe result to `require_integration` (see [`settings.md`](./settings.md)): `auto` → run if reachable else NON-red; `always` → BLOCK if unreachable; `never` → skip.

## Reporting

After detection, print a block like:

```
detected commands:
  unit         = make test
  integration  = make test-integration   (docker: reachable)
  lint         = golangci-lint run        (binary: present)
  vet          = make vet
```

Multi-repo workspace → one such block per owning repo, headed `repo <path>:`.

If a command can't be resolved: lint/vet missing → skip that gate with a one-line warning (don't fail the run); unit missing → **stop** (TDD needs a unit runner); integration missing → governed by `require_integration`.

## Notes

- Detection is read-only — never install tools. If `golangci-lint` (or any linter) isn't on PATH, note it and skip lint locally; CI can enforce it.
- Cache the resolved set (per repo) for the whole run; don't re-detect per task.

## Security scanners (`cmd_secrets` / `cmd_audit` — proposed by `init`, not run by this engine)

The per-task gate never runs them. `/ai-sdd:init` proposes them per repo from what the repo holds,
read-only, and the user confirms; `review-feature` (security dimension) and `ship-feature` run them.

| The repo has | `cmd_audit` proposed | Notes |
|---|---|---|
| `composer.lock` | `composer audit --locked` | exit 1 on an advisory, an abandoned or a malware package |
| `package-lock.json` | `npm audit --omit=dev --audit-level=high` | `--audit-level` sets only the failure threshold; the report still lists everything |
| `Cargo.lock` | `cargo audit` | needs `cargo-audit` installed |
| another lock file | ask: the stack's own audit tool, or «none» | never guess a command |

`cmd_secrets`: `gitleaks git --log-opts={range} .` when `gitleaks` is installed (exit 1 when a leak is
found; `{range}` = `<base>..<branch>`), else ask: «give the command» / «none». A repo whose toolchain
runs only in a container gets the container form of the same command.

Also read each repo's CI file (`.gitlab-ci.yml`, `.github/workflows/*.yml`, …) for a job that already
runs a secret scan or a dependency audit — reuse its command, and report a repo whose CI runs neither
(`init` §1).
