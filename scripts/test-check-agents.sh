#!/usr/bin/env bash
# Тести check-agents.py: справжній плагін ai-sdd — зелений; кожна поломка конфігурації агента — червона,
# з потрібною причиною. Кожен кейс ламає свіжу копію agents/ + agent-roster.md у тимчасовій папці.
# Запуск з кореня репо: bash scripts/test-check-agents.sh
# Потрібен лише python3. Тимчасова папка прибирається на виході.
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"
L="$R/scripts/check-agents.py"
SRC="$R/plugins/ai-sdd"
T=$(mktemp -d "${TMPDIR:-/tmp}/checkagents.XXXXXX")
trap 'rm -rf "$T"' EXIT
pass=0; fail=0

fresh() {  # свіжа копія плагіна: agents/ і roster
  rm -rf "$T/p"; mkdir -p "$T/p/skills/_shared"
  cp -R "$SRC/agents" "$T/p/agents"
  cp "$SRC/skills/_shared/agent-roster.md" "$T/p/skills/_shared/"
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
expect_ok() {  # $1 опис
  local out; out=$(python3 "$L" "$T/p" 2>&1)
  if [ $? = 0 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL (чекав ok) :: $1"; echo "$out" | sed 's/^/    /'; fi
}
expect_fail() {  # $1 очікуваний фрагмент причини, $2 опис
  local out rc; out=$(python3 "$L" "$T/p" 2>&1); rc=$?
  if [ "$rc" = 1 ] && printf '%s' "$out" | grep -qF -- "$1"; then pass=$((pass+1))
  else fail=$((fail+1)); echo "FAIL (чекав помилку «$1», rc=$rc) :: $2"; echo "$out" | sed 's/^/    /'; fi
}

fresh; expect_ok "справжній плагін ai-sdd"

# Приклад з уроку: рев'юеру дописали Edit/Write у список інструментів.
fresh; edit agents/reviewer.md 's.replace("disallowedTools: Write, Edit, NotebookEdit", "tools: Read, Grep, Glob, Bash, Edit, Write")'
expect_fail "read-only за" "reviewer отримав tools: з Edit і Write"

fresh; edit agents/explorer.md 's.replace("disallowedTools: Write, Edit, NotebookEdit", "disallowedTools: Write, NotebookEdit")'
expect_fail "не забороняє ['Edit']" "з disallowedTools explorer прибрали Edit"

fresh; edit agents/explorer.md 's.replace("disallowedTools:", "disallowedtools:")'
expect_fail "невідоме поле disallowedtools" "описка в назві поля знімає заборону"

fresh; edit agents/critic.md 's.replace("disallowedTools: Write, Edit, NotebookEdit\n", "")'
expect_fail "нема ні tools, ні disallowedTools" "агент без tools і без disallowedTools"

fresh; edit agents/reviewer.md 's.replace("model: opus", "model: haiku")'
expect_fail "model «haiku», у" "модель агента розійшлася з roster"

fresh; edit agents/explorer.md 's.replace("effort: low", "effort: high")'
expect_fail "effort «high», у" "effort агента розійшовся з roster"

fresh; edit agents/explorer.md 's.replace("effort: low", "effort: turbo")'
expect_fail "effort «turbo» не з" "недозволене значення effort"

fresh; edit agents/critic.md 's.replace("color: purple", "color: magenta")'
expect_fail "color «magenta» не з" "колір, якого нема в документації"

fresh; edit agents/explorer.md 's.replace("model: haiku", "model: gpt-4")'
expect_fail "model «gpt-4» не з" "недозволена модель"

fresh; edit agents/reviewer.md 's.replace("effort: high", "effort: high\nmemory: project")'
expect_fail "read-only агент з memory" "read-only агенту додали memory"

fresh; edit agents/reviewer.md 's.replace("effort: high", "effort: high\nhooks: {}")'
expect_fail "поле hooks Claude Code ігнорує" "поле, яке плагін не підтримує"

fresh; edit agents/implementer.md 's.replace("tools: Read, Grep, Glob, Write, Edit, Bash", "tools: Read, Grep, Glob, Write, Edit, Bash, Agent")'
expect_fail "агент, що пише, має Agent" "агенту, що пише, дали Agent"

fresh; edit agents/doc-flow.md 's.replace("tools: Read, Grep, Glob, Bash, Write, Edit", "tools: Read, Grep, Glob, Bash")'
expect_fail "у tools: нема ['Edit', 'Write']" "агент, що пише, втратив Write/Edit з колонки roster"

fresh; edit agents/test-author.md 's.replace("name: test-author", "name: test-writer")'
expect_fail "≠ ім'я файлу" "name не збігається з файлом"

fresh; edit skills/_shared/agent-roster.md 's.replace("| `analyst` |", "| `analyst-x` |")'
expect_fail "агента analyst нема в таблиці" "агента прибрали з roster"
fresh; edit skills/_shared/agent-roster.md 's.replace("| `analyst` |", "| `analyst-x` |")'
expect_fail "агент analyst-x є в таблиці, але нема" "у roster агент без файлу"

fresh; edit skills/_shared/agent-roster.md 's.replace("| `opus` | `high` | every session tool except Write, Edit, NotebookEdit |", "| `opus` | `high` | Read, Grep, Glob |", 1)'
expect_fail "агент пише й має свій список, але tools: нема" "roster каже «пише», а агент read-only"

echo "pass=$pass fail=$fail"
[ "$fail" = 0 ]
