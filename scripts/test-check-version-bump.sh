#!/usr/bin/env bash
# Тести check-version-bump.sh на іграшковому репо: маркетплейс із двох плагінів, база — коміт «main».
# Запуск з кореня репо: bash scripts/test-check-version-bump.sh
# Потрібні: git, jq. Тимчасова папка прибирається на виході.
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"
S="$R/scripts/check-version-bump.sh"
T=$(mktemp -d "${TMPDIR:-/tmp}/checkbump.XXXXXX")
trap 'rm -rf "$T"' EXIT
pass=0; fail=0
g() { git -C "$T/r" -c user.email=t@t -c user.name=t "$@"; }

setver() {  # $1 плагін, $2 версія — у plugin.json і marketplace.json
  jq --arg v "$2" '.version = $v' "$T/r/plugins/$1/.claude-plugin/plugin.json" >"$T/x" && mv "$T/x" "$T/r/plugins/$1/.claude-plugin/plugin.json"
  jq --arg n "$1" --arg v "$2" '(.plugins[] | select(.name == $n) | .version) = $v' "$T/r/.claude-plugin/marketplace.json" >"$T/x" \
    && mv "$T/x" "$T/r/.claude-plugin/marketplace.json"
}
fresh() {  # базовий репо: a 1.0.0, b 2.0.0, гілка feature від main
  rm -rf "$T/r"; mkdir -p "$T/r/.claude-plugin" "$T/r/plugins/a/.claude-plugin" "$T/r/plugins/b/.claude-plugin"
  echo '{"plugins":[{"name":"a","source":"./plugins/a","version":"1.0.0"},{"name":"b","source":"./plugins/b","version":"2.0.0"}]}' \
    >"$T/r/.claude-plugin/marketplace.json"
  echo '{"name":"a","version":"1.0.0"}' >"$T/r/plugins/a/.claude-plugin/plugin.json"
  echo '{"name":"b","version":"2.0.0"}' >"$T/r/plugins/b/.claude-plugin/plugin.json"
  echo x >"$T/r/plugins/a/README.md"; echo y >"$T/r/plugins/b/README.md"
  printf '# Changelog\n\n## a\n\n### [1.0.0] — 2026-01-01\n\n## b\n\n### [2.0.0] — 2026-01-01\n' >"$T/r/CHANGELOG.md"
  git init -q -b main "$T/r"; g add -A; g commit -qm base; g switch -q -c feature
}
changelog() {  # $1 розділ плагіна, $2 версія — заголовок одразу під «## $1»
  python3 - "$T/r/CHANGELOG.md" "$1" "$2" <<'EOF'
import sys
p, name, ver = sys.argv[1:]
s = open(p).read().replace(f"## {name}\n\n", f"## {name}\n\n### [{ver}] — 2026-02-02\n\n", 1)
open(p, "w").write(s)
EOF
}
commit() { g add -A; g commit -qm change; }
check() {  # $1 ok|fail, $2 фрагмент виводу, $3 опис
  local out rc; out=$(cd "$T/r" && bash "$S" main 2>&1); rc=$?
  if { [ "$1" = ok ] && [ "$rc" = 0 ]; } || { [ "$1" = fail ] && [ "$rc" = 1 ]; }; then
    if printf '%s' "$out" | grep -qF -- "$2"; then pass=$((pass+1)); return; fi
  fi
  fail=$((fail+1)); echo "FAIL (чекав $1 «$2», rc=$rc) :: $3"; echo "$out" | sed 's/^/    /'
}

fresh; echo z >>"$T/r/README.md"; commit
check ok "без змін: a" "зміни поза плагінами — версії не потрібні"

fresh; echo x2 >>"$T/r/plugins/a/README.md"; commit
check fail "a: змінено 1 файл(ів) у plugins/a/, а version лишилась 1.0.0" "змінили плагін, версію не підняли"

fresh; echo x2 >>"$T/r/plugins/a/README.md"; setver a 1.0.1; commit
check fail "нема заголовка «### [1.0.1]»" "версію підняли, CHANGELOG ні"

fresh; echo x2 >>"$T/r/plugins/a/README.md"; setver a 1.0.1; changelog b 1.0.1; commit
check fail "у розділі «## a» нема заголовка «### [1.0.1]»" "запис у CHANGELOG під іншим плагіном"

fresh; echo x2 >>"$T/r/plugins/a/README.md"; setver a 1.0.1; changelog a 1.0.1; commit
check ok "ok: a 1.0.0 → 1.0.1" "версію і CHANGELOG підняли"

fresh; echo x2 >>"$T/r/plugins/a/README.md"; setver a 1.0.1; changelog a 1.0.1; commit
check ok "без змін: b" "другий плагін без змін не вимагає версії"

fresh; mkdir -p "$T/r/plugins/c/.claude-plugin"; echo '{"name":"c","version":"0.1.0"}' >"$T/r/plugins/c/.claude-plugin/plugin.json"
jq '.plugins += [{"name":"c","source":"./plugins/c","version":"0.1.0"}]' "$T/r/.claude-plugin/marketplace.json" >"$T/x" && mv "$T/x" "$T/r/.claude-plugin/marketplace.json"
printf '\n## c\n\n### [0.1.0] — 2026-02-02\n' >>"$T/r/CHANGELOG.md"; commit
check ok "новий плагін: c 0.1.0" "новий плагін"

out=$(cd "$T/r" && bash "$S" no-such-ref 2>&1); rc=$?
if [ "$rc" = 2 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL (чекав rc=2) :: нема бази: $out"; fi

echo "pass=$pass fail=$fail"
[ "$fail" = 0 ]
