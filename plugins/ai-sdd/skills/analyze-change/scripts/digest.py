#!/usr/bin/env python3
"""Digest of the Claude Code sessions that worked on one ai-sdd change.

Finds every session transcript under the projects folder (default ~/.claude/projects) whose text
mentions the change id, and writes one short markdown digest per session plus an index:
skills run, prompts the user typed, questions asked and answered, agents and teammates spawned,
who messaged whom, tool errors, blocks (hooks, permissions), interrupts, git commits, time and cost.
When the session ran with Claude Code's debug logging (`claude --debug`, `/debug`), its log
(<debug dir>/<session>.txt; the dir is $CLAUDE_CODE_DEBUG_LOGS_DIR or ~/.claude/debug) adds the
environment side: [ERROR] and [WARN] lines and hooks that finished with a non-zero status.
Every item carries its evidence as <transcript>:<line> so a reader can open the exact spot.
Strings that look like secrets are masked. The transcript format is Claude Code's own and is not
documented: unknown entries are skipped, never fatal.

Usage: digest.py --change <id> --out <dir> [--projects-dir <dir>] [--debug-dir <dir>] [--session <id> ...]
Exit 0 with the index path on stdout; exit 1 when no session mentions the change.
"""
import argparse
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime

SECRET_PATTERNS = [
    re.compile(r"sk-(?:ant-)?[A-Za-z0-9_\-]{16,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"glpat-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"xox[abprs]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key)\b(\s*[=:]\s*)(\"[^\"]+\"|'[^']+'|\S+)"),
]


def mask(text):
    if not isinstance(text, str):
        text = json.dumps(text, ensure_ascii=False)
    for p in SECRET_PATTERNS:
        if p.groups >= 3:
            text = p.sub(lambda m: m.group(1) + m.group(2) + "***", text)
        else:
            text = p.sub("***", text)
    return text


def short(text, n=200):
    text = mask(text).replace("\n", " ").strip()
    return text if len(text) <= n else text[: n - 1] + "…"


