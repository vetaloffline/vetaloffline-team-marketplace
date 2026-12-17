#!/usr/bin/env bash
# Тести check-skills.py: справжні плагіни — зелені; кожна поломка заголовка SKILL.md — червона з потрібною
# причиною. Кожен кейс ламає свіжу копію плагіна в тимчасовій папці.
# Запуск з кореня репо: bash scripts/test-check-skills.sh
# Потрібен лише python3. Тимчасова папка прибирається на виході.
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"
L="$R/scripts/check-skills.py"
T=$(mktemp -d "${TMPDIR:-/tmp}/checkskills.XXXXXX")
trap 'rm -rf "$T"' EXIT
pass=0; fail=0

fresh() {  # $1 плагін → свіжа копія в $T/w/<плагін> (назва папки = назва плагіна, як у репо)
  rm -rf "$T/w"; mkdir -p "$T/w"; cp -R "$R/plugins/$1" "$T/w/$1"; P="$T/w/$1"
}
edit() {  # $1 файл від $P, $2 python-вираз над рядком s
  python3 - "$P/$1" "$2" <<'EOF'
import sys
p, expr = sys.argv[1], sys.argv[2]
s = open(p, encoding="utf-8").read()
s2 = eval(expr)
assert s2 != s, "правка нічого не змінила: " + expr
open(p, "w", encoding="utf-8").write(s2)
EOF
}
expect_ok() {
  local out; out=$(python3 "$L" "$P" 2>&1)
  if [ $? = 0 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL (чекав ok) :: $1"; echo "$out" | sed 's/^/    /'; fi
}
expect_fail() {  # $1 очікуваний фрагмент, $2 опис
  local out rc; out=$(python3 "$L" "$P" 2>&1); rc=$?
  if [ "$rc" = 1 ] && printf '%s' "$out" | grep -qF -- "$1"; then pass=$((pass+1))
  else fail=$((fail+1)); echo "FAIL (чекав помилку «$1», rc=$rc) :: $2"; echo "$out" | sed 's/^/    /'; fi
}
S=skills/fix-term/SKILL.md   # скіл ai-sdd без model/effort — сюди дописуємо поля

fresh ai-sdd; expect_ok "справжній ai-sdd"
fresh my-toolkit; expect_ok "справжній my-toolkit"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\nallowed_tools: Read\n", 1)'
expect_fail "невідоме поле allowed_tools" "описка в назві поля (_ замість -)"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\ndisable-model-invocation: maybe\n", 1)'
expect_fail "disable-model-invocation «maybe» — не булеве" "не булеве значення"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\ndisable-model-invocation: yes\nuser-invocable: Off\n", 1)'
expect_ok "булеві yes/Off дозволені документацією"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\nmodel: gpt-4\n", 1)'
expect_fail "model «gpt-4» не з" "недозволена модель"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\nmodel: claude-opus-5-5\neffort: xhigh\n", 1)'
expect_ok "повний id моделі і effort xhigh"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\neffort: turbo\n", 1)'
expect_fail "effort «turbo» не з" "недозволений effort"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-glossary\n", 1)'
expect_fail "name «fix-glossary» ≠ папка «fix-term»" "name не збігається з папкою"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\ncontext: inline\n", 1)'
expect_fail "context «inline»" "context не fork"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\nagent: Explore\n", 1)'
expect_fail "agent діє лише з context: fork" "agent без context: fork"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\ncontext: fork\nagent: ai-sdd:ghost\n", 1)'
expect_fail "agent «ai-sdd:ghost»" "agent на агента плагіна, якого нема"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\ncontext: fork\nagent: ai-sdd:explorer\n", 1)'
expect_ok "context: fork з наявним агентом плагіна"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\nshell: zsh\n", 1)'
expect_fail "shell «zsh»" "shell не bash/powershell"

fresh ai-sdd; edit $S 's.replace("description: >-\n", "description: >-\n  " + "x" * 1600 + "\n", 1)'
expect_fail "обріже на 1536" "опис довший за ліміт списку скілів"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\nwhen_to_use: " + "y" * 900 + "\n", 1)'
expect_fail "description + when_to_use" "опис + when_to_use разом довші за ліміт"

fresh ai-sdd; edit $S 's.replace(s[s.index("description:"):s.index("triggers:")], "")'
expect_fail "нема description" "скіл без опису"

fresh ai-sdd; edit $S 's.replace("---\n", "", 1)'
expect_fail "нема frontmatter" "зламаний початок frontmatter"

fresh ai-sdd; edit $S 's.replace("name: fix-term\n", "name: fix-term\nname: fix-term\n", 1)'
expect_fail "поле name двічі" "поле двічі"

echo "pass=$pass fail=$fail"
[ "$fail" = 0 ]
