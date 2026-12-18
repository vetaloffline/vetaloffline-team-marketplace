#!/usr/bin/env python3
"""Лінтер eval-кейсів плагінів для `claude plugin eval` — ловить помилки у файлах кейсів до платного прогону.

Без моделі й без залежностей (лише stdlib). Запуск з кореня репо:
    python3 scripts/check-evals.py [<папка плагіна> ...]
Без аргументів перевіряє кожну папку plugins/*, де є evals/.
Вивід: по рядку на помилку + підсумок. Exit 0 — помилок нема, 1 — є.

Джерело формату — https://code.claude.com/docs/en/plugin-evals. Кейс — папка з case.yaml та/або prompt.md
(+ graders/*.md). Перевіряє:
- у кейсу є задача (prompt.md з текстом або execution.prompt у case.yaml) і хоча б один grader — без graders
  кейс «fails to load with an invalid case.yaml error»;
- case.yaml має schema_version "1.1" і name; name = назва папки;
- поля frontmatter prompt.md — лише відомі («An unknown key is an error»);
- grader має відомий type: regex, tool_used, tool_order, file_exists, llm, baseline; regex має pattern
  (у файлі — тіло), llm має критерії (тіло або criteria);
- context.scaffold_script указує на файл, що є, і він виконуваний;
- кейс має tags: behavior або skills — за ними scripts/run-evals.sh вибирає поріг (1.0 / 0.66);
- папка results/ ігнорується git (.gitignore у evals/).
"""
import glob
import os
import re
import sys

PROMPT_FIELDS = {"name", "description", "tags", "runs", "model", "max_turns", "timeout_seconds", "allowed_tools",
                 "disallowed_tools", "append_system_prompt", "env", "plugins", "expected_outcome"}
GRADER_TYPES = {"regex", "tool_used", "tool_order", "file_exists", "llm", "baseline"}
KNOWN_TAGS = {"behavior", "skills"}

errors = 0


def fail(msg):
    global errors
    errors += 1
    print(f"ПОМИЛКА: {msg}")


def split_frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    return (m.group(1), m.group(2)) if m else ("", text)


def top_keys(yaml_text):
    return [m.group(1) for m in re.finditer(r"^([A-Za-z_][\w-]*):", yaml_text, re.M)]


def scalar(yaml_text, key):
    m = re.search(rf"^{key}:\s*(.+)$", yaml_text, re.M)
    return m.group(1).strip().strip("'\"") if m else None


def tags_of(yaml_text):
    m = re.search(r"^\s*tags:\s*\[(.*?)\]", yaml_text, re.M)
    return {t.strip().strip("'\"") for t in m.group(1).split(",")} if m else set()


def check_case(case):
    name = os.path.basename(case)
    cy, pm = os.path.join(case, "case.yaml"), os.path.join(case, "prompt.md")
    case_yaml = open(cy, encoding="utf-8").read() if os.path.isfile(cy) else ""
    prompt_fm, prompt_body = ("", "")
    if os.path.isfile(pm):
        prompt_fm, prompt_body = split_frontmatter(open(pm, encoding="utf-8").read())
        for k in top_keys(prompt_fm):
            if k not in PROMPT_FIELDS:
                fail(f"{pm}: невідоме поле {k} у frontmatter — claude plugin eval відмовить («unknown key»)")

    if case_yaml:
        if scalar(case_yaml, "schema_version") != "1.1":
            fail(f"{cy}: schema_version має бути \"1.1\"")
        cname = scalar(case_yaml, "name")
        if not cname:
            fail(f"{cy}: нема name")
        elif cname != name:
            fail(f"{cy}: name «{cname}» ≠ папка «{name}»")
        ss = re.search(r"^\s+scaffold_script:\s*(\S+)", case_yaml, re.M)
        if ss:
            sp = os.path.join(case, ss.group(1))
            if not os.path.isfile(sp):
                fail(f"{cy}: scaffold_script {ss.group(1)} — файла нема")
            elif not os.access(sp, os.X_OK):
                fail(f"{sp}: не виконуваний (chmod +x)")
    elif prompt_fm and scalar(prompt_fm, "name") and scalar(prompt_fm, "name") != name:
        fail(f"{pm}: name «{scalar(prompt_fm, 'name')}» ≠ папка «{name}»")

    has_prompt = bool(prompt_body.strip()) or bool(re.search(r"^\s+prompt:", case_yaml, re.M))
    if not has_prompt:
        fail(f"{case}: нема задачі — ні тексту в prompt.md, ні execution.prompt у case.yaml")

    tags = tags_of(case_yaml) | tags_of(prompt_fm)
    if not tags & KNOWN_TAGS:
        fail(f"{case}: нема тегу behavior або skills — run-evals.sh не знатиме, з яким порогом його запускати")

    graders = 0
    # graders у case.yaml: блоки «- name: …» під graders:
    gblock = case_yaml.split("\ngraders:", 1)[1] if "\ngraders:" in case_yaml else ""
    for item in re.split(r"\n  - ", "\n" + gblock)[1:]:
        graders += 1
        gname = (re.match(r"name:\s*(\S+)", item) or re.search(r"\bname:\s*(\S+)", item))
        label = gname.group(1) if gname else f"#{graders}"
        gtype = re.search(r"\btype:\s*(\S+)", item)
        if not gtype or gtype.group(1) not in GRADER_TYPES:
            fail(f"{cy}: grader {label}: type «{gtype.group(1) if gtype else ''}» не з {sorted(GRADER_TYPES)}")
        elif gtype.group(1) == "regex" and not re.search(r"\bpattern:", item):
            fail(f"{cy}: grader {label}: regex без pattern")
        elif gtype.group(1) == "llm" and not re.search(r"\bcriteria:", item):
            fail(f"{cy}: grader {label}: llm без criteria")
    for gf in sorted(glob.glob(os.path.join(case, "graders", "*.md"))):
        graders += 1
        fm, body = split_frontmatter(open(gf, encoding="utf-8").read())
        gtype = scalar(fm, "type")
        if gtype not in GRADER_TYPES:
            fail(f"{gf}: type «{gtype}» не з {sorted(GRADER_TYPES)}")
        elif gtype in ("regex", "llm", "baseline") and not body.strip() and not scalar(fm, "pattern") \
                and not scalar(fm, "criteria"):
            fail(f"{gf}: {gtype} без тіла (pattern / рубрики)")
    if graders == 0:
        fail(f"{case}: нема жодного grader — кейс не завантажиться")


def check_plugin(plugin):
    evals = os.path.join(plugin, "evals")
    cases = sorted({os.path.dirname(p) for p in glob.glob(os.path.join(evals, "**", "case.yaml"), recursive=True)}
                   | {os.path.dirname(p) for p in glob.glob(os.path.join(evals, "**", "prompt.md"), recursive=True)})
    cases = [c for c in cases if f"{os.sep}results{os.sep}" not in c + os.sep]
    gi = os.path.join(evals, ".gitignore")
    if not os.path.isfile(gi) or "results/" not in open(gi, encoding="utf-8").read().split():
        fail(f"{evals}: нема .gitignore з results/ — звіти прогонів потраплять у git")
    for case in cases:
        check_case(case)
    return len(cases)


def main():
    plugins = sys.argv[1:] or sorted(p for p in glob.glob("plugins/*") if os.path.isdir(os.path.join(p, "evals")))
    for plugin in plugins:
        before = errors
        n = check_plugin(plugin.rstrip("/"))
        if errors == before:
            print(f"ok: {plugin} ({n} кейсів)")
    print(f"помилок: {errors}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