def ts(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def read_jsonl(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield no, json.loads(line)
            except Exception:
                continue


def blocks(entry):
    m = entry.get("message")
    if isinstance(m, dict):
        c = m.get("content")
        if isinstance(c, list):
            return [b for b in c if isinstance(b, dict)]
        if isinstance(c, str):
            return [{"type": "text", "text": c}]
    return []


DEBUG_LINE = re.compile(r"^(\S+) \[([A-Z]+)\] (.*)$")
HOOK_FAILED = re.compile(r"Hooks: .*finished with status [1-9]")
DEBUG_ROWS = 60


def debug_problems(path):
    """Errors, warnings and failed hooks of one debug log, grouped by their (masked) text."""
    seen = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for no, raw in enumerate(f, 1):
            m = DEBUG_LINE.match(raw.rstrip("\n"))
            if not m:
                continue
            when, level, msg = m.groups()
            if level in ("ERROR", "WARN", "WARNING"):
                kind = level
            elif HOOK_FAILED.search(msg):
                kind = "HOOK"
            else:
                continue
            key = short(msg, 240)
            if key in seen:
                seen[key][2] += 1
            else:
                seen[key] = [when, kind, 1, no]
    return seen


BLOCK_RE = re.compile(r"(?i)(permission[^.\n]{0,40}denied|denied by|requires confirmation|hook \w+:\w+ (?:blocked|requires)|was blocked)")


class Actor:
    def __init__(self, label, path):
        self.label, self.path = label, path
        self.events = []          # (time, kind, text, evidence)
        self.errors = []
        self.blocks = []
        self.sent = Counter()     # to -> n
        self.sent_samples = defaultdict(list)
        self.tokens = Counter()   # model -> output tokens
        self.first = self.last = None

    def ev(self, when, kind, text, line):
        self.events.append((when or "", kind, text, f"{os.path.basename(self.path)}:{line}"))


def scan(actor, is_lead):
    names = {}
    for no, e in read_jsonl(actor.path):
        when = e.get("timestamp")
        if when:
            actor.first = actor.first or when
            actor.last = when
        etype = e.get("type")
        if etype == "cost-state" and is_lead:
            actor.cost = e
        if etype not in ("assistant", "user"):
            continue          # service copies of the same message (api-request, data-flow …) would double every event
        if etype == "assistant":
            m = e.get("message") or {}
            u = m.get("usage") or {}
            actor.tokens[m.get("model", "?")] += int(u.get("output_tokens") or 0)
        if etype == "user" and is_lead:
            origin = (e.get("origin") or {}).get("kind")
            for b in blocks(e):
                t = b.get("text") if b.get("type") == "text" else None
                if origin == "human" and t:
                    cmd = re.search(r"<command-name>(.*?)</command-name>.*?<command-args>(.*?)</command-args>", t, re.S)
                    actor.ev(when, "prompt", short(f"{cmd.group(1)} {cmd.group(2)}" if cmd else t), no)
                if t and "[Request interrupted by user" in t:
                    actor.ev(when, "interrupt", "the user interrupted", no)
                if t and "idle_notification" in t:
                    who = re.search(r'teammate_id="([^"]+)"', t)
                    actor.ev(when, "idle", f"{who.group(1) if who else '?'} went idle", no)
        for b in blocks(e):
            bt = b.get("type")
            if bt == "tool_use":
                name, inp = b.get("name"), b.get("input") or {}
                names[b.get("id")] = name
                if name == "Skill":
                    actor.ev(when, "skill", short(f"{inp.get('skill')} {inp.get('args') or ''}", 160), no)
                elif name == "Agent":
                    who = inp.get("name") or "(subagent)"
                    actor.ev(when, "spawn", short(f"{who} · {inp.get('subagent_type') or 'general'} · {inp.get('description') or ''}", 160), no)
                elif name == "SendMessage":
                    to = str(inp.get("to"))
                    msg = inp.get("message")
                    kind = msg.get("type") if isinstance(msg, dict) else None
                    actor.sent[to] += 1
                    text = inp.get("summary") or (kind or msg)
                    if len(actor.sent_samples[to]) < 3:
                        actor.sent_samples[to].append(short(text, 140))
                    actor.ev(when, "message", short(f"→ {to}: {text}", 180), no)
                elif name == "AskUserQuestion":
                    qs = [q.get("question", "") for q in inp.get("questions") or []]
                    actor.ev(when, "ask", short(" | ".join(qs), 300), no)
                elif name == "Bash":
                    cmd = str(inp.get("command") or "")
                    if re.search(r"\bgit\b[^|;&]*\bcommit\b", cmd):
                        m = re.search(r"-m\s+([\"'])(.+?)\1", cmd)
                        actor.ev(when, "commit", short(m.group(2) if m else cmd, 140), no)
            elif bt == "tool_result":
                content = b.get("content")
                text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
                tool = names.get(b.get("tool_use_id"), "?")
                if tool == "AskUserQuestion":
                    tur = e.get("toolUseResult") or {}
                    ans = tur.get("answers") if isinstance(tur, dict) else None
                    actor.ev(when, "answer", short(json.dumps(ans, ensure_ascii=False) if ans else text, 300), no)
                if BLOCK_RE.search(text or ""):
                    actor.blocks.append((when or "", tool, short(text, 200), f"{os.path.basename(actor.path)}:{no}"))
                elif b.get("is_error"):
                    actor.errors.append((when or "", tool, short(text, 200), f"{os.path.basename(actor.path)}:{no}"))


def duration(a, b):
    x, y = ts(a or ""), ts(b or "")
    if not x or not y:
        return "?"
    s = int((y - x).total_seconds())
    return f"{s // 60}m {s % 60}s"


def session_digest(path, change, out, debug_dir):
    sid = os.path.basename(path)[:-6]
    lead = Actor("lead", path)
    lead.cost = None
    scan(lead, True)
    subs = []
    for sp in sorted(glob.glob(os.path.join(path[:-6], "subagents", "*.jsonl"))):
        meta = {}
        mp = sp[:-6] + ".meta.json"
        if os.path.exists(mp):
            try:
                meta = json.load(open(mp))
            except Exception:
                pass
        label = meta.get("name") or meta.get("description") or os.path.basename(sp)[:-6]
        a = Actor(label, sp)
        a.meta = meta
        scan(a, False)
        subs.append(a)

    L = [f"# Session {sid}", "",
         f"- transcript: `{path}`",
         f"- change: `{change}`",
         f"- from {lead.first} to {lead.last} ({duration(lead.first, lead.last)})"]
    if lead.cost:
        L.append(f"- cost (Claude Code's own estimate): ${lead.cost.get('totalCostUSD', 0):.2f}")
    L += ["", "## Timeline (lead)", "", "| time | kind | what | evidence |", "|---|---|---|---|"]
    for when, kind, text, evid in lead.events:
        L.append(f"| {when[11:19]} | {kind} | {text.replace('|', '/')} | {evid} |")
    L += ["", "## Agents and teammates", "",
          "| name | type | model | team | first → last | output tokens | sent messages | errors | blocks |",
          "|---|---|---|---|---|---|---|---|---|"]
    for a in subs:
        m = getattr(a, "meta", {})
        sent = ", ".join(f"{k}×{v}" for k, v in a.sent.items()) or "—"
        L.append(f"| {a.label} | {m.get('spawnedAgentType') or m.get('agentType') or '?'} | {m.get('model', '?')} | "
                 f"{'yes' if m.get('teamName') else 'no'} | {(a.first or '')[11:19]} → {(a.last or '')[11:19]} | "
                 f"{sum(a.tokens.values())} | {sent} | {len(a.errors)} | {len(a.blocks)} |")
    L += ["", "## Who messaged whom", "", "| from → to | messages | samples |", "|---|---|---|"]
    for a in [lead] + subs:
        for to, n in a.sent.items():
            L.append(f"| {a.label} → {to} | {n} | {' / '.join(s.replace('|', '/') for s in a.sent_samples[to])} |")
    L += ["", "## Teammate messages to each other (not via the lead)", ""]
    peer = [(a.label, to, n) for a in subs for to, n in a.sent.items() if to not in ("team-lead", "lead", "main")]
    L += [f"- {f} → {t}: {n}" for f, t, n in peer] or ["- none"]
    L += ["", "## Errors", ""]
    errs = [(a.label,) + x for a in [lead] + subs for x in a.errors]
    L += [f"- {who} · {when[11:19]} · {tool}: {text} ({ev})" for who, when, tool, text, ev in errs] or ["- none"]
    L += ["", "## Blocks (hooks, permissions)", ""]
    bl = [(a.label,) + x for a in [lead] + subs for x in a.blocks]
    L += [f"- {who} · {when[11:19]} · {tool}: {text} ({ev})" for who, when, tool, text, ev in bl] or ["- none"]
    L += ["", "## Debug log (Claude Code — the environment side)", ""]
    dpath = os.path.join(debug_dir, sid + ".txt")
    debug = None
    if os.path.isfile(dpath):
        debug = debug_problems(dpath)
        L.append(f"- log: `{dpath}`")
        if debug:
            L += ["", "| first seen | level | message | times | evidence |", "|---|---|---|---|---|"]
            for key, (when, kind, n, no) in list(debug.items())[:DEBUG_ROWS]:
                L.append(f"| {when[11:19]} | {kind} | {key.replace('|', '/')} | ×{n} | {sid}.txt:{no} |")
            if len(debug) > DEBUG_ROWS:
                L.append(f"\n- … {len(debug) - DEBUG_ROWS} more distinct lines in the log")
        else:
            L.append("- no errors, warnings or failed hooks in it")
    else:
        L.append("- no debug log for this session (it ran without `--debug` or `/debug`, the log went to a "
                 "`--debug-file` path, or it was removed)")
    L += ["", "## Subagent events", ""]
    for a in subs:
        interesting = [x for x in a.events if x[1] in ("message", "commit", "spawn", "ask", "skill")]
        if interesting:
            L.append(f"### {a.label}")
            L += [f"- {w[11:19]} {k}: {t} ({ev})" for w, k, t, ev in interesting[:40]]
            L.append("")
    name = f"digest-{sid}.md"
    with open(os.path.join(out, name), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    return name, lead, subs, debug


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--change", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--projects-dir", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--debug-dir", default=os.environ.get("CLAUDE_CODE_DEBUG_LOGS_DIR")
                    or os.path.expanduser("~/.claude/debug"))
    ap.add_argument("--session", action="append", default=[])
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    found = []
    for p in sorted(glob.glob(os.path.join(args.projects_dir, "*", "*.jsonl"))):
        sid = os.path.basename(p)[:-6]
        if args.session and sid not in args.session:
            continue
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                if args.change in f.read():
                    found.append(p)
        except OSError:
            continue
    if not found:
        print(f"no session under {args.projects_dir} mentions {args.change}", file=sys.stderr)
        return 1
    rows = []
    for p in found:
        name, lead, subs, debug = session_digest(p, args.change, args.out, args.debug_dir)
        dlog = "—" if debug is None else (f"{sum(v[2] for v in debug.values())} ({len(debug)} distinct)" if debug else "0")
        cost = f"${lead.cost.get('totalCostUSD', 0):.2f}" if lead.cost else "?"
        ran = sorted({t.split()[0] for w, k, t, e in lead.events
                      if (k == "skill") or (k == "prompt" and t.startswith("/"))})
        aisdd = "yes" if any("ai-sdd:" in r for r in ran) else "no — only mentions the change"
        rows.append(f"| [{name}]({name}) | {lead.first} | {duration(lead.first, lead.last)} | {len(subs)} | "
                    f"{', '.join(ran) or '—'} | {aisdd} | {dlog} | {cost} |")
    index = os.path.join(args.out, "index.md")
    with open(index, "w", encoding="utf-8") as f:
        f.write(f"# Sessions of {args.change}\n\n| digest | started | duration | agents | skills and slash commands | ran an ai-sdd skill | debug log: errors, warnings, failed hooks | cost |\n|---|---|---|---|---|---|---|---|\n")
        f.write("\n".join(rows) + "\n")
    print(index)
    return 0


if __name__ == "__main__":
    sys.exit(main())
