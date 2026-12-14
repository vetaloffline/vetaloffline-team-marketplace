#!/usr/bin/env python3
"""Tests for diff-flow.py: action alignment, screenshot matching by state, pixel tolerance, PNG
filters, --apply. Zero dependencies; PNGs are written by hand.
Run: python3 scripts/test-diff-flow.py"""

import json
import random
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

D = Path(__file__).resolve().parent
SCRIPT = D / "diff-flow.py"


def png(path: Path, w, h, pixel, filt=0, color=6):
    """Write an 8-bit PNG; pixel(x, y) -> (r, g, b, a). filt = PNG filter used on every row."""
    ch = 4 if color == 6 else 3
    raw, prev = bytearray(), bytes(w * ch)
    for y in range(h):
        line = bytearray()
        for x in range(w):
            line += bytes(pixel(x, y)[:ch])
        if filt == 1:
            enc = bytearray(line[i] - (line[i - ch] if i >= ch else 0) & 0xFF for i in range(len(line)))
        elif filt == 2:
            enc = bytearray((line[i] - prev[i]) & 0xFF for i in range(len(line)))
        elif filt == 3:
            enc = bytearray((line[i] - (((line[i - ch] if i >= ch else 0) + prev[i]) >> 1)) & 0xFF for i in range(len(line)))
        elif filt == 4:
            enc = bytearray()
            for i in range(len(line)):
                a = line[i - ch] if i >= ch else 0
                b, c = prev[i], prev[i - ch] if i >= ch else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                enc.append((line[i] - pr) & 0xFF)
        else:
            enc = line
        raw += bytes([filt]) + enc
        prev = bytes(line)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, color, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b""))


def base(x, y):
    return ((x * 7 + y * 3) % 256, (x * y) % 256, (y * 11) % 256, 255)


def with_box(x0, y0, x1, y1):
    return lambda x, y: (229, 38, 43, 255) if x0 <= x < x1 and y0 <= y < y1 else base(x, y)


