#!/usr/bin/env bash
# Версію піднято: якщо PR змінює файли плагіна, його version у plugin.json має бути іншою, ніж на базі,
# а в CHANGELOG.md у розділі «## <плагін>» має бути заголовок «### [<нова версія>]».
# Без нової version користувачі нового коду не отримають (README, «Як контриб'ютити»).
# Однаковість version у plugin.json і marketplace.json перевіряє check-marketplace.sh.
# Запуск з кореня репо: bash scripts/check-version-bump.sh <база>   (наприклад origin/main)
# Потрібні: git з історією бази (у CI — fetch-depth: 0), jq.
# Вивід: по рядку на помилку + підсумок. Exit 0 — помилок нема, 1 — є, 2 — нема бази/jq.
set -u
BASE="${1:-}"
M=.claude-plugin/marketplace.json
command -v jq >/dev/null || { echo "нема jq"; exit 2; }
[ -n "$BASE" ] || { echo "вкажи базу: bash scripts/check-version-bump.sh origin/main"; exit 2; }
git rev-parse --verify -q "$BASE^{commit}" >/dev/null || { echo "нема коміту бази $BASE (fetch-depth: 0?)"; exit 2; }
err=0
fail() { echo "ПОМИЛКА: $*"; err=$((err+1)); }

n=$(jq '.plugins | length' "$M")
for i in $(seq 0 $((n-1))); do
  name=$(jq -r ".plugins[$i].name" "$M")
  src=$(jq -r ".plugins[$i].source | if type == \"string\" then . else \"\" end" "$M")
  [ -n "$src" ] || continue
  src="${src#./}"
  changed=$(git diff --name-only "$BASE"...HEAD -- "$src/")
  [ -n "$changed" ] || { echo "без змін: $name"; continue; }
  new=$(jq -r '.version // ""' "$src/.claude-plugin/plugin.json")
  old=$(git show "$BASE:$src/.claude-plugin/plugin.json" 2>/dev/null | jq -r '.version // ""' 2>/dev/null)
  if [ -z "$old" ]; then
    echo "новий плагін: $name $new"
  elif [ "$old" = "$new" ]; then
    fail "$name: змінено $(echo "$changed" | wc -l | tr -d ' ') файл(ів) у $src/, а version лишилась $old — підніми її в $src/.claude-plugin/plugin.json і $M"
    continue
  fi
  # Заголовок нової версії саме в розділі цього плагіна.
  if ! awk -v p="## $name" -v v="### [$new]" '
      $0 == p { inside = 1; next }
      /^## / { inside = 0 }
      inside && index($0, v) == 1 { found = 1 }
      END { exit !found }' CHANGELOG.md; then
    fail "$name: у CHANGELOG.md у розділі «## $name» нема заголовка «### [$new]»"
    continue
  fi
  echo "ok: $name ${old:-—} → $new"
done

echo "помилок: $err"
[ "$err" = 0 ]
