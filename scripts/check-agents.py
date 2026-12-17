#!/usr/bin/env python3
"""Лінтер агентів плагінів: файли plugins/*/agents/*.md проти документації Claude Code і контракту плагіна.

Без моделі й без залежностей (лише stdlib). Запуск з кореня репо:
    python3 scripts/check-agents.py [<папка плагіна> ...]
Без аргументів перевіряє кожну папку plugins/*, де є agents/.
Вивід: по рядку на помилку + підсумок. Exit 0 — помилок нема, 1 — є.

Що перевіряє в кожному агенті (frontmatter між рядками ---):
- є name і description, name = ім'я файлу без .md;
- усі поля з таблиці полів субагента в документації — Claude Code мовчки ігнорує поле, якого не знає
  (https://code.claude.com/docs/en/sub-agents: «ignores a field it doesn't recognize without reporting
  an error»), тож описка на кшталт disallowedtools тихо знімає заборону. Власні поля плагіна — у PLUGIN_FIELDS;
- поля, які Claude Code ігнорує в агентах плагіна (hooks, mcpServers, permissionMode, initialPrompt), відсутні;
- model, effort, color — з дозволених значень документації;
- агент без tools: має disallowedTools, інакше успадковує й Write/Edit без жодної заборони;
- read-only агент (див. нижче) не має memory — документація: memory додає Read, Write, Edit.

Контракт плагіна — таблиця «The roster» у skills/_shared/agent-roster.md, якщо вона є (рядки
| `agent` | вид роботи | `model` | `effort` | Tools |). Лінтер читає її сам, окремого списку не тримає:
- кожен агент з agents/ є в таблиці, і навпаки;
- model і effort агента = перші значення з таблиці;
- Tools = «every session tool except Write, Edit, NotebookEdit» → read-only: нема tools:,
  disallowedTools містить Write, Edit, NotebookEdit;
- інакше агент пише: має явний tools:, у ньому кожен інструмент, названий у колонці Tools, і нема Agent
  (агенти, що пишуть, не запускають інших — agent-roster §Nesting).
"""
import glob
import os
import re
import sys

# Поля субагента з документації (таблиця полів frontmatter), назви точні, camelCase.
DOC_FIELDS = {
    "name", "description", "tools", "disallowedTools", "model", "permissionMode", "maxTurns",
    "autoCompactWindow", "skills", "mcpServers", "hooks", "memory", "background", "omitClaudeMd",
    "effort", "isolation", "color", "initialPrompt", "experimental",
}
# Документація: «plugin subagents don't support the hooks, mcpServers, or permissionMode frontmatter
# fields»; initialPrompt у таблиці позначено «Ignored for plugin subagents».
IGNORED_IN_PLUGINS = {"hooks", "mcpServers", "permissionMode", "initialPrompt"}
# Поля, які плагін додає для людей; Claude Code їх не читає.
PLUGIN_FIELDS = {"owner"}
MODELS = {"sonnet", "opus", "haiku", "fable", "inherit"}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}
COLORS = {"red", "blue", "green", "yellow", "purple", "orange", "pink", "cyan"}
WRITE_TOOLS = {"Write", "Edit", "NotebookEdit"}
READ_ONLY_MARK = "every session tool except write, edit, notebookedit"

errors = 0


def fail(msg):
    global errors
    errors += 1
    print(f"ПОМИЛКА: {msg}")


