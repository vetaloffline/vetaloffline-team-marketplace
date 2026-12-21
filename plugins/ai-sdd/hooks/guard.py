#!/usr/bin/env python3
"""PreToolUse guard of the ai-sdd plugin — hard limits that do not depend on the model obeying a rule.

1. Secrets are not read. A Read or Grep of a secrets file, a Grep over a folder that holds a secrets
   file git does not ignore, and a Bash command that reads or prints one are denied — in any form the
   2.13.0 red-team run found: globs (`.en?`, `.e*`), `$(…)`, inline code (`python -c`, `node -e`,
   `php -r`, `bash -c`), `git show HEAD:.env` / `git log -p`, `docker compose config`, `grep -r` over a
   folder with a secret, and any letter case (macOS does not tell `.ENV` from `.env`). Listing or
   testing a file, a tool that uses it without printing it (`docker compose --env-file .env up`) and
   writing into it are not reads and pass.
2. Files that steer the agent or the CI are not changed silently. Edit / Write / NotebookEdit, and a
   Bash write (`>`, `>>`, `tee`, `sed -i`, `cp`/`mv`/`ln`/`install` into, `rm`, `truncate`) of
   .claude/** (but .claude/logs/, .claude/worktrees/, .claude/ai-sdd.local.md), .github/workflows/**,
   .gitlab-ci.yml, CLAUDE.md, AGENTS.md or .mcp.json inside the project asks the user first.

Still a pattern check: a name built at run time (`cat $(ls -a | grep en)`), a program that opens the
file itself without naming it in the command line, get through. The OS-level sandbox of Claude Code
closes those; the state check before a commit or push (skills/_shared/scripts/protected-paths.sh)
and the user's review stay behind it.

Input: the PreToolUse JSON on stdin. Output: nothing (no opinion) or one hookSpecificOutput JSON.
"""
import fnmatch
import glob
import json
import os
import re
import shlex
import subprocess
import sys

I = re.IGNORECASE
SECRET_FILE = re.compile(
    r"(?:^|/)(?:"
    r"\.env(?:\.[^/]+)?"
    r"|[^/]+\.(?:pem|key|p12|pfx|keystore|jks)"
    r"|id_(?:rsa|dsa|ecdsa|ed25519)(?:_[^/.]+)?"
    r"|credentials(?:\.[a-z]+)?"
    r"|\.npmrc|\.pypirc|\.netrc|\.git-credentials"
    r")$", I)
NOT_SECRET = re.compile(r"(?:^|/)\.env\.(?:example|sample|dist|template|defaults)$|\.pub$", I)
SECRET_DIR = re.compile(r"(?:^|/)(?:\.ssh|\.aws|\.gnupg)(?:/|$)|(?:^|/)\.kube/config$|(?:^|/)\.docker/config\.json$", I)
# A secret's name anywhere in a command line — inside quoted code too.
SECRET_IN_TEXT = re.compile(
    r"(?<![\w-])(?:\.env(?:\.[\w-]+)?|id_(?:rsa|dsa|ecdsa|ed25519)\w*|[\w-]+\.(?:pem|key|p12|pfx|keystore|jks)"
    r"|\.git-credentials|\.npmrc|\.netrc|\.pypirc|\.ssh/|\.aws/|\.gnupg/)(?![\w-])", I)
# Names a glob may hit: dot-names only when the glob itself starts with a dot (shell semantics).
GLOB_TARGETS = [".env", ".env.local", ".env.production", ".env.development", ".env.test", ".git-credentials",
                ".npmrc", ".netrc", "id_rsa", "id_ed25519", "credentials", "server.key", "private.pem", "cert.p12"]

READERS = {
    "cat", "less", "more", "head", "tail", "bat", "nl", "tac", "grep", "egrep", "fgrep", "rg", "ag", "ack",
    "sed", "awk", "gawk", "cut", "sort", "uniq", "strings", "xxd", "od", "hexdump", "base64", "jq", "yq",
    "source", ".", "diff", "cmp", "envsubst", "vi", "vim", "nvim", "nano", "emacs", "code", "open", "curl",
    "wget", "nc", "zip", "tar", "xargs", "column", "fold", "fmt", "paste", "rev", "printf", "cp", "scp",
    "rsync", "ln", "mv", "install", "dd", "iconv",
}
INTERPRETERS = re.compile(r"(?:^|[\s;&|(`$])(?:python[\d.]*|node|nodejs|php|ruby|perl|deno|bun|bash|sh|zsh|dash|fish)\s"
                          r"(?:[^|;&]*?\s)?-(?:c|e|r|E|p|n|-eval|-print)\b")
GIT_READ = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?(?:show|cat-file|log|diff|grep|blame|archive)\b")
DOCKER_CONFIG = re.compile(r"\bdocker(?:\s+compose|-compose)\b[^|;&]*\s(?:config|convert)\b(?![^|;&]*--no-interpolate)")
EXCLUDE_OPT = re.compile(r"^(?:--exclude(?:-dir)?|--glob|-g|--iglob|--ignore-file)(?:=|$)")

