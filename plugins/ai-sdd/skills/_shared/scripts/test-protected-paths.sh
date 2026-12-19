#!/usr/bin/env bash
# Tests for protected-paths.sh on a throwaway repo. Run: bash skills/_shared/scripts/test-protected-paths.sh
D="$(cd "$(dirname "$0")" && pwd)"; S="$D/protected-paths.sh"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
pass=0; fail=0
ok() { if [ "$1" = "$2" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $3: got «$2» want «$1»"; fi; }
cd "$T" && git init -q && git -c user.name=t -c user.email=t@example.test commit -q --allow-empty -m base && git branch -q base
mk() { mkdir -p "$(dirname "$1")"; echo x > "$1"; }
out=$(bash "$S" "$T" base); ok "0:" "$?:$out" "clean repo"
mk src/app.ts; mk .claude/logs/a.md; mk .claude/ai-sdd.local.md; mk .env.example; mk docs/claude.md
git add -A && git -c user.name=t -c user.email=t@example.test commit -q -m code
out=$(bash "$S" "$T" base); ok "0:" "$?:$out" "ordinary files, logs, local settings, .env.example"
mk .github/workflows/ci.yml; git add -A && git -c user.name=t -c user.email=t@example.test commit -q -m wf
mk api/.gitlab-ci.yml; git add api/.gitlab-ci.yml          # staged, not committed
mk CLAUDE.md                                              # untracked
mk .claude/settings.json; mk certs/server.key; mk .env
out=$(bash "$S" "$T" base); rc=$?
ok 1 "$rc" "protected files found"
for f in .github/workflows/ci.yml api/.gitlab-ci.yml CLAUDE.md .claude/settings.json certs/server.key; do
  case "$out" in *"$f"*) pass=$((pass+1)) ;; *) fail=$((fail+1)); echo "FAIL missing $f" ;; esac
done
printf '.env\n' > .gitignore
out=$(bash "$S" "$T" base); case "$out" in *$'\n.env'*|.env*) fail=$((fail+1)); echo "FAIL ignored .env listed" ;; *) pass=$((pass+1)) ;; esac
bash "$S" "$T" nope >/dev/null 2>&1; ok 2 "$?" "unknown base"
bash "$S" "$T" >/dev/null 2>&1; ok 2 "$?" "usage"
echo "protected-paths tests: pass=$pass fail=$fail"; [ "$fail" = 0 ]
