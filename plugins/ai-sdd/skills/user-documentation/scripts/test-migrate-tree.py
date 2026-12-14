#!/usr/bin/env python3
"""Tests for migrate-tree.py: a flat guide moves into the tree, its text and manifest follow, and
the tree passes validate-docs.py once the README pages are written.
Run: python3 scripts/test-migrate-tree.py"""

import json
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

D = Path(__file__).resolve().parent
MIGRATE, VALIDATE = D / "migrate-tree.py", D / "validate-docs.py"


def png(path: Path, w=440, h=956):
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\xff" * (w * 3) for _ in range(h))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


FLAT_CAT = """# Flow - Створення категорії

Ця інструкція пояснює, як створити категорію.

---

## Відео

![](screencasts/create-category.webm)
_Увесь флоу._

---

## Крок 1: Відкрийте профіль

![](screenshots/create-category/01-overview-tab-bar.png)

---

## Пов'язані інструкції

- [Flow - Створення чека вручну](<Flow - Створення чека вручну.md>)
"""

FLAT_REC = """# Flow - Створення чека вручну

Ця інструкція пояснює, як створити чек.

---

## Крок 1: Натисніть «Створити вручну»

![](screenshots/create-receipt-manually/01-overview-create-manually.png)

---

## Пов'язані інструкції

- [Flow - Створення категорії](<Flow - Створення категорії.md>)
"""


def flow(slug, title, feature):
    return {"slug": slug, "title": title, "feature": feature, "story": "US-01", "mutates": True,
            "out_file": f"Flow - {title}.md", "screenshots_dir": f"screenshots/{slug}",
            "journal": f".docgen/journals/{slug}.jsonl", "status": "ok"}


def build(t: Path):
    (t / "Flow - Створення категорії.md").write_text(FLAT_CAT, encoding="utf-8")
    (t / "Flow - Створення чека вручну.md").write_text(FLAT_REC, encoding="utf-8")
    (t / "Skarb - User Guide.md").write_text("# Skarb - User Guide\n", encoding="utf-8")
    png(t / "screenshots/create-category/01-overview-tab-bar.png")
    png(t / "screenshots/create-receipt-manually/01-overview-create-manually.png")
    (t / "screencasts").mkdir()
    (t / "screencasts/create-category.webm").write_bytes(b"\x1aE\xdf\xa3")
    (t / ".docgen/journals").mkdir(parents=True)
    for s in ("create-category", "create-receipt-manually"):
        (t / f".docgen/journals/{s}.jsonl").write_text('{"seq":1,"action":"goto","url":"/"}\n', encoding="utf-8")
    (t / ".docgen/flows-manifest.json").write_text(json.dumps({"product_name": "Skarb", "flows": [
        flow("create-category", "Створення категорії", "api/receipts/categories"),
        flow("create-receipt-manually", "Створення чека вручну", "api/receipts/receipt-recognition"),
    ]}, ensure_ascii=False), encoding="utf-8")