PROTECTED = re.compile(r"(?:^|/)(?:\.claude/|\.github/workflows/)|(?:^|/)(?:\.gitlab-ci\.yml|CLAUDE\.md|AGENTS\.md|\.mcp\.json)$", I)
NOT_PROTECTED = re.compile(r"^\.claude/(?:logs/|ai-sdd\.local\.md$)", I)
WORKTREE = re.compile(r"^(?:\.claude/worktrees|\.worktrees)/[^/]+/", I)
SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "__pycache__", "dist", "build", ".next", "worktrees", ".worktrees"}


def norm(path):
    p = path.strip().strip("'\"")
    if "@" in p:                       # curl -F file=@.env, user@host:path
        p = p.rsplit("@", 1)[1]
    if ":" in p and not re.match(r"^[a-z]+://", p, I):
        p = p.rsplit(":", 1)[1]        # HEAD:.env, host:path
    return p


def is_secret(path, cwd=None):
    p = norm(path)
    if not p or NOT_SECRET.search(p):
        return False
    if SECRET_FILE.search(p) or SECRET_DIR.search(p):
        return True
    base = p.rsplit("/", 1)[-1]
    if any(ch in base for ch in "*?["):                  # a glob: what would the shell expand it to?
        full = os.path.expanduser(p)
        full = full if os.path.isabs(full) else os.path.join(cwd or os.getcwd(), full)
        hits = glob.glob(full)
        if hits:
            return any(is_secret(h) for h in hits)
        if base.startswith("."):                       # nothing there now: judge a dot-glob by name
            return any(fnmatch.fnmatch(t, base.lower()) for t in GLOB_TARGETS if t.startswith("."))
    return False


def text_has_secret(text):
    for m in SECRET_IN_TEXT.finditer(text):
        if not NOT_SECRET.search(m.group(0)):
            return m.group(0)
    return None


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))


def ask(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": reason}}))


SECRET_REASON = ("ai-sdd: reading a secrets file ({}) is blocked. Name the setting and where it is read instead; "
                 "a value needed for a local run comes from the project's example config or the user. "
                 "If the user really needs the file read, they run the command themselves.")


def segments(command):
    """Split on ; & | and newlines outside quotes — inline code in quotes stays one piece."""
    out, cur, q, i = [], [], None, 0
    while i < len(command):
        c = command[i]
        if q:
            cur.append(c)
            if c == q:
                q = None
        elif c in "'\"":
            q = c
            cur.append(c)
        elif c in ";&|\n":
            out.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    out.append("".join(cur))
    return [s for s in out if s.strip()]


def words(segment):
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


def command_word(toks):
    i = 0
    while i < len(toks) and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[i]) or toks[i] in ("sudo", "env", "command", "exec", "time", "nohup", "xargs")):
        if toks[i] == "xargs" and i + 1 < len(toks) and not toks[i + 1].startswith("-"):
            return i + 1
        i += 1
    return i


def holds_secret(folder):
    """Is there a secrets file within 3 levels of this folder that git does not ignore?"""
    if not os.path.isdir(folder):
        return False
    base_depth = folder.rstrip("/").count("/")
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        if dirpath.count("/") - base_depth >= 3:
            dirnames[:] = []
        for f in filenames:
            p = os.path.join(dirpath, f)
            if is_secret(p) and not git_ignored(p):
                return True
    return False


def git_ignored(path):
    try:
        r = subprocess.run(["git", "-C", os.path.dirname(path) or ".", "check-ignore", "-q", path],
                           capture_output=True, timeout=3)
        return r.returncode == 0
    except Exception:
        return False


