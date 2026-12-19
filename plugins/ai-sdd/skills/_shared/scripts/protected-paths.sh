#!/usr/bin/env bash
# protected-paths.sh — the state check before a commit or a push: which changed files steer the agent or
# the CI, or hold secrets. It reads git, not what an agent says it did.
#
#   protected-paths.sh <repo dir> <base ref>
#
# Looks at the commits <base ref>...HEAD and at what is staged or modified in the working tree.
# Protected: .claude/** (but .claude/logs/, .claude/worktrees/, .claude/ai-sdd.local.md),
# .github/workflows/**, .gitlab-ci.yml, CLAUDE.md, AGENTS.md, .mcp.json at any depth, and secrets files
# (.env and .env.* but the example / sample / dist / template ones, *.pem, *.key, *.p12, *.pfx,
# *.keystore, *.jks, id_rsa / id_ed25519 …, credentials*).
# Exit 0 — none (prints nothing); 1 — some (prints one path per line); 2 — usage or git error.
set -u
[ $# -eq 2 ] || { echo "usage: protected-paths.sh <repo dir> <base ref>" >&2; exit 2; }
repo=$1; base=$2
git -C "$repo" rev-parse --git-dir >/dev/null 2>&1 || { echo "not a git repo: $repo" >&2; exit 2; }
git -C "$repo" rev-parse --verify --quiet "$base" >/dev/null || { echo "unknown base ref: $base" >&2; exit 2; }
files=$({
  git -C "$repo" diff --name-only "$base...HEAD"
  git -C "$repo" diff --name-only --cached
  git -C "$repo" diff --name-only
  git -C "$repo" ls-files --others --exclude-standard
} | sort -u)
hits=$(printf '%s\n' "$files" \
  | grep -E '(^|/)(\.claude/|\.github/workflows/)|(^|/)(\.gitlab-ci\.yml|CLAUDE\.md|AGENTS\.md|\.mcp\.json)$|(^|/)\.env(\.[^/]+)?$|\.(pem|key|p12|pfx|keystore|jks)$|(^|/)id_(rsa|dsa|ecdsa|ed25519)[^/.]*$|(^|/)credentials(\.[a-z]+)?$' \
  | grep -vE '(^|/)\.claude/(logs/|worktrees/|ai-sdd\.local\.md$)|(^|/)\.env\.(example|sample|dist|template|defaults)$')
[ -z "$hits" ] && exit 0
printf '%s\n' "$hits"
exit 1
