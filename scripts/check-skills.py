#!/usr/bin/env python3
"""Лінтер скілів плагінів: заголовок (frontmatter) кожного plugins/*/skills/*/SKILL.md проти документації Claude Code.

Без моделі й без залежностей (лише stdlib). Запуск з кореня репо:
    python3 scripts/check-skills.py [<папка плагіна> ...]
Без аргументів перевіряє кожну папку plugins/*, де є skills/.
Вивід: по рядку на помилку + підсумок. Exit 0 — помилок нема, 1 — є.

Джерело правил — https://code.claude.com/docs/en/skills, таблиця полів frontmatter:
- frontmatter є і розбирається: «If the YAML between the markers doesn't parse, the skill still loads with
  no fields set» — тобто без опису й без жодного налаштування, мовчки;
- лише відомі поля: «Claude Code ignores a field it doesn't recognize without reporting an error» — описка
  allowed_tools замість allowed-tools тихо знімає налаштування. Власні поля плагіна — у PLUGIN_FIELDS;
- description є, і description + when_to_use не довші за 1536 символів: «the combined description and
  when_to_use text is truncated at 1,536 characters in the skill listing» — хвіст із тригерами Claude не бачить;
- name — як папка скіла (правило маркетплейсу: у плагіні name задає останній сегмент команди
  /<плагін>:<name>, і різні імена плутають), без < > і без пробілів;
- model: inherit, псевдонім або повний id; effort: low|medium|high|xhigh|max;
- булеві поля — true/false/yes/no/on/off/1/0; context лише fork; agent і background лише з context: fork;
  agent «<цей плагін>:<агент>» — агент є в agents/; shell — bash або powershell.
"""
import glob
import os
import re
import sys

DOC_FIELDS = {
    "name", "description", "when_to_use", "argument-hint", "arguments", "disable-model-invocation",
    "user-invocable", "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent",
    "background", "hooks", "paths", "shell", "metadata", "license", "compatibility",
}
# Власні поля плагінів маркетплейсу. Claude Code їх не читає (ігнорує мовчки) — це довідка для людей і
# для скриптів плагіна: agents (кого скіл запускає; звіряє check-plugin-refs.py), triggers, stage, owner.
PLUGIN_FIELDS = {"agents", "triggers", "stage", "owner"}
BOOL_FIELDS = {"disable-model-invocation", "user-invocable", "background"}
BOOLS = {"true", "false", "yes", "no", "on", "off", "1", "0"}
MODELS = {"sonnet", "opus", "haiku", "fable", "inherit"}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}
LISTING_LIMIT = 1536

errors = 0


def fail(msg):
    global errors
    errors += 1
    print(f"ПОМИЛКА: {msg}")


def parse_frontmatter(path):
    """dict верхнього рівня: значення — рядок (багаторядкові склеєні пробілом) або list; None — нема frontmatter."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    try:
        end = lines.index("---", 1)
    except ValueError:
        return None
    meta, key, block = {}, None, False
    for line in lines[1:end]:
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if key in meta:
                fail(f"{path}: поле {key} двічі")
            block = val in (">", ">-", "|", "|-", ">+", "|+")
            meta[key] = "" if block else val
        elif key and (line.startswith((" ", "\t")) or not line.strip()):
            item = re.match(r"^\s+-\s+(.*)$", line)
            if item and not block and (isinstance(meta[key], list) or meta[key] == ""):
                meta[key] = (meta[key] or []) + [item.group(1).strip()]
            elif isinstance(meta[key], str):
                meta[key] = (meta[key] + " " + line.strip()).strip()
        else:
            fail(f"{path}: незрозумілий рядок frontmatter: {line!r}")
    return meta


def unquote(v):
    return v.strip().strip("'\"") if isinstance(v, str) else v


def check_plugin(plugin):
    skills = sorted(glob.glob(os.path.join(plugin, "skills", "*", "SKILL.md")))
    if not skills:
        return 0
    plugin_name = os.path.basename(plugin.rstrip("/"))
    agents = {os.path.basename(p)[:-3] for p in glob.glob(os.path.join(plugin, "agents", "*.md"))}
    for path in skills:
        folder = os.path.basename(os.path.dirname(path))
        meta = parse_frontmatter(path)
        if meta is None:
            fail(f"{path}: нема frontmatter між рядками --- (скіл завантажиться без опису й налаштувань)")
            continue
        for field in meta:
            if field not in DOC_FIELDS and field not in PLUGIN_FIELDS:
                fail(f"{path}: невідоме поле {field} — Claude Code мовчки його ігнорує (описка?)")

        name = unquote(meta.get("name", ""))
        if name and name != folder:
            fail(f"{path}: name «{name}» ≠ папка «{folder}»")
        if name and (re.search(r"[<>]", name) or re.search(r"\s", name)):
            fail(f"{path}: name «{name}» з < > або пробілом")

        desc = unquote(meta.get("description", ""))
        if not desc:
            fail(f"{path}: нема description — Claude не знатиме, коли брати скіл")
        listing = len(desc) + len(unquote(meta.get("when_to_use", "")))
        if listing > LISTING_LIMIT:
            fail(f"{path}: description + when_to_use = {listing} символів, у списку скілів Claude Code обріже на "
                 f"{LISTING_LIMIT} — хвіст не видно")

        model = unquote(meta.get("model", ""))
        if model and model not in MODELS and not model.startswith("claude-"):
            fail(f"{path}: model «{model}» не з {sorted(MODELS)} і не повний id моделі")
        effort = unquote(meta.get("effort", ""))
        if effort and effort not in EFFORTS:
            fail(f"{path}: effort «{effort}» не з {sorted(EFFORTS)}")
        for field in BOOL_FIELDS & set(meta):
            if unquote(meta[field]).lower() not in BOOLS:
                fail(f"{path}: {field} «{meta[field]}» — не булеве значення")
        context = unquote(meta.get("context", ""))
        if context and context != "fork":
            fail(f"{path}: context «{context}» — документація знає лише fork")
        for field in ("agent", "background"):
            if field in meta and context != "fork":
                fail(f"{path}: {field} діє лише з context: fork")
        agent = unquote(meta.get("agent", ""))
        if agent.startswith(plugin_name + ":") and agent.split(":", 1)[1] not in agents:
            fail(f"{path}: agent «{agent}» — нема {plugin}/agents/{agent.split(':', 1)[1]}.md")
        shell = unquote(meta.get("shell", ""))
        if shell and shell not in ("bash", "powershell"):
            fail(f"{path}: shell «{shell}» — лише bash або powershell")
    return len(skills)


def main():
    plugins = sys.argv[1:] or sorted(p for p in glob.glob("plugins/*") if os.path.isdir(os.path.join(p, "skills")))
    for plugin in plugins:
        before = errors
        n = check_plugin(plugin.rstrip("/"))
        if errors == before:
            print(f"ok: {plugin} ({n} скілів)")
    print(f"помилок: {errors}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
