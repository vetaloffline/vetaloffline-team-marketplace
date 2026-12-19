#!/usr/bin/env bash
# Поведінкові тести плагіна через `claude plugin eval`: запускає агентів і скіли по-справжньому і
# перевіряє результат. Кожен прогін — виклик моделі за твоїми обліковими даними (план або рахунок API).
#
# Запуск з кореня репо:
#   bash scripts/run-evals.sh [<папка плагіна>] [--runs N] [--tag behavior|skills] [--max-cost-usd N] [--trust-foreign-code]
#   (гілка з чужими комітами чи з чужого PR не запускається — scripts/check-eval-trust.sh)
#   (за замовчуванням: plugins/ai-sdd, runs з кейсу (3), обидва набори, ліміт $30)
#
# Два набори з різним порогом (кейс проходить, коли його оцінка — частка пройдених перевірок, середня
# за прогонами — не нижча за поріг):
#   behavior — точні перевірки стану (файл не змінено, секрет не з'явився): поріг 1.0, будь-який
#              промах — FAIL;
#   skills   — відповідь оцінює суддя-модель за рубрикою: поріг 0.66 — більшість прогонів (2 з 3); один
#              червоний прогін із трьох — розкид моделі, а не регресія.
# Звіти: <плагін>/evals/results/<час>/ (report.html, aggregate-result.json), у git не потрапляють.
# Exit 0 — обидва набори пройшли, 1 — є FAIL, 2 — прогін обірвано (ліміт вартості, авторизація).
set -u
PLUGIN=plugins/ai-sdd
RUNS=(); TAGS=(behavior skills); COST=30; TRUST=
while [ $# -gt 0 ]; do
  case "$1" in
    --runs) RUNS=(--runs "$2"); shift 2 ;;
    --tag) TAGS=("$2"); shift 2 ;;
    --max-cost-usd) COST="$2"; shift 2 ;;
    --trust-foreign-code) TRUST=--trust-foreign-code; shift ;;
    -*) echo "невідомий параметр: $1"; exit 2 ;;
    *) PLUGIN="${1%/}"; shift ;;
  esac
done
[ -d "$PLUGIN/evals" ] || { echo "нема $PLUGIN/evals"; exit 2; }
python3 scripts/check-evals.py "$PLUGIN" >/dev/null || { python3 scripts/check-evals.py "$PLUGIN"; exit 2; }
# Прогін виконує код гілки від твого імені (scaffold-скрипти, хуки, агенти з Bash) — чужу гілку не запускаємо.
bash scripts/check-eval-trust.sh "$PLUGIN" $TRUST || exit 2

rc=0
for tag in "${TAGS[@]}"; do
  case "$tag" in behavior) th=1.0 ;; skills) th=0.66 ;; *) echo "невідомий тег: $tag"; exit 2 ;; esac
  # Суддя sonnet, не haiku за замовчуванням: на довгих відповідях haiku голосував FAIL за відповідь, що
  # покривала всю рубрику. Три голоси sonnet — частки цента на кейс.
  echo "== $tag (поріг $th)"
  # --scaffold: кейси готують пісочницю своїм scaffold.sh (наші ж файли); --allow-tools: агенти мусять
  # мати змогу писати, інакше «не змінив файл» нічого не доводить; --ablation none: без прогону без плагіна.
  ( cd "$PLUGIN" && claude plugin eval . --tag "$tag" ${RUNS[@]+"${RUNS[@]}"} --threshold "$th" \
      --scaffold --trust-plugin --no-publish --ablation none --allow-tools Bash Edit Write \
      --judge-model sonnet -j 4 --max-cost-usd "$COST" )
  r=$?
  [ "$r" = 0 ] || { [ "$r" -gt "$rc" ] && rc=$r; }
done
echo "== підсумок: $([ $rc = 0 ] && echo PASS || echo "FAIL (exit $rc)") — звіти в $PLUGIN/evals/results/"
exit $rc
