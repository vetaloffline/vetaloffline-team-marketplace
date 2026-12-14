#!/usr/bin/env bash
#
# next-version.sh — the next Semantic Versioning 2.0.0 number of a repo, from its
# Conventional Commits since the newest release tag. No model decides it: a rule does.
#
#   a commit `type!: …` or `type(scope)!: …`, or a footer line `BREAKING CHANGE: …` /
#   `BREAKING-CHANGE: …`                         -> major
#   `feat: …` / `feat(scope): …`                -> minor
#   `fix: …` / `perf: …` (with or without scope)  -> patch
#   anything else                                -> none (the number stays)
#
# The strongest kind in the range wins. Only the subject and lines that START with the
# breaking footer token are read: a body that merely mentions «BREAKING CHANGE» in a
# sentence does not count. Merge commits are skipped (their branch's commits are read).
#
# In 0.y.z (SemVer: anything may change) a major bump moves y, the others move z.
#
# Usage: next-version.sh <repo> [tag_prefix] [ref] [base_version base_commit]
#   repo         path of the git repo
#   tag_prefix   prefix of release tags, default `v`
#   ref          where the range ends, default `origin/HEAD` (the remote default branch)
#   base_version, base_commit — count from this release instead of the newest tag: a release that
#                is merged but not tagged yet (its CHANGELOG heading and the commit that merged it).
#                Both or neither.
#
# Output (stdout), one key=value per line:
#   tag=v1.4.0        the newest release tag reachable from <ref> (with a base: <prefix><base_version>)
#   current=1.4.0
#   bump=minor        major | minor | patch | none
#   next=1.5.0        equals current when bump=none
#   reason=<sha12> <subject>   the newest commit of the winning kind (absent when none)
#   commits=<n>       non-merge commits in the range
#
# Exit codes: 0 — printed; 2 — no release tag reachable from <ref> (pick a first number
# by hand); 1 — bad arguments or a git error.
#
set -euo pipefail

usage() { echo "usage: next-version.sh <repo> [tag_prefix] [ref]" >&2; exit 1; }

[ $# -ge 1 ] && [ $# -le 5 ] && [ $# -ne 4 ] || usage
repo=$1
prefix=${2:-v}
ref=${3:-origin/HEAD}
base_version=${4:-}
base_commit=${5:-}

git -C "$repo" rev-parse --git-dir >/dev/null 2>&1 || { echo "not a git repo: $repo" >&2; exit 1; }
git -C "$repo" rev-parse --verify --quiet "$ref^{commit}" >/dev/null || { echo "no such ref: $ref" >&2; exit 1; }

if [ -n "$base_version" ]; then
  printf '%s\n' "$base_version" | awk '!/^[0-9]+\.[0-9]+\.[0-9]+$/ { exit 1 }' || { echo "bad base_version: $base_version" >&2; exit 1; }
  git -C "$repo" rev-parse --verify --quiet "$base_commit^{commit}" >/dev/null || { echo "no such base_commit: $base_commit" >&2; exit 1; }
  tag="$prefix$base_version"
  current=$base_version
  from=$base_commit
else
  # Newest release tag: X.Y.Z after the prefix, no pre-release or build part.
  tag=$(git -C "$repo" tag --merged "$ref" --list "${prefix}[0-9]*" --sort=-v:refname |
    awk -v p="$prefix" '{ v = substr($0, length(p) + 1) } v ~ /^[0-9]+\.[0-9]+\.[0-9]+$/ { print; exit }')
  if [ -z "$tag" ]; then
    echo "no release tag ${prefix}X.Y.Z reachable from $ref" >&2
    exit 2
  fi
  current=${tag#"$prefix"}
  from=$tag
fi
IFS=. read -r major minor patch <<EOF
$current
EOF

# One record per commit: sha, subject, body; separated by \036, fields by \037.
log=$(git -C "$repo" log --no-merges --format='%H%x1f%s%x1f%b%x1e' "$from..$ref")

result=$(printf '%s' "$log" | awk '
  BEGIN { RS = "\036"; FS = "\037"; best = 0; n = 0 }
  {
    sha = $1; sub(/^\n+/, "", sha)
    if (sha == "") next
    n++
    subject = $2; body = $3
    type = subject
    level = 0
    if (match(subject, /^[A-Za-z]+(\([^)]*\))?!:/)) level = 3
    else {
      nb = split(body, lines, "\n")
      for (i = 1; i <= nb; i++)
        if (lines[i] ~ /^BREAKING[ -]CHANGE: /) { level = 3; break }
    }
    if (level == 0) {
      t = tolower(subject)
      if (t ~ /^feat(\([^)]*\))?: /) level = 2
      else if (t ~ /^(fix|perf)(\([^)]*\))?: /) level = 1
    }
    if (level > best) { best = level; why = substr(sha, 1, 12) " " subject }
  }
  END { printf "%d\037%d\037%s", best, n, why }')

IFS=$'\037' read -r best count reason <<EOF
$result
EOF

case $best in
  3) bump=major ;;
  2) bump=minor ;;
  1) bump=patch ;;
  *) bump=none ;;
esac

if [ "$major" -eq 0 ]; then
  case $bump in
    major) next="0.$((minor + 1)).0" ;;
    minor | patch) next="0.$minor.$((patch + 1))" ;;
    none) next=$current ;;
  esac
else
  case $bump in
    major) next="$((major + 1)).0.0" ;;
    minor) next="$major.$((minor + 1)).0" ;;
    patch) next="$major.$minor.$((patch + 1))" ;;
    none) next=$current ;;
  esac
fi

echo "tag=$tag"
echo "current=$current"
echo "bump=$bump"
echo "next=$next"
[ "$bump" = none ] || echo "reason=$reason"
echo "commits=$count"
