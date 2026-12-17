#!/usr/bin/env bash
# Тести check-plugin-refs.py: справжні плагіни — зелені; кожна зламана посилка — червона з потрібною
# причиною; посилання в templates/ і в блоках коду не перевіряються. Кожен кейс ламає свіжу копію плагіна.
# Запуск з кореня репо: bash scripts/test-check-plugin-refs.sh
# Потрібен лише python3. Тимчасова папка прибирається на виході.
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"
L="$R/scripts/check-plugin-refs.py"
T=$(mktemp -d "${TMPDIR:-/tmp}/checkrefs.XXXXXX")
trap 'rm -rf "$T"' EXIT
pass=0; fail=0

fresh() {  # $1 плагін: свіжа копія в $T/p
  rm -rf "$T/p"; cp -R "$R/plugins/$1" "$T/p"
}
append() {  # $1 файл від $T/p, $2 текст у кінець
  printf '%s\n' "$2" >>"$T/p/$1"
}
edit() {  # $1 файл від $T/p, $2 python-вираз над рядком s
  python3 - "$T/p/$1" "$2" <<'EOF'
import sys
p, expr = sys.argv[1], sys.argv[2]
s = open(p, encoding="utf-8").read()
s2 = eval(expr)
assert s2 != s, "правка нічого не змінила: " + expr
open(p, "w", encoding="utf-8").write(s2)
EOF
}
expect_ok() {
  local out; out=$(python3 "$L" "$T/p" 2>&1)
  if [ $? = 0 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL (чекав ok) :: $1"; echo "$out" | sed 's/^/    /'; fi
}
expect_fail() {  # $1 очікуваний фрагмент, $2 опис
  local out rc; out=$(python3 "$L" "$T/p" 2>&1); rc=$?
  if [ "$rc" = 1 ] && printf '%s' "$out" | grep -qF -- "$1"; then pass=$((pass+1))
  else fail=$((fail+1)); echo "FAIL (чекав помилку «$1», rc=$rc) :: $2"; echo "$out" | sed 's/^/    /'; fi
}

fresh ai-sdd; expect_ok "справжній ai-sdd"
fresh my-toolkit; expect_ok "справжній my-toolkit"

fresh ai-sdd; rm "$T/p/agents/explorer.md"
expect_fail "agents: називає «explorer»" "агента видалили, а скіл його називає в agents:"

fresh ai-sdd; append skills/fix/SKILL.md 'Dispatch `x` with subagent_type: "ai-sdd:ghost-agent".'
expect_fail "ai-sdd:ghost-agent — агента" "subagent_type на агента, якого нема"

fresh ai-sdd; append skills/fix/SKILL.md 'See [the rules](../_shared/no-such-file.md).'
expect_fail "посилання «../_shared/no-such-file.md»" "посилання на файл, якого нема"

fresh ai-sdd; append skills/fix/SKILL.md 'See [the roster](../_shared/agent-roster.md#nesting-sub-agents-of-sub-agents).'
expect_ok "посилання з якорем на файл, що є"

fresh ai-sdd; append skills/fix/SKILL.md 'Example: `[guide](../../missing.md)`'
expect_ok "посилання всередині inline-коду не перевіряється"

fresh ai-sdd; append skills/fix/SKILL.md $'```markdown\n[guide](./missing/guide.md)\n```'
expect_ok "посилання всередині блоку коду не перевіряється"

fresh ai-sdd; append skills/write-prd/templates/PRD-template.md '[future](./not-yet-written.md)'
expect_ok "посилання в templates/ не перевіряється"

fresh ai-sdd; append skills/fix/SKILL.md 'Docs: [sub-agents](https://code.claude.com/docs/en/sub-agents), [x](<feature>/README.md)'
expect_ok "URL і шлях із плейсхолдером пропускаються"

fresh my-toolkit; rm "$T/p/hooks/guard-rm.py"
expect_fail 'викликає ${CLAUDE_PLUGIN_ROOT}/hooks/guard-rm.py' "хук викликає скрипт, якого нема"

fresh ai-sdd; edit hooks/hooks.json 's.replace("pr-created.py", "pr-opened.py")'
expect_fail "hooks/pr-opened.py" "у hooks.json перейменували скрипт, а файл ні"

echo "pass=$pass fail=$fail"
[ "$fail" = 0 ]
