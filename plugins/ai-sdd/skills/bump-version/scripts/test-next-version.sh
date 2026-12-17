#!/usr/bin/env bash
#
# test-next-version.sh — checks next-version.sh on throwaway repos. Run: bash test-next-version.sh
#
set -euo pipefail
# A test identity for every git command here: CI runners have no user.name/user.email, and
# `git tag -a` needs one.
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.test GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.test

here=$(cd "$(dirname "$0")" && pwd)
script="$here/next-version.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
fails=0

# new_repo <name> <tag> — a repo with one tagged commit on main
new_repo() {
  r="$tmp/$1"
  git init -q -b main "$r"
  git -C "$r" -c user.name=t -c user.email=t@example.test commit -q --allow-empty -m "chore: start"
  git -C "$r" tag -a "$2" -m "$2"
}

# commit <repo> <message>
commit() {
  git -C "$1" -c user.name=t -c user.email=t@example.test commit -q --allow-empty -m "$2"
}

# expect <name> <repo> <key=value>... [-- prefix]
expect() {
  name=$1 r=$2; shift 2
  prefix=v
  out=$(bash "$script" "$r" "$prefix" main)
  for kv in "$@"; do
    if ! printf '%s\n' "$out" | grep -qxF -- "$kv"; then
      echo "FAIL $name: want $kv, got:"; printf '%s\n' "$out" | sed 's/^/    /'
      fails=$((fails + 1))
      return
    fi
  done
  echo "ok   $name"
}

new_repo patch v1.4.0
commit "$tmp/patch" "fix(stats): totals no longer double-count"
commit "$tmp/patch" "docs: readme"
expect "fix → patch" "$tmp/patch" current=1.4.0 bump=patch next=1.4.1

new_repo perf v1.4.0
commit "$tmp/perf" "perf: faster list"
expect "perf → patch" "$tmp/perf" bump=patch next=1.4.1

new_repo minor v1.4.0
commit "$tmp/minor" "fix: a"
commit "$tmp/minor" "feat(export): CSV export"
commit "$tmp/minor" "fix: b"
expect "feat wins over fix" "$tmp/minor" bump=minor next=1.5.0

new_repo bang v1.4.0
commit "$tmp/bang" "feat(api)!: drop the v0 routes"
expect "type! → major" "$tmp/bang" bump=major next=2.0.0

new_repo footer v1.4.0
commit "$tmp/footer" "$(printf 'refactor: rename\n\nBREAKING CHANGE: the old name is gone')"
expect "BREAKING CHANGE footer → major" "$tmp/footer" bump=major next=2.0.0

new_repo footer2 v1.4.0
commit "$tmp/footer2" "$(printf 'fix: x\n\nBREAKING-CHANGE: y')"
expect "BREAKING-CHANGE footer → major" "$tmp/footer2" bump=major

new_repo mention v1.4.0
commit "$tmp/mention" "$(printf 'fix: x\n\nThis avoids a BREAKING CHANGE: nothing breaks.')"
expect "mention in a sentence is not a footer" "$tmp/mention" bump=patch next=1.4.1

new_repo none v1.4.0
commit "$tmp/none" "chore: deps"
commit "$tmp/none" "test: more"
expect "nothing release-worthy → none" "$tmp/none" bump=none next=1.4.0 commits=2

new_repo empty v1.4.0
expect "no commits → none" "$tmp/empty" bump=none next=1.4.0 commits=0

new_repo zero v0.3.2
commit "$tmp/zero" "feat: a"
expect "0.y.z feat → z" "$tmp/zero" bump=minor next=0.3.3
commit "$tmp/zero" "feat!: b"
expect "0.y.z breaking → y" "$tmp/zero" bump=major next=0.4.0

new_repo upper v1.0.0
commit "$tmp/upper" "Feat: capital type"
expect "type is case-insensitive" "$tmp/upper" bump=minor

new_repo pre v1.4.0
commit "$tmp/pre" "feat: x"
git -C "$tmp/pre" tag -a v1.5.0-rc.1 -m rc
expect "pre-release tag is not the baseline" "$tmp/pre" tag=v1.4.0 next=1.5.0

new_repo merge v1.4.0
git -C "$tmp/merge" switch -q -c feature
commit "$tmp/merge" "feat: on a branch"
git -C "$tmp/merge" switch -q main
git -C "$tmp/merge" -c user.name=t -c user.email=t@example.test merge -q --no-ff feature -m "Merge branch 'feature' into 'main'"
expect "a merged branch's commits count, the merge does not" "$tmp/merge" bump=minor commits=1

new_repo prefixed api-v2.1.0
commit "$tmp/prefixed" "fix: x"
out=$(bash "$script" "$tmp/prefixed" api-v main)
if printf '%s\n' "$out" | grep -qxF next=2.1.1; then echo "ok   custom prefix"; else echo "FAIL custom prefix: $out"; fails=$((fails + 1)); fi

git init -q -b main "$tmp/notag"
commit "$tmp/notag" "feat: x"
set +e; bash "$script" "$tmp/notag" v main >/dev/null 2>&1; code=$?; set -e
if [ "$code" -eq 2 ]; then echo "ok   no tag → exit 2"; else echo "FAIL no tag: exit $code"; fails=$((fails + 1)); fi

set +e; bash "$script" "$tmp/patch" v nosuchref >/dev/null 2>&1; code=$?; set -e
if [ "$code" -eq 1 ]; then echo "ok   bad ref → exit 1"; else echo "FAIL bad ref: exit $code"; fails=$((fails + 1)); fi

new_repo base v1.0.0
commit "$tmp/base" "feat: released in 1.1.0, not tagged yet"
basec=$(git -C "$tmp/base" rev-parse HEAD)
commit "$tmp/base" "fix: after 1.1.0"
out=$(bash "$script" "$tmp/base" v main 1.1.0 "$basec")
if printf '%s\n' "$out" | grep -qxF next=1.1.1 && printf '%s\n' "$out" | grep -qxF tag=v1.1.0; then echo "ok   base release counts from its commit"; else echo "FAIL base: $out"; fails=$((fails + 1)); fi
set +e; bash "$script" "$tmp/base" v main 1.1 "$basec" >/dev/null 2>&1; code=$?; set -e
if [ "$code" -eq 1 ]; then echo "ok   bad base_version → exit 1"; else echo "FAIL bad base_version: exit $code"; fails=$((fails + 1)); fi
set +e; bash "$script" "$tmp/base" v main 1.1.0 >/dev/null 2>&1; code=$?; set -e
if [ "$code" -eq 1 ]; then echo "ok   base_version without base_commit → exit 1"; else echo "FAIL half base: exit $code"; fails=$((fails + 1)); fi

[ "$fails" -eq 0 ] && echo "all passed" || { echo "$fails failed"; exit 1; }