def run(script, *args):
    r = subprocess.run([sys.executable, "-I", str(script), *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout


passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        print(f"FAIL {name}\n{detail}")


CAT = "categories/create-category/basic"
REC = "receipts/create-receipt-manually/basic"

with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    build(t)
    (t / "screenshots/.DS_Store").write_bytes(b"x")
    rc, out = run(MIGRATE, t, "--map", f"create-receipt-manually={REC}", "--dry-run")
    check("dry run moves nothing", rc == 0 and (t / "Flow - Створення категорії.md").exists() and "would move" in out, out)

    rc, out = run(MIGRATE, t, "--map", f"create-receipt-manually={REC}")
    check("migrate exits 0", rc == 0, out)
    check("default path = feature's last segment / old slug / basic", (t / CAT / "guide.md").is_file(), out)
    check("--map path used", (t / REC / "guide.md").is_file(), out)
    check("screenshots moved", (t / CAT / "screenshots/01-overview-tab-bar.png").is_file())
    check("video moved and renamed", (t / CAT / "video.webm").is_file())
    check("journal moved", (t / f".docgen/journals/{CAT}.jsonl").is_file())
    check("old folders gone", not (t / "screenshots").exists() and not (t / "screencasts").exists())
    g = (t / CAT / "guide.md").read_text(encoding="utf-8")
    check("H1 is the title", g.startswith("# Створення категорії\n"), g)
    check("screenshot embed rewritten", "![](screenshots/01-overview-tab-bar.png)" in g, g)
    check("video embed rewritten", "![](video.webm)" in g, g)
    check("link to the other guide is relative",
          "[Flow - Створення чека вручну](../../../receipts/create-receipt-manually/basic/guide.md)" in g, g)
    m = json.loads((t / ".docgen/flows-manifest.json").read_text(encoding="utf-8"))
    e = {f["slug"]: f for f in m["flows"]}
    check("manifest layout tree", m.get("layout") == "tree", m)
    check("manifest entry updated", e.get(CAT, {}).get("out_file") == f"{CAT}/guide.md"
          and e[CAT]["journal"] == f".docgen/journals/{CAT}.jsonl" and e[CAT]["variant"] == "basic", e)
    check("old index kept for the skill", (t / "Skarb - User Guide.md").is_file())

    rc, out = run(VALIDATE, t, "--embed", "markdown")
    check("validator still red before the README pages", rc == 1 and "flat-layout" in out and "README.md missing" in out, out)

    page = lambda title, link: f"# {title}\n\nОпис.\n\n---\n\n## Інструкції\n\n- [{title}]({link})\n"
    (t / "README.md").write_text("# Skarb - User Guide\n\n- [Категорії](categories/README.md)\n- [Чеки](receipts/README.md)\n",
                                 encoding="utf-8")
    (t / "categories/README.md").write_text(page("Категорії", "create-category/README.md"), encoding="utf-8")
    (t / "categories/create-category/README.md").write_text(page("Створення категорії", "basic/guide.md"), encoding="utf-8")
    (t / "receipts/README.md").write_text(page("Чеки", "create-receipt-manually/README.md"), encoding="utf-8")
    (t / "receipts/create-receipt-manually/README.md").write_text(page("Створення чека вручну", "basic/guide.md"), encoding="utf-8")
    (t / "Skarb - User Guide.md").unlink()
    rc, out = run(VALIDATE, t, "--embed", "markdown", "--video")
    check("validator green after the README pages", rc == 0, out)

    rc, out = run(MIGRATE, t)
    check("second run is a no-op", rc == 0 and "nothing to do" in out, out)

with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    build(t)
    rc, out = run(MIGRATE, t, "--map", "create-category=Categories/create/basic")
    check("bad name refused", rc == 1 and "kebab-case" in out and (t / "Flow - Створення категорії.md").exists(), out)

with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    build(t)
    (t / CAT).mkdir(parents=True)
    (t / CAT / "guide.md").write_text("# x\n", encoding="utf-8")
    rc, out = run(MIGRATE, t)
    check("existing destination refused, nothing moved",
          rc == 1 and "destination exists" in out and (t / "screenshots/create-category").is_dir(), out)

with tempfile.TemporaryDirectory() as tmp:
    vault = Path(tmp)
    (vault / ".obsidian").mkdir()
    t = vault / "docs"
    t.mkdir()
    build(t)
    for f in t.glob("Flow - *.md"):
        s = f.read_text(encoding="utf-8")
        s = s.replace("![](screenshots/create-category/01-overview-tab-bar.png)",
                      "![[screenshots/create-category/01-overview-tab-bar.png]]")
        s = s.replace("![](screencasts/create-category.webm)", "![[screencasts/create-category.webm]]")
        s = s.replace("[Flow - Створення чека вручну](<Flow - Створення чека вручну.md>)", "[[Flow - Створення чека вручну]]")
        f.write_text(s, encoding="utf-8")
    rc, out = run(MIGRATE, t)
    g = (t / CAT / "guide.md").read_text(encoding="utf-8")
    check("vault: embeds from the vault root", f"![[docs/{CAT}/screenshots/01-overview-tab-bar.png]]" in g
          and f"![[docs/{CAT}/video.webm]]" in g, g)
    check("vault: wikilink to the other guide from the vault root",
          "[[docs/receipt-recognition/create-receipt-manually/basic/guide|Створення чека вручну]]" in g, g)

print(f"migrate-tree: {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
