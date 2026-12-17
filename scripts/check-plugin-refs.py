#!/usr/bin/env python3
"""Перевірка посилань усередині плагінів: те, що ламається тихо після перейменування.

Без моделі й без залежностей (лише stdlib). Запуск з кореня репо:
    python3 scripts/check-plugin-refs.py [<папка плагіна> ...]
Без аргументів перевіряє кожну папку plugins/*, де є .claude-plugin/plugin.json.
Вивід: по рядку на помилку + підсумок. Exit 0 — помилок нема, 1 — є.

1. Скіл → агент. Поле `agents: [...]` у frontmatter skills/*/SKILL.md і кожне
   `subagent_type: "<плагін>:<агент>"` / `agentType: "<плагін>:<агент>"` у текстах плагіна
   називають агента, який є в agents/<агент>.md.
2. Посилання між файлами. Відносне markdown-посилання `[..](шлях)` у .md плагіна веде на файл, що існує.
   Пропускає: папки templates/ (їхні посилання ведуть у документацію, яку з шаблону ще створять),
   блоки коду ``` і `inline`, URL зі схемою, якорі без шляху, шляхи з <плейсхолдером>.
3. Хуки. Кожен шлях `${CLAUDE_PLUGIN_ROOT}/…` у командах hooks/hooks.json веде на файл, що існує.
"""
import glob
import json
import os
import re
import sys

errors = 0


def fail(msg):
    global errors
    errors += 1
    print(f"ПОМИЛКА: {msg}")


def frontmatter_list(path, key):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    k = re.search(rf"^{key}:\s*\[(.*?)\]\s*$", m.group(1), re.M)
    if not k:
        return None
    return [x.strip().strip("'\"") for x in k.group(1).split(",") if x.strip()]


def strip_code(text):
    """Прибирає блоки ``` … ``` та `inline`, зберігаючи кількість рядків."""
    text = re.sub(r"```.*?```", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    return re.sub(r"`[^`\n]*`", "", text)


def check_plugin(plugin):
    pj = os.path.join(plugin, ".claude-plugin", "plugin.json")
    with open(pj, encoding="utf-8") as f:
        name = json.load(f)["name"]
    agents = {os.path.basename(p)[:-3] for p in glob.glob(os.path.join(plugin, "agents", "*.md"))}

    # 1. Скіл → агент.
    for skill in sorted(glob.glob(os.path.join(plugin, "skills", "*", "SKILL.md"))):
        for a in frontmatter_list(skill, "agents") or []:
            if a not in agents:
                fail(f"{skill}: agents: називає «{a}», а {plugin}/agents/{a}.md нема")
    ref = re.compile(r'(?:subagent_type|agentType)\s*:\s*["\']' + re.escape(name) + r':([\w-]+)["\']')
    for md in sorted(glob.glob(os.path.join(plugin, "**", "*.md"), recursive=True)):
        with open(md, encoding="utf-8") as f:
            text = f.read()
        for i, line in enumerate(text.split("\n"), 1):
            for m in ref.finditer(line):
                if m.group(1) not in agents:
                    fail(f"{md}:{i}: {name}:{m.group(1)} — агента {plugin}/agents/{m.group(1)}.md нема")

    # 2. Посилання між файлами.
    link = re.compile(r"\]\(([^)\s]+)\)")
    for md in sorted(glob.glob(os.path.join(plugin, "**", "*.md"), recursive=True)):
        if f"{os.sep}templates{os.sep}" in md:
            continue
        with open(md, encoding="utf-8") as f:
            text = strip_code(f.read())
        for i, line in enumerate(text.split("\n"), 1):
            for m in link.finditer(line):
                target = m.group(1).split("#", 1)[0]
                if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target) or "<" in target or "{" in target:
                    continue
                path = os.path.normpath(os.path.join(os.path.dirname(md), target))
                if not os.path.exists(path):
                    fail(f"{md}:{i}: посилання «{m.group(1)}» — {path} нема")

    # 3. Хуки.
    hj = os.path.join(plugin, "hooks", "hooks.json")
    if os.path.isfile(hj):
        with open(hj, encoding="utf-8") as f:
            raw = f.read()
        for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\s\"'\\]+)", raw):
            if not os.path.isfile(os.path.join(plugin, rel)):
                fail(f"{hj}: команда хука викликає ${{CLAUDE_PLUGIN_ROOT}}/{rel}, а {plugin}/{rel} нема")


def main():
    plugins = sys.argv[1:] or sorted(
        p for p in glob.glob("plugins/*") if os.path.isfile(os.path.join(p, ".claude-plugin", "plugin.json")))
    for plugin in plugins:
        before = errors
        check_plugin(plugin.rstrip("/"))
        if errors == before:
            print(f"ok: {plugin}")
    print(f"помилок: {errors}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
