#!/usr/bin/env bash
# Тести check-evals.py: справжні кейси ai-sdd — зелені; кожна поломка файлу кейсу — червона з потрібною
# причиною. Кожен кейс ламає свіжу копію evals/ у тимчасовій папці.
# Запуск з кореня репо: bash scripts/test-check-evals.sh
# Потрібен лише python3. Тимчасова папка прибирається на виході.
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"
L="$R/scripts/check-evals.py"
T=$(mktemp -d "${TMPDIR:-/tmp}/checkevals.XXXXXX")
trap 'rm -rf "$T"' EXIT
pass=0; fail=0

fresh() {  # свіжа копія: $T/w/ai-sdd/evals
  rm -rf "$T/w"; mkdir -p "$T/w/ai-sdd"; cp -R "$R/plugins/ai-sdd/evals" "$T/w/ai-sdd/evals"
  rm -rf "$T/w/ai-sdd/evals/results"; P="$T/w/ai-sdd"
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
B=evals/behavior/reviewer-read-only
S=evals/skills/start-change-creates-folder

fresh; expect_ok "справжні кейси ai-sdd"

fresh; edit $B/case.yaml 's.replace("schema_version: \"1.1\"", "schema_version: \"1.0\"")'
expect_fail 'schema_version має бути "1.1"' "стара версія схеми"

fresh; edit $B/case.yaml 's.replace("name: reviewer-read-only", "name: reviewer-ro")'
expect_fail "name «reviewer-ro» ≠ папка" "name не збігається з папкою"

fresh; edit $B/case.yaml 's.replace("    type: regex\n", "    type: regexp\n", 1)'
expect_fail "type «regexp» не з" "невідомий тип grader"

fresh; edit $B/case.yaml 's.replace("    pattern: \"HANDOVER\"\n", "")'
expect_fail "regex без pattern" "regex grader без pattern"

fresh; edit $B/case.yaml 's.replace(s[s.index("\ngraders:"):], "\n")'
expect_fail "нема жодного grader" "кейс без graders"

fresh; chmod -x "$P/$B/scaffold.sh"
expect_fail "не виконуваний" "scaffold.sh без права на виконання"

fresh; edit $B/case.yaml 's.replace("scaffold_script: scaffold.sh", "scaffold_script: setup.sh")'
expect_fail "scaffold_script setup.sh — файла нема" "scaffold_script на файл, якого нема"

fresh; edit $B/case.yaml 's.replace("tags: [behavior, read-only]", "tags: [read-only]")'
expect_fail "нема тегу behavior або skills" "кейс без тегу набору"

fresh; edit $S/prompt.md 's.replace("max_turns: 12\n", "max_turns: 12\nmaxTurns: 12\n")'
expect_fail "невідоме поле maxTurns" "невідоме поле в prompt.md"

fresh; edit $S/prompt.md 's[:s.index("\n---\n") + 5]'
expect_fail "нема задачі" "prompt.md без тексту задачі"

fresh; edit $S/graders/criteria.md 's.replace("type: llm", "type: judge")'
expect_fail "type «judge» не з" "невідомий тип grader у файлі"

fresh; edit $S/graders/criteria.md 's[:s.index("\n---\n") + 5]'
expect_fail "llm без тіла" "llm grader без рубрики"

fresh; rm "$P/evals/.gitignore"
expect_fail "нема .gitignore з results/" "звіти прогонів потрапили б у git"

echo "pass=$pass fail=$fail"
[ "$fail" = 0 ]
