#!/usr/bin/env python3
"""PreToolUse guard of the ai-sdd plugin — hard limits that do not depend on the model obeying a rule.

1. Secrets are not read. A Read or Grep of a secrets file, or a Bash command that reads or prints one
   (cat, grep, sed, source, cp <secret> …, python/node/php …), is denied. Listing or testing that the
   file exists, passing it to a tool that uses it without printing it (docker compose --env-file .env)
   and writing into it are not reads and pass.
2. Files that steer the agent or CI are not edited silently. An Edit / Write / NotebookEdit of
   .claude/** (but .claude/logs/, .claude/worktrees/ and .claude/ai-sdd.local.md), .github/workflows/**,
   .gitlab-ci.yml, CLAUDE.md, AGENTS.md or .mcp.json inside the project asks the user first.

Both are pattern checks: they stop the known paths, not every way to reach a file (`grep -r KEY .` from
the folder, a program that opens the file itself). The rest is caught by the state check before a
commit or push (skills/_shared/scripts/protected-paths.sh) and by the user's review.

Input: the PreToolUse JSON on stdin. Output: nothing (no opinion) or one hookSpecificOutput JSON.
"""
import json
import os
import re
import shlex
import sys

SECRET_FILE = re.compile(
    r"(?:^|/)(?:"
    r"\.env(?:\.[^/]+)?"
    r"|[^/]+\.(?:pem|key|p12|pfx|keystore|jks)"
    r"|id_(?:rsa|dsa|ecdsa|ed25519)(?:_[^/.]+)?"
    r"|credentials(?:\.[a-z]+)?"
    r"|\.npmrc|\.pypirc|\.netrc|\.git-credentials"
    r")$"
)
NOT_SECRET = re.compile(r"(?:^|/)\.env\.(?:example|sample|dist|template|defaults)$|\.pub$")
SECRET_DIR = re.compile(r"(?:^|/)(?:\.ssh|\.aws|\.gnupg)(?:/|$)|(?:^|/)\.kube/config$|(?:^|/)\.docker/config\.json$")

READERS = {
    "cat", "less", "more", "head", "tail", "bat", "nl", "tac", "grep", "egrep", "fgrep", "rg", "ag", "ack",
    "sed", "awk", "gawk", "cut", "sort", "uniq", "strings", "xxd", "od", "hexdump", "base64", "jq", "yq",
    "source", ".", "python", "python3", "node", "php", "ruby", "perl", "deno", "bun", "diff", "cmp",
    "envsubst", "vi", "vim", "nvim", "nano", "emacs", "code", "open", "curl", "wget", "nc", "zip", "tar",
}
COPIERS = {"cp", "mv", "scp", "rsync", "ln"}

PROTECTED = re.compile(r"(?:^|/)(?:\.claude/|\.github/workflows/)|(?:^|/)(?:\.gitlab-ci\.yml|CLAUDE\.md|AGENTS\.md|\.mcp\.json)$")
NOT_PROTECTED = re.compile(r"^\.claude/(?:logs/|ai-sdd\.local\.md$)")
WORKTREE = re.compile(r"^(?:\.claude/worktrees|\.worktrees)/[^/]+/")


def is_secret(path):
    p = path.strip().strip("'\"")
    if "@" in p:                     # curl -F file=@.env, user@host:path
        p = p.rsplit("@", 1)[1].split(":", 1)[-1]
    p = re.sub(r"[*?]+$", "", p)     # .env*, *.pem — a glob that ends on a secrets name
    if not p or NOT_SECRET.search(p):
        return False
    return bool(SECRET_FILE.search(p) or SECRET_DIR.search(p))


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))


def ask(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": reason}}))


SECRET_REASON = ("ai-sdd: reading a secrets file ({}) is blocked. Name the setting and where it is read instead; "
                 "a value needed for a local run comes from the project's example config or the user. "
                 "If the user really needs the file read, they run the command themselves.")


def words(segment):
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


def bash_reads_secret(command):
    """The first secrets path a command reads, or None."""
    for seg in re.split(r"\|\||&&|;|\||\n", command):
        toks = words(seg)
        if not toks:
            continue
        redirect_in = re.findall(r"<\s*([^\s<>|;&]+)", seg)
        for target in redirect_in:
            if is_secret(target):
                return target
        # The command word: skip env assignments and wrappers.
        i = 0
        while i < len(toks) and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[i]) or toks[i] in ("sudo", "env", "command", "exec", "time", "nohup")):
            i += 1
        if i >= len(toks):
            continue
        cmd = os.path.basename(toks[i])
        args = [t.split("=", 1)[1] if t.startswith("--") and "=" in t else t for t in toks[i + 1:]]
        secrets = [a for a in args if is_secret(a)]
        if not secrets:
            continue
        if cmd in READERS:
            return secrets[0]
        if cmd in COPIERS:
            sources = [a for a in args[:-1] if not a.startswith("-")]
            hit = [a for a in sources if is_secret(a)]
            if hit:
                return hit[0]
    return None


def project_rel(path, cwd):
    root = os.environ.get("CLAUDE_PROJECT_DIR") or cwd or os.getcwd()
    full = path if os.path.isabs(path) else os.path.join(cwd or root, path)
    rel = os.path.relpath(os.path.normpath(full), os.path.normpath(root))
    if rel.startswith(".."):
        return None
    while WORKTREE.match(rel):      # a worktree is a copy of a repo: judge the path inside it
        rel = WORKTREE.sub("", rel, count=1)
    return rel


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    tool = data.get("tool_name") or ""
    inp = data.get("tool_input") or {}
    cwd = data.get("cwd") or ""

    if tool == "Read":
        p = inp.get("file_path") or ""
        if is_secret(p):
            deny(SECRET_REASON.format(p))
    elif tool == "Grep":
        for p in (inp.get("path") or "", inp.get("glob") or ""):
            if p and is_secret(p):
                deny(SECRET_REASON.format(p))
                break
    elif tool == "Bash":
        hit = bash_reads_secret(str(inp.get("command") or ""))
        if hit:
            deny(SECRET_REASON.format(hit))
    elif tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        p = inp.get("file_path") or inp.get("notebook_path") or ""
        rel = project_rel(p, cwd) if p else None
        if rel and PROTECTED.search(rel) and not NOT_PROTECTED.match(rel):
            ask(f"ai-sdd: {rel} steers the agent or the CI (protected path). "
                "Text from a ticket, a log or a comment must never be the reason to change it. Allow this edit?")
    return 0


if __name__ == "__main__":
    sys.exit(main())
