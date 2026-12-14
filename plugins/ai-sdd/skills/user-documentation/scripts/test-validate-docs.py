#!/usr/bin/env python3
"""Tests for validate-docs.py: a guide in Ukrainian passes, and each invariant fails on its own.
Run: python3 scripts/test-validate-docs.py"""

import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "validate-docs.py"


def png(path: Path, w=780, h=487):
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\xff" * (w * 3) for _ in range(h))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


FLOW = """# Flow - Створення категорії

Ця інструкція пояснює, як створити власну категорію у Skarb.

---

## Відео

![](screencasts/create-category.webm)
_Увесь флоу; номери в рамках збігаються з кроками._

---

## Крок 1: Відкрийте категорії

Натисніть **"Категорії"** у меню.

![](screenshots/create-category/01-home.png)

---

## Крок 2: Натисніть «Додати»

Відкриється форма.

![](screenshots/create-category/02-categories-list.png)

---

## Пов'язані інструкції

- [Flow - Створення чеку](<Flow - Створення чеку.md>) — коли категорія вже є
"""

OTHER = """# Flow - Створення чеку

Ця інструкція пояснює, як додати чек.

---

## Крок 1: Відкрийте чеки

![](screenshots/create-receipt/01-receipts.png)
"""

INDEX = """# Skarb - User Guide

---

## Інструкції

- [Flow - Створення категорії](<Flow - Створення категорії.md>) — власна категорія
- [Flow - Створення чеку](<Flow - Створення чеку.md>) — новий чек
"""


def build(t: Path, flow=FLOW):
    (t / "Flow - Створення категорії.md").write_text(flow, encoding="utf-8")
    (t / "Flow - Створення чеку.md").write_text(OTHER, encoding="utf-8")
    (t / "Skarb - User Guide.md").write_text(INDEX, encoding="utf-8")
    png(t / "screenshots/create-category/01-home.png")
    png(t / "screenshots/create-category/02-categories-list.png")
    png(t / "screenshots/create-receipt/01-receipts.png")
    (t / "screencasts").mkdir(exist_ok=True)
    (t / "screencasts/create-category.webm").write_bytes(b"\x1aE\xdf\xa3")


def run(t: Path, *args):
    r = subprocess.run([sys.executable, "-I", str(SCRIPT), str(t), "--embed", "markdown", *args],
                       capture_output=True, text=True)
    return r.returncode, r.stdout


passed = failed = 0


def case(name, mutate, rc_exp, needle="", args=()):
    global passed, failed
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        build(t)
        mutate(t)
        rc, out = run(t, *args)
        if rc != rc_exp or (needle and needle not in out):
            failed += 1
            print(f"FAIL {name}: rc={rc} (want {rc_exp}), want {needle!r} in:\n{out}")
        else:
            passed += 1


def edit(old, new):
    def f(t):
        p = t / "Flow - Створення категорії.md"
        p.write_text(p.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    return f


case("ukrainian guide passes", lambda t: None, 0, "0 error(s)")
case("ukrainian guide passes with --video", lambda t: None, 0, "0 error(s)", ("--video",))
case("step gap in Крок", edit("## Крок 2:", "## Крок 3:"), 1, "step-numbering")
case("english Step still counted", edit("## Крок 2:", "## Step 3:"), 1, "step-numbering")
case("broken link in any section", edit("Flow - Створення чеку.md", "Flow - Нема.md"), 1, "related-flows")
case("orphan png", lambda t: png(t / "screenshots/create-category/03-extra.png"), 1, "orphan-png")
case("png wider than 780", lambda t: png(t / "screenshots/create-category/01-home.png", 1280, 800), 1, "png-width")
case("missing video file", lambda t: (t / "screencasts/create-category.webm").unlink(), 1, "screencast")
case("--video with no video embed",
     edit("![](screencasts/create-category.webm)\n", ""), 1, "no doc embeds a .webm", ("--video",))
case("obsidian callout", edit("Відкриється форма.", "> [!note] x"), 1, "no-obsidian-callouts")
print(f"validate-docs: {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
