#!/usr/bin/env python3
"""Tests for validate-docs.py: a guide tree in Ukrainian passes, and each invariant fails on its own.
Run: python3 scripts/test-validate-docs.py"""

import json
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "validate-docs.py"

CAT = "categories/create-category/basic"
REC = "receipts/create-receipt/basic"


def png(path: Path, w=440, h=956):
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\xff" * (w * 3) for _ in range(h))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


GUIDE = """# Створення категорії

Ця інструкція пояснює, як створити власну категорію у Skarb.

---

## Відео

![](video.webm)
_Увесь флоу; номери в рамках збігаються з кроками._

---

## Крок 1: Відкрийте категорії

Натисніть **"Категорії"** у меню.

![](screenshots/01-home.png)

---

## Крок 2: Натисніть «Додати»

Відкриється форма.

![](screenshots/02-categories-list.png)

---

## Пов'язані інструкції

- [Створення чека](../../../receipts/create-receipt/basic/guide.md) — коли категорія вже є
"""

OTHER = """# Створення чека

Ця інструкція пояснює, як додати чек.

---

## Крок 1: Відкрийте чеки

![](screenshots/01-receipts.png)
"""

ROOT = """# Skarb - User Guide

---

## 1. Категорії

[Категорії](categories/README.md) — власні категорії.

---

## 2. Чеки

[Чеки](receipts/README.md) — чеки й позиції.
"""


def page(title, link, label):
    return f"# {title}\n\nОпис.\n\n---\n\n## Інструкції\n\n- [{label}]({link}) — опис\n"


def manifest(flows):
    return {"product_name": "Skarb", "layout": "tree", "embed_syntax": "markdown", "flows": [
        {"slug": s, "title": t, "out_file": f"{s}/guide.md", "screenshots_dir": f"{s}/screenshots",
         "video_file": f"{s}/video.webm", "journal": f".docgen/journals/{s}.jsonl", "status": "ok"}
        for s, t in flows]}


def build(t: Path):
    w = lambda rel, text: ((t / rel).parent.mkdir(parents=True, exist_ok=True), (t / rel).write_text(text, encoding="utf-8"))
    w("README.md", ROOT)
    w("categories/README.md", page("Категорії", "create-category/README.md", "Створення категорії"))
    w("categories/create-category/README.md", page("Створення категорії", "basic/guide.md", "Звичайна"))
    w(f"{CAT}/guide.md", GUIDE)
    png(t / CAT / "screenshots/01-home.png")
    png(t / CAT / "screenshots/02-categories-list.png")
    (t / CAT / "video.webm").write_bytes(b"\x1aE\xdf\xa3")
    w("receipts/README.md", page("Чеки", "create-receipt/README.md", "Створення чека"))
    w("receipts/create-receipt/README.md", page("Створення чека", "basic/guide.md", "Звичайна"))
    w(f"{REC}/guide.md", OTHER)
    png(t / REC / "screenshots/01-receipts.png")
    for s in (CAT, REC):
        w(f".docgen/journals/{s}.jsonl", '{"seq":1,"action":"goto","url":"/"}\n')
    w(".docgen/flows-manifest.json",
      json.dumps(manifest([(CAT, "Створення категорії"), (REC, "Створення чека")]), ensure_ascii=False))


def run(t: Path, *args):
    r = subprocess.run([sys.executable, "-I", str(SCRIPT), str(t), *args], capture_output=True, text=True)
    return r.returncode, r.stdout


passed = failed = 0


def case(name, mutate, rc_exp, needle="", args=("--embed", "markdown")):
    global passed, failed
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / "user-guide"
        t.mkdir()
        build(t)
        mutate(t)
        rc, out = run(t, *args)
        if rc != rc_exp or (needle and needle not in out):
            failed += 1
            print(f"FAIL {name}: rc={rc} (want {rc_exp}), want {needle!r} in:\n{out}")
        else:
            passed += 1