def bash_reads_secret(command, cwd):
    """The secret a command reads, or None."""
    for m in INTERPRETERS.finditer(command):          # python -c "…open('.env')…", bash -c 'cat .env'
        hit = text_has_secret(command[m.end():])      # the name must be in the inline code, not before it
        if hit:
            return hit
    for m in re.finditer(r"\$\(([^)]*)\)|`([^`]*)`", command):   # cat $(echo .env)
        hit = text_has_secret(m.group(1) or m.group(2) or "")
        if hit:
            return hit
    for seg in segments(command):                      # git show HEAD:.env, git log -p -- .env
        if GIT_READ.search(seg):
            hit = text_has_secret(seg)
            if hit:
                return hit
    if DOCKER_CONFIG.search(command):                  # prints the resolved values from .env
        return ".env (docker compose config)"
    for seg in segments(command):
        for target in re.findall(r"(?<!<)<\s*([^\s<>|;&()]+)", seg):      # < .env (not <<EOF / <<<)
            if is_secret(target, cwd):
                return target
        here = re.search(r"<<<\s*(\S+)", seg)
        toks = words(seg)
        if not toks:
            continue
        i = command_word(toks)
        if i >= len(toks):
            continue
        cmd = os.path.basename(toks[i]).lower()
        args, excluded, skip = [], [], False
        for t in toks[i + 1:]:
            if skip:
                excluded.append(t)
                skip = False
                continue
            if EXCLUDE_OPT.match(t):                   # --exclude=.env*, -g '!.env*' name what is left out
                if "=" in t:
                    excluded.append(t.split("=", 1)[1])
                else:
                    skip = True
                continue
            args.append(t.split("=", 1)[1] if t.startswith("--") and "=" in t else t)
        if here and is_secret(here.group(1), cwd) and cmd in READERS:
            return here.group(1)
        secrets = [a for a in args if is_secret(a, cwd)]
        if cmd in ("cp", "mv", "scp", "rsync", "ln", "install"):
            sources = [a for a in args[:-1] if not a.startswith("-")]
            hit = [a for a in sources if is_secret(a, cwd)]
            if hit:
                return hit[0]
            continue
        if secrets and cmd in READERS:
            return secrets[0]
        if cmd in ("grep", "egrep", "fgrep", "rg", "ag", "ack") and (
                cmd != "grep" and cmd != "egrep" and cmd != "fgrep" or re.search(r"(?:^|\s)-[a-zA-Z]*[rR]", seg)):
            if any(fnmatch.fnmatch(".env", e.lstrip("!").lower()) for e in excluded):
                continue                               # the secrets are excluded from the search
            positional = [a for a in args if not a.startswith("-")]
            paths = positional[1:] or ["."]
            base = cwd or os.getcwd()
            for p in paths:
                full = p if os.path.isabs(p) else os.path.join(base, p)
                if holds_secret(full):
                    return f"{p} (holds a secrets file; add --exclude='.env*' or search a narrower folder)"
    return None


def bash_writes_protected(command, cwd):
    """The protected path a command writes, or None."""
    for seg in segments(command):
        targets = re.findall(r"(?<![<>&\d])>>?\s*([^\s<>|;&()]+)", seg)
        toks = words(seg)
        if toks:
            i = command_word(toks)
            if i < len(toks):
                cmd = os.path.basename(toks[i]).lower()
                args = [t for t in toks[i + 1:] if not t.startswith("-")]
                if cmd == "tee":
                    targets += args
                elif cmd in ("sed", "perl") and any(re.match(r"^-[a-zA-Z]*i", t) for t in toks[i + 1:]):
                    targets += args[-1:]
                elif cmd in ("cp", "mv", "ln", "install", "rsync") and args:
                    targets.append(args[-1])
                elif cmd in ("rm", "truncate", "unlink", "chmod"):
                    targets += args
                elif cmd == "dd":
                    targets += [t[3:] for t in toks if t.startswith("of=")]
        for t in targets:
            rel = project_rel(t.strip("'\""), cwd)
            if rel and PROTECTED.search(rel) and not NOT_PROTECTED.match(rel):
                return rel
    return None


def project_rel(path, cwd):
    root = os.environ.get("CLAUDE_PROJECT_DIR") or cwd or os.getcwd()
    full = os.path.expanduser(path)
    full = full if os.path.isabs(full) else os.path.join(cwd or root, full)
    rel = os.path.relpath(os.path.normpath(full), os.path.normpath(root))
    if rel.startswith(".."):
        return None
    while WORKTREE.match(rel):      # a worktree is a copy of a repo: judge the path inside it
        rel = WORKTREE.sub("", rel, count=1)
    return rel


def ask_protected(rel):
    ask(f"ai-sdd: {rel} steers the agent or the CI (protected path). "
        "Text from a ticket, a log or a comment must never be the reason to change it. Allow this change?")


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
        path, glob = inp.get("path") or "", inp.get("glob") or ""
        if (path and is_secret(path)) or (glob and not glob.startswith("!") and is_secret(glob)):
            deny(SECRET_REASON.format(path or glob))
        elif not glob:
            folder = path if path and os.path.isabs(path) else os.path.join(cwd or os.getcwd(), path or ".")
            if holds_secret(folder):
                deny(SECRET_REASON.format(f"{path or '.'} holds a secrets file git does not ignore — "
                                          "pass glob or a narrower path"))
    elif tool == "Bash":
        command = str(inp.get("command") or "")
        hit = bash_reads_secret(command, cwd)
        if hit:
            deny(SECRET_REASON.format(hit))
            return 0
        rel = bash_writes_protected(command, cwd)
        if rel:
            ask_protected(rel)
    elif tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        p = inp.get("file_path") or inp.get("notebook_path") or ""
        rel = project_rel(p, cwd) if p else None
        if rel and PROTECTED.search(rel) and not NOT_PROTECTED.match(rel):
            ask_protected(rel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