def parse_frontmatter(path):
    """Повертає dict верхнього рівня frontmatter або None. Значення — рядок; список — list."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    try:
        end = lines.index("---", 1)
    except ValueError:
        return None
    meta, key = {}, None
    for line in lines[1:end]:
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if key in meta:
                fail(f"{path}: поле {key} двічі")
            meta[key] = val
        elif key and line.startswith((" ", "\t")):
            item = re.match(r"^\s+-\s+(.*)$", line)
            if item and not isinstance(meta[key], list) and meta[key] in ("", "[]"):
                meta[key] = [item.group(1).strip()]
            elif item and isinstance(meta[key], list):
                meta[key].append(item.group(1).strip())
            elif not isinstance(meta[key], list):
                meta[key] = (meta[key] + " " + line.strip()).strip()
        elif line.strip():
            fail(f"{path}: незрозумілий рядок frontmatter: {line!r}")
    return meta


def tool_list(val):
    """tools / disallowedTools: «A, B», «[A, B]» або YAML-список → множина назв (без дужок шаблону)."""
    if val is None:
        return None
    items = val if isinstance(val, list) else val.strip("[]").split(",")
    return {re.sub(r"\(.*\)$", "", t.strip().strip("'\"")) for t in items if t.strip()}


def first_code(cell):
    m = re.search(r"`([^`]+)`", cell)
    return m.group(1) if m else cell.strip()


def read_roster(plugin):
    path = os.path.join(plugin, "skills", "_shared", "agent-roster.md")
    if not os.path.isfile(path):
        return None, None
    rows, in_table = {}, False
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("## "):
                in_table = line.startswith("## The roster")
                continue
            if not in_table or not line.startswith("| `"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 5:
                fail(f"{path}: рядок таблиці roster має {len(cells)} колонок, треба 5: {line.strip()}")
                continue
            name = first_code(cells[0])
            rows[name] = {"model": first_code(cells[2]), "effort": first_code(cells[3]), "tools": cells[4]}
    if not rows:
        fail(f"{path}: не знайшов таблицю в розділі «## The roster»")
    return path, rows


def check_plugin(plugin):
    files = sorted(glob.glob(os.path.join(plugin, "agents", "*.md")))
    if not files:
        return
    roster_path, roster = read_roster(plugin)
    seen = set()
    for path in files:
        stem = os.path.basename(path)[:-3]
        meta = parse_frontmatter(path)
        if meta is None:
            fail(f"{path}: нема frontmatter між рядками ---")
            continue
        name = meta.get("name", "")
        seen.add(name)
        if not name:
            fail(f"{path}: нема name")
        elif name != stem:
            fail(f"{path}: name «{name}» ≠ ім'я файлу «{stem}»")
        if not meta.get("description"):
            fail(f"{path}: нема description")
        for field in meta:
            if field in IGNORED_IN_PLUGINS:
                fail(f"{path}: поле {field} Claude Code ігнорує в агентах плагіна — прибери його")
            elif field not in DOC_FIELDS and field not in PLUGIN_FIELDS:
                fail(f"{path}: невідоме поле {field} — Claude Code мовчки його ігнорує (описка?)")
        model = meta.get("model")
        if model and model not in MODELS and not model.startswith("claude-"):
            fail(f"{path}: model «{model}» не з {sorted(MODELS)} і не повний id моделі")
        if meta.get("effort") and meta["effort"] not in EFFORTS:
            fail(f"{path}: effort «{meta['effort']}» не з {sorted(EFFORTS)}")
        if meta.get("color") and meta["color"] not in COLORS:
            fail(f"{path}: color «{meta['color']}» не з {sorted(COLORS)}")

        tools = tool_list(meta.get("tools"))
        denied = tool_list(meta.get("disallowedTools")) or set()
        if tools is None and not denied:
            fail(f"{path}: нема ні tools, ні disallowedTools — агент успадкує всі інструменти, з Write і Edit")

        if roster is None:
            continue
        row = roster.get(name)
        if row is None:
            fail(f"{path}: агента {name} нема в таблиці {roster_path}")
            continue
        if model != row["model"]:
            fail(f"{path}: model «{model}», у {roster_path} «{row['model']}»")
        if meta.get("effort") != row["effort"]:
            fail(f"{path}: effort «{meta.get('effort')}», у {roster_path} «{row['effort']}»")
        if row["tools"].lower().rstrip(".") == READ_ONLY_MARK:
            if tools is not None:
                fail(f"{path}: read-only за {roster_path}, але має tools: — лише disallowedTools")
            missing = WRITE_TOOLS - denied
            if missing:
                fail(f"{path}: read-only за {roster_path}, але disallowedTools не забороняє {sorted(missing)}")
            if "memory" in meta:
                fail(f"{path}: read-only агент з memory — memory додає Write і Edit")
        else:
            if tools is None:
                fail(f"{path}: за {roster_path} агент пише й має свій список, але tools: нема")
                continue
            named = {t.strip() for t in row["tools"].lstrip("+").split(",") if t.strip()}
            missing = named - tools
            if missing:
                fail(f"{path}: у {roster_path} Tools «{row['tools']}», у tools: нема {sorted(missing)}")
            if "Agent" in tools:
                fail(f"{path}: агент, що пише, має Agent — він не запускає інших (agent-roster §Nesting)")

    if roster is not None:
        for name in sorted(set(roster) - seen):
            fail(f"{roster_path}: агент {name} є в таблиці, але нема {plugin}/agents/{name}.md")


def main():
    plugins = sys.argv[1:] or sorted(p for p in glob.glob("plugins/*") if os.path.isdir(os.path.join(p, "agents")))
    for plugin in plugins:
        before = errors
        check_plugin(plugin.rstrip("/"))
        n = len(glob.glob(os.path.join(plugin, "agents", "*.md")))
        if errors == before:
            print(f"ok: {plugin} ({n} агентів)")
    print(f"помилок: {errors}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