def journal(path: Path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def run(t: Path, *extra):
    r = subprocess.run([sys.executable, "-I", str(SCRIPT), str(t / "old.jsonl"), str(t / "new.jsonl"),
                        str(t / "old"), str(t / "new"), "--json", *extra], capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError(f"exit {r.returncode}: {r.stderr}")
    return json.loads(r.stdout)


A = lambda seq, step, loc, **kw: dict(seq=seq, action=kw.pop("action", "click"), step=step, locator=loc, **kw)
S = lambda seq, f: dict(seq=seq, action="screenshot", file=f)

passed = failed = 0


def case(name, fn):
    global passed, failed
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "old").mkdir()
        (t / "new").mkdir()
        try:
            fn(t)
            passed += 1
        except AssertionError as e:
            failed += 1
            print(f"FAIL {name}: {e}")


def unchanged(t):
    rows = [S(1, "01-list.png"), A(2, 1, "getByRole('button', { name: 'Add' })"), S(3, "02-form.png")]
    journal(t / "old.jsonl", rows)
    journal(t / "new.jsonl", rows)
    for d in ("old", "new"):
        png(t / d / "01-list.png", 40, 30, base)
        png(t / d / "02-form.png", 40, 30, with_box(5, 5, 9, 9))
    p = run(t)
    assert p["video"] == "keep" and p["unchanged"], p
    assert [r["status"] for r in p["screenshots"]] == ["same", "same"], p["screenshots"]
    assert p["steps_to_rewrite"] == [], p


def inserted_step(t):
    journal(t / "old.jsonl", [A(1, 1, "getByRole('button', { name: 'Add' })"),
                              A(2, 2, "getByRole('button', { name: 'Save' })")])
    journal(t / "new.jsonl", [A(1, 1, "getByRole('button', { name: 'Add' })"),
                              A(2, 2, "getByLabel('Emoji')", action="fill", value="☕"),
                              A(3, 3, "getByRole('button', { name: 'Save' })")])
    png(t / "old" / "01-list.png", 20, 20, base)
    png(t / "new" / "01-list.png", 20, 20, base)
    png(t / "new" / "02-emoji-picked.png", 20, 20, with_box(1, 1, 5, 5))
    p = run(t)
    st = [a["status"] for a in p["actions"]]
    assert st == ["same", "added", "same"], st
    assert p["steps_to_rewrite"] == [2], p["steps_to_rewrite"]
    shots = {r["state"]: r["status"] for r in p["screenshots"]}
    assert shots == {"list": "same", "emoji-picked": "added"}, shots
    assert p["video"] == "re-record"


def changed_and_removed(t):
    journal(t / "old.jsonl", [A(1, 1, "getByRole('button', { name: 'Add' })"),
                              A(2, 2, "getByRole('button', { name: 'Next' })"),
                              A(3, 3, "getByRole('button', { name: 'Save' })")])
    journal(t / "new.jsonl", [A(1, 1, "getByRole('button', { name: 'Add category' })"),
                              A(2, 2, "getByRole('button', { name: 'Save' })")])
    p = run(t)
    st = [(a["status"], a["step"]) for a in p["actions"]]
    assert ("changed", 1) in st and ("removed", 2) in st and ("same", 2) in st, st
    assert p["steps_to_rewrite"] == [1, 2], p["steps_to_rewrite"]


def renumbered_state_matches(t):
    png(t / "old" / "03-saved.png", 20, 20, base)
    png(t / "new" / "04-saved.png", 20, 20, base)
    png(t / "old" / "02-gone.png", 20, 20, base)
    journal(t / "old.jsonl", [])
    journal(t / "new.jsonl", [])
    p = run(t)
    rows = {r["state"]: (r["status"], r["old"], r["new"]) for r in p["screenshots"]}
    assert rows["saved"] == ("same", "03-saved.png", "04-saved.png"), rows
    assert rows["gone"] == ("removed", "02-gone.png", None), rows


def tolerance(t):
    # 1 pixel of 100x100 = 0.01% → same; a 10x10 box = 1% → changed.
    png(t / "old" / "01-a.png", 100, 100, base)
    png(t / "new" / "01-a.png", 100, 100, with_box(50, 50, 51, 51))
    png(t / "old" / "02-b.png", 100, 100, base)
    png(t / "new" / "02-b.png", 100, 100, with_box(10, 10, 20, 20))
    png(t / "old" / "03-c.png", 100, 100, base)
    png(t / "new" / "03-c.png", 100, 80, base)
    journal(t / "old.jsonl", [])
    journal(t / "new.jsonl", [])
    rows = {r["state"]: r["status"] for r in run(t)["screenshots"]}
    assert rows == {"a": "same", "b": "changed", "c": "changed"}, rows


def filters_decode_equal(t):
    # The same image written with each PNG filter must compare as identical.
    for f in range(5):
        png(t / "old" / f"0{f + 1}-f{f}.png", 23, 17, base, filt=0)
        png(t / "new" / f"0{f + 1}-f{f}.png", 23, 17, base, filt=f)
    png(t / "old" / "06-rgb.png", 23, 17, base, filt=4, color=2)
    png(t / "new" / "06-rgb.png", 23, 17, base, filt=1, color=2)
    journal(t / "old.jsonl", [])
    journal(t / "new.jsonl", [])
    rows = run(t)["screenshots"]
    assert all(r["status"] == "same" and r["how"].startswith("pixels") for r in rows), rows


def apply_keeps_old_bytes(t):
    png(t / "old" / "01-list.png", 20, 20, base, filt=0)
    png(t / "new" / "01-list.png", 20, 20, base, filt=2)        # same pixels, other bytes
    png(t / "old" / "02-form.png", 20, 20, base)
    png(t / "new" / "03-form.png", 20, 20, with_box(0, 0, 20, 20))
    png(t / "new" / "02-name-filled.png", 20, 20, with_box(0, 0, 3, 3))
    png(t / "old" / "04-old-only.png", 20, 20, base)
    old_list = (t / "old" / "01-list.png").read_bytes()
    journal(t / "old.jsonl", [A(1, 1, "x")])
    journal(t / "new.jsonl", [A(1, 1, "x"), A(2, 2, "y")])
    p = run(t, "--apply")
    names = sorted(f.name for f in (t / "old").iterdir())
    assert names == ["01-list.png", "02-name-filled.png", "03-form.png"], names
    assert (t / "old" / "01-list.png").read_bytes() == old_list, "same screenshot should keep old bytes"
    assert (t / "old" / "03-form.png").read_bytes() == (t / "new" / "03-form.png").read_bytes()
    assert (t / "old.jsonl").read_text() == (t / "new.jsonl").read_text()
    assert p.get("applied") is True


def first_walk(t):
    journal(t / "new.jsonl", [A(1, 1, "x")])
    png(t / "new" / "01-a.png", 10, 10, base)
    p = run(t)
    assert p["first_walk"] and p["video"] == "re-record", p


def caption_change_rerecords(t):
    journal(t / "old.jsonl", [A(1, 1, "x", caption="Open the form")])
    journal(t / "new.jsonl", [A(1, 1, "x", caption="Відкриваємо форму")])
    p = run(t)
    assert p["video"] == "re-record" and p["steps_to_rewrite"] == [], p


def bad_journal(t):
    (t / "old.jsonl").write_text("{not json\n")
    journal(t / "new.jsonl", [])
    r = subprocess.run([sys.executable, "-I", str(SCRIPT), str(t / "old.jsonl"), str(t / "new.jsonl"),
                        str(t / "old"), str(t / "new")], capture_output=True, text=True)
    assert r.returncode == 1 and "invalid JSON" in (r.stdout + r.stderr), (r.returncode, r.stdout, r.stderr)


random.seed(1)
for n, f in [("unchanged", unchanged), ("inserted step", inserted_step),
             ("changed and removed", changed_and_removed), ("renumbered state", renumbered_state_matches),
             ("tolerance", tolerance), ("png filters", filters_decode_equal),
             ("apply keeps old bytes", apply_keeps_old_bytes), ("first walk", first_walk),
             ("bad journal", bad_journal), ("caption change", caption_change_rerecords)]:
    case(n, f)
print(f"diff-flow: {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
