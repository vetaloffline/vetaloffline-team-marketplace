#!/usr/bin/env bash
# Перед evals: чи код, який зараз виконається на цьому Mac, — твій.
#
# `claude plugin eval --scaffold --trust-plugin --allow-tools Bash` запускає від твого імені scaffold-скрипти
# кейсів, хуки плагіна і агентів із Bash, яким prompt.md кейсу може наказати що завгодно. Тож гілка з
# чужого PR — це чужий код на твоїй машині.
#
#   check-eval-trust.sh <папка плагіна> [--trust-foreign-code]
#
# Чужою гілка вважається, коли: її upstream — не origin (форк) або refs/pull/* (gh pr checkout), чи в
# origin/main..HEAD є коміт, автор якого — не `git config user.email`. Email автора можна підробити, тож
# ця перевірка — запобіжник, а не доказ: чужий PR читаєш до прогону завжди.
# Exit 0 — можна; 1 — чужа гілка, прогону не буде (список файлів, що виконуються); 2 — помилка.
set -u
PLUGIN=${1:-}; TRUST=${2:-}
[ -n "$PLUGIN" ] && [ -d "$PLUGIN" ] || { echo "usage: check-eval-trust.sh <папка плагіна> [--trust-foreign-code]" >&2; exit 2; }
git rev-parse --verify --quiet origin/main >/dev/null || { echo "нема origin/main — зроби git fetch origin" >&2; exit 2; }
me=$(git config user.email)
[ -n "$me" ] || { echo "не задано git config user.email — не знаю, чиї коміти твої" >&2; exit 2; }

why=()
branch=$(git symbolic-ref --quiet --short HEAD || true)
if [ -n "$branch" ]; then
  merge=$(git config "branch.$branch.merge" || true)
  remote=$(git config "branch.$branch.remote" || true)
  case "$merge" in refs/pull/*) why+=("гілка з PR ($merge)") ;; esac
  [ -n "$remote" ] && [ "$remote" != origin ] && [ "$remote" != . ] && why+=("upstream — remote «$remote», не origin")
fi
foreign=$(git log --format='%h %ae %s' origin/main..HEAD | awk -v me="$me" '$2 != me')
[ -n "$foreign" ] && why+=("коміти не від $me")

[ ${#why[@]} -eq 0 ] && exit 0
if [ "$TRUST" = --trust-foreign-code ]; then
  echo "check-eval-trust: чужий код дозволено явно (--trust-foreign-code): ${why[*]}" >&2
  exit 0
fi
{
  echo "check-eval-trust: evals не запущено — тут чужий код: ${why[*]}."
  [ -n "$foreign" ] && { echo "Коміти:"; printf '  %s\n' "$foreign"; }
  echo "Файли, що виконаються під час прогону, змінені відносно origin/main:"
  git diff --name-only origin/main...HEAD -- "$PLUGIN/evals" "$PLUGIN/hooks" "$PLUGIN/skills" "$PLUGIN/agents" scripts \
    | sed 's/^/  /'
  echo "Прочитай кожен scaffold-скрипт, prompt.md, хук і скрипт зі списку. Тоді, якщо все чисто:"
  echo "  bash scripts/run-evals.sh … --trust-foreign-code"
} >&2
exit 1