def edit(rel, old, new):
    def f(t):
        p = t / rel
        p.write_text(p.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    return f


def write(rel, text=""):
    def f(t):
        (t / rel).parent.mkdir(parents=True, exist_ok=True)
        (t / rel).write_text(text, encoding="utf-8")
    return f


def to_vault(t: Path):
    """Turn the target into a vault folder `vault/user-guide/` with wikilinks from the vault root."""
    (t.parent / ".obsidian").mkdir()
    pre = "user-guide/"
    for md in t.rglob("*.md"):
        s = md.read_text(encoding="utf-8")
        rel_dir = md.parent.relative_to(t)
        base = pre + ("" if str(rel_dir) == "." else f"{rel_dir}/")
        s = s.replace("![](video.webm)", f"![[{base}video.webm]]")
        s = s.replace("![](screenshots/", f"![[{base}screenshots/").replace(".png)", ".png]]")
        s = s.replace("[Створення чека](../../../receipts/create-receipt/basic/guide.md)",
                      f"[[{pre}{REC}/guide|Створення чека]]")
        for target_rel in ("categories/README.md", "receipts/README.md", "create-category/README.md",
                           "create-receipt/README.md", "basic/guide.md"):
            for label in ("Категорії", "Чеки", "Створення категорії", "Створення чека", "Звичайна"):
                full = (base + target_rel)[:-3]
                s = s.replace(f"[{label}]({target_rel})", f"[[{full}|{label}]]")
        md.write_text(s, encoding="utf-8")


G = f"{CAT}/guide.md"
case("ukrainian tree passes", lambda t: None, 0, "0 error(s)")
case("ukrainian tree passes with --video", lambda t: None, 0, "0 error(s)", ("--embed", "markdown", "--video"))
case("step gap in Крок", edit(G, "## Крок 2:", "## Крок 3:"), 1, "step-numbering")
case("english Step still counted", edit(G, "## Крок 2:", "## Step 3:"), 1, "step-numbering")
case("broken link to another guide", edit(G, "receipts/create-receipt/basic", "receipts/nope/basic"), 1, "link target not found")
case("orphan png", lambda t: png(t / CAT / "screenshots/03-extra.png"), 1, "orphan-png")
case("png wider than 780", lambda t: png(t / CAT / "screenshots/01-home.png", 1280, 800), 1, "png-width")
case("missing video file", lambda t: (t / CAT / "video.webm").unlink(), 1, "screencast")
case("video not embedded", edit(G, "![](video.webm)\n", ""), 1, "orphan-video")
case("--video with no video embed", lambda t: (edit(G, "![](video.webm)\n", "")(t), (t / CAT / "video.webm").unlink()),
     1, "no guide embeds a video.webm", ("--embed", "markdown", "--video"))
case("obsidian callout", edit(G, "Відкриється форма.", "> [!note] x"), 1, "no-obsidian-callouts")
case("old flat leftovers", write("Flow - Стара інструкція.md", "# Flow - Стара інструкція\n"), 1, "flat-layout")
case("old screencasts folder", lambda t: (t / "screencasts").mkdir(), 1, "flat-layout")
case("uppercase folder name", lambda t: shutil.move(t / "receipts", t / "Receipts"), 1, "folder-name")
case("cyrillic folder name", lambda t: shutil.move(t / "receipts", t / "чеки"), 1, "folder-name")
case("case page missing", lambda t: (t / "receipts/create-receipt/README.md").unlink(), 1, "README.md missing")
case("feature page missing", lambda t: (t / "receipts/README.md").unlink(), 1, "README.md missing")
case("index missing", lambda t: (t / "README.md").unlink(), 1, "no README.md")
case("guide straight in the case folder (no variant)",
     lambda t: (shutil.move(t / REC / "guide.md", t / "receipts/create-receipt/guide.md"),
                shutil.rmtree(t / REC)), 1, "has no variant folder")
case("stray file in a variant folder", write(f"{CAT}/notes.txt", "x"), 1, "unexpected")
case("journal in a variant folder", write(f"{CAT}/journal.jsonl", "{}"), 1, "unexpected")
case("stray file at the root", write("Створення чека.md", "# x\n"), 1, "unexpected file at the root")
case("embed of another guide's screenshot",
     edit(G, "![](screenshots/02-categories-list.png)",
          "![](screenshots/02-categories-list.png)\n\n![](../../../receipts/create-receipt/basic/screenshots/01-receipts.png)"),
     1, "embed-own-dir")
case("case page does not link a variant", write("categories/create-category/README.md", "# Створення категорії\n\nОпис.\n"),
     1, "does not link the guide")
case("index does not link a feature", edit("README.md", "[Чеки](receipts/README.md)", "Чеки"), 1, "does not link the feature page")
case("guide not in the manifest",
     write(".docgen/flows-manifest.json", json.dumps(manifest([(CAT, "Створення категорії")]), ensure_ascii=False)),
     1, "has no entry in .docgen/flows-manifest.json")
case("H1 differs from the manifest title", edit(G, "# Створення категорії\n", "# Flow - Створення категорії\n"), 1, "h1-title")
case("manifest journal missing", lambda t: (t / f".docgen/journals/{CAT}.jsonl").unlink(), 1, "journal")
case("wikilinks outside a vault", edit(G, "![](video.webm)", "![[user-guide/x/video.webm]]"), 1, "outside an Obsidian vault")
case("vault tree with wikilinks passes", to_vault, 0, "0 error(s)", ("--embed", "wikilink"))
case(".DS_Store is ignored everywhere", lambda t: [write(f"{p}.DS_Store", "x")(t) for p in
     ("", "categories/", f"{CAT}/", f"{CAT}/screenshots/")], 0, "0 error(s)")
case(".playwright-cli litter", lambda t: (t / ".playwright-cli").mkdir(), 1, "cli-litter")
print(f"validate-docs: {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
