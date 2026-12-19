#!/usr/bin/env python3
"""test-digest.py — checks digest.py on a throwaway projects folder. Run: python3 test-digest.py"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "digest.py")
CHANGE = "2026-12-01-feature-demo"
fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1


def entry(kind, when, content, **extra):
    e = {"type": kind, "timestamp": when, "message": {"role": kind, "content": content}}
    e.update(extra)
    return json.dumps(e, ensure_ascii=False)


def tool_use(i, name, inp):
    return {"type": "tool_use", "id": i, "name": name, "input": inp}


def tool_result(i, text, err=False):
    return {"type": "tool_result", "tool_use_id": i, "content": text, "is_error": err}


with tempfile.TemporaryDirectory() as tmp:
    proj = os.path.join(tmp, "projects", "-tmp-demo")
    sid = "11111111-aaaa"
    os.makedirs(os.path.join(proj, sid, "subagents"))
    lead = [
        entry("user", "2026-12-01T10:00:00Z",
              f"<command-name>/ai-sdd:deliver</command-name>\n<command-args>{CHANGE}</command-args>",
              origin={"kind": "human"}),
        entry("assistant", "2026-12-01T10:00:05Z", [tool_use("t1", "Agent", {
            "name": "test-author-1", "subagent_type": "ai-sdd:test-author", "description": "RED for T1"})]),
        entry("assistant", "2026-12-01T10:01:00Z", [tool_use("t2", "AskUserQuestion", {
            "questions": [{"question": "What does slugify return for an empty title?"}]})]),
        entry("user", "2026-12-01T10:01:30Z", [tool_result("t2", "answered")],
              toolUseResult={"answers": {"What does slugify return for an empty title?": "Add AC: empty string"}}),
        entry("assistant", "2026-12-01T10:02:00Z", [tool_use("t3", "Bash", {
            "command": "git -C /x commit -m 'feat(demo): slugify' -m 'SDLC-Task: T1'"})]),
        entry("assistant", "2026-12-01T10:03:00Z", [tool_use("t4", "Bash", {"command": "ls nope"})]),
        entry("user", "2026-12-01T10:03:01Z", [tool_result("t4", "Exit code 1 ls: nope: No such file", True)]),
        entry("assistant", "2026-12-01T10:04:00Z", [tool_use("t5", "Bash", {"command": "rm -rf $S"})]),
        entry("user", "2026-12-01T10:04:01Z", [tool_result("t5", "Hook PreToolUse:Bash requires confirmation for this command")]),
        entry("assistant", "2026-12-01T10:05:00Z", [tool_use("t6", "SendMessage", {
            "to": "test-author-1", "summary": "token=sk-ant-abcdefghijklmnopqrstuvwxyz please"})]),
        # a service copy of the same message: must not double the event
        json.dumps({"type": "api-request", "timestamp": "2026-12-01T10:05:00Z",
                    "message": {"content": [tool_use("t6", "SendMessage", {"to": "test-author-1", "summary": "dup"})]}}),
        json.dumps({"type": "cost-state", "totalCostUSD": 1.5}),
    ]
    with open(os.path.join(proj, sid + ".jsonl"), "w") as f:
        f.write("\n".join(lead) + "\n")
    sub = [
        entry("assistant", "2026-12-01T10:00:10Z", [tool_use("s1", "SendMessage", {
            "to": "implementer-1", "summary": "what should the test assert? (1/10)"})], ),
        entry("assistant", "2026-12-01T10:00:20Z", [tool_use("s2", "SendMessage", {"to": "team-lead", "summary": "RED done"})]),
    ]
    sp = os.path.join(proj, sid, "subagents", "agent-atest-author-1-x.jsonl")
    with open(sp, "w") as f:
        f.write("\n".join(sub) + "\n")
    with open(sp[:-6] + ".meta.json", "w") as f:
        json.dump({"name": "test-author-1", "spawnedAgentType": "ai-sdd:test-author", "model": "sonnet",
                   "teamName": "session-1"}, f)
    # a session that does not mention the change
    with open(os.path.join(proj, "22222222-bbbb.jsonl"), "w") as f:
        f.write(entry("user", "2026-12-01T09:00:00Z", "something else", origin={"kind": "human"}) + "\n")

    out = os.path.join(tmp, "out")
    r = subprocess.run([sys.executable, "-I", SCRIPT, "--change", CHANGE, "--out", out,
                        "--projects-dir", os.path.join(tmp, "projects"),
                        "--debug-dir", os.path.join(tmp, "no-debug")], capture_output=True, text=True)
    check("exit 0 when a session mentions the change", r.returncode == 0)
    index = open(os.path.join(out, "index.md")).read()
    check("index lists the session, not the unrelated one", sid in index and "22222222" not in index)
    check("index marks the ai-sdd run and its cost", "| yes |" in index and "$1.50" in index)
    d = open(os.path.join(out, f"digest-{sid}.md")).read()
    check("prompt with the slash command", "/ai-sdd:deliver " + CHANGE in d)
    check("spawn of the teammate", "test-author-1 · ai-sdd:test-author" in d)
    check("question and the user's answer", "What does slugify return" in d and "Add AC: empty string" in d)
    check("commit message", "feat(demo): slugify" in d)
    check("tool error with its evidence line", "No such file" in d and f"{sid}.jsonl:7" in d)
    check("hook block listed as a block, not an error", "requires confirmation" in d.split("## Blocks")[1])
    check("secret masked", "sk-ant-abcdef" not in d and "***" in d)
    check("service copy not counted twice", d.count("→ test-author-1:") == 1)
    check("teammate's direct message to a peer", "test-author-1 → implementer-1: 1" in d)
    check("teammate table row with model and team", "| test-author-1 | ai-sdd:test-author | sonnet | yes |" in d)

    # the session's Claude Code debug log (~/.claude/debug/<session>.txt): errors, warnings, failed hooks
    dbg = os.path.join(tmp, "debug")
    os.makedirs(dbg)
    with open(os.path.join(dbg, sid + ".txt"), "w") as f:
        f.write("\n".join([
            "2026-12-01T10:00:01.000Z [DEBUG] [MCP] early start-up round for 3 configured server(s)",
            '2026-12-01T10:00:02.000Z [ERROR] MCP server "jira" Connection failed (ECONNREFUSED): Unable to connect',
            "2026-12-01T10:00:03.000Z [DEBUG] Hooks: UserPromptSubmit [python3 ok.py] finished with status 0 (41ms)",
            '2026-12-01T10:00:04.000Z [ERROR] MCP server "jira" Connection failed (ECONNREFUSED): Unable to connect',
            "2026-12-01T10:00:05.000Z [DEBUG] Hooks: PreToolUse [check.sh --token=ghp_abcdefghijklmnopqrstuvwx] finished with status 2 (12ms)",
            "2026-12-01T10:00:06.000Z [WARN] Skill ai-sdd:deliver frontmatter has an unknown key",
        ]) + "\n")
    out2 = os.path.join(tmp, "out2")
    r3 = subprocess.run([sys.executable, "-I", SCRIPT, "--change", CHANGE, "--out", out2,
                         "--projects-dir", os.path.join(tmp, "projects")], capture_output=True, text=True,
                        env=dict(os.environ, CLAUDE_CODE_DEBUG_LOGS_DIR=dbg))
    d2 = open(os.path.join(out2, f"digest-{sid}.md")).read()
    dl = d2.split("## Debug log")[1] if "## Debug log" in d2 else ""
    check("debug log found through CLAUDE_CODE_DEBUG_LOGS_DIR", r3.returncode == 0 and dl != "")
    check("debug: repeated MCP error counted once with ×2 and its line", "jira" in dl and "×2" in dl and f"{sid}.txt:2" in dl)
    check("debug: failed hook listed, a passing hook not", "status 2" in dl and "status 0" not in dl)
    check("debug: warning listed", "unknown key" in dl)
    check("debug: noise not listed", "early start-up" not in dl)
    check("debug: secret in a hook command masked", "ghp_abcdef" not in dl)
    check("index shows the debug log's problem count", "| 4 (3 distinct) |" in open(os.path.join(out2, "index.md")).read())
    check("index says — without a debug log", "| — |" in index)
    check("no debug log said plainly", "no debug log" in d)

    r2 = subprocess.run([sys.executable, "-I", SCRIPT, "--change", "2099-01-01-feature-none", "--out", out,
                         "--projects-dir", os.path.join(tmp, "projects")], capture_output=True, text=True)
    check("exit 1 when nothing mentions the change", r2.returncode == 1)

print(f"\n{'all passed' if not fails else str(fails) + ' failed'}")
sys.exit(1 if fails else 0)
