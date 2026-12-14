#!/usr/bin/env python3
"""Compare a fresh walk of a flow with the documented one and say what to update.

Usage:
    diff-flow.py <old-journal> <new-journal> <old-shots-dir> <new-shots-dir> [--apply] [--json]

<old-*> is what the doc shows now (`.docgen/journals/<slug>.jsonl`, `<slug>/screenshots/`; `<slug>` = `<feature>/<case>/<variant>`);
<new-*> is the walk just made into the staging area (`.docgen/next/<slug>/journal.jsonl`,
`.docgen/next/<slug>/screenshots/`). See references/update.md.

What it decides, mechanically, so the agent does not guess:
- actions: the journal's actions (screenshots excluded) are aligned as sequences by their key —
  action + locator (or css) + url/value/key — so a step inserted in the middle does not mark
  every later step as changed. Each is `same`, `changed` (same position in the aligned run, other
  key), `added` or `removed`.
- screenshots: matched by STATE name (the file name without its `NN-` prefix), never by number.
  A matched pair is compared pixel by pixel: `same` when at most --tolerance of the pixels
  differ by more than 24 in any channel (default 0.0002 = 0.02%, ~75 px of a 780px shot: stray
  antialiasing passes, a changed label, button or badge number does not); otherwise `changed`. Unmatched new states are
  `added`, unmatched old ones `removed`. A PNG this script cannot decode (interlaced, palette,
  16-bit) is compared by bytes and the result says so.
- video: `keep` when every action, its caption and every screenshot are `same`, else `re-record`.

--apply makes the screenshot dir match the new walk: `same` keeps the old file's bytes (no git
churn) under the new number, `changed`/`added` take the new file, `removed` are deleted, and the
new journal replaces the old one. The doc text is NOT touched — the plan names the steps to rewrite.

Output: a readable plan (default) or JSON (--json). Exit 0 = compared (and applied); 1 = an input
is missing or invalid; 2 = usage.
"""

import argparse
import difflib
import json
import re
import shutil
import struct
import sys
import zlib
from pathlib import Path

NAME_RE = re.compile(r"^(\d{2})-([a-z0-9-]+)\.png$")


# ---------------------------------------------------------------- journals
def load_journal(path: Path):
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as err:
            raise SystemExit(f"ERROR: {path}:{n}: invalid JSON ({err.msg})")
        if not isinstance(row, dict) or "action" not in row:
            raise SystemExit(f"ERROR: {path}:{n}: not a journal entry")
        rows.append(row)
    return rows


def action_key(row):
    target = row.get("locator") or row.get("css") or ""
    extra = row.get("url") or row.get("value") or row.get("key") or ""
    return f"{row['action']}|{target}|{extra}"


def diff_actions(old_rows, new_rows):
    def steps(rows):  # cleanup actions are not guide steps
        return [r for r in rows if r["action"] != "screenshot" and r.get("cleanup") is not True]
    old, new = steps(old_rows), steps(new_rows)
    ok, nk = [action_key(r) for r in old], [action_key(r) for r in new]
    out = []
    sm = difflib.SequenceMatcher(a=ok, b=nk, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for i, j in zip(range(i1, i2), range(j1, j2)):
                out.append(("same", old[i], new[j]))
            continue
        pairs = min(i2 - i1, j2 - j1) if tag == "replace" else 0
        for k in range(pairs):
            out.append(("changed", old[i1 + k], new[j1 + k]))
        for i in range(i1 + pairs, i2):
            out.append(("removed", old[i], None))
        for j in range(j1 + pairs, j2):
            out.append(("added", None, new[j]))
    return out


# ---------------------------------------------------------------- PNG pixels (no dependencies)
def png_pixels(path: Path):
    """(width, height, channels, rows-of-bytes) for 8-bit non-interlaced gray/RGB/RGBA, else None."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos, idat, ihdr = 8, [], None
    while pos + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + length]
        if ctype == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", chunk)
        elif ctype == b"IDAT":
            idat.append(chunk)
        elif ctype == b"IEND":
            break
        pos += 12 + length
    if not ihdr:
        return None
    w, h, depth, color, _, _, interlace = ihdr
    channels = {0: 1, 2: 3, 4: 2, 6: 4}.get(color)
    if depth != 8 or interlace or channels is None:
        return None
    raw = zlib.decompress(b"".join(idat))
    stride, bpp = w * channels, channels
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        ftype, line = raw[p], bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        if ftype == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b, c = prev[i], prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        rows.append(bytes(line))
        prev = line
    return w, h, channels, rows


def compare_png(a: Path, b: Path, tolerance: float):
    """('same'|'changed', how) — how = 'pixels 0.03%' or 'bytes'."""
    pa, pb = png_pixels(a), png_pixels(b)
    if pa is None or pb is None:
        return ("same" if a.read_bytes() == b.read_bytes() else "changed"), "bytes"
    if pa[:3] != pb[:3]:
        return "changed", f"size {pa[0]}x{pa[1]} → {pb[0]}x{pb[1]}"
    w, h, ch, ra = pa
    rb = pb[3]
    color = min(ch, 3)
    diff = 0
    for la, lb in zip(ra, rb):
        if la == lb:
            continue
        for x in range(0, w * ch, ch):
            if any(abs(la[x + k] - lb[x + k]) > 24 for k in range(color)):
                diff += 1
    share = diff / float(w * h)
    return ("same" if share <= tolerance else "changed"), f"pixels {share * 100:.2f}%"


# ---------------------------------------------------------------- screenshots
def shots(d: Path):
    found = {}
    for f in sorted(d.glob("*.png")) if d.is_dir() else []:
        m = NAME_RE.match(f.name)
        if m:
            found[m.group(2)] = f
    return found


def diff_shots(old_dir: Path, new_dir: Path, tolerance: float):
    old, new = shots(old_dir), shots(new_dir)
    out = []
    for state, nf in new.items():
        of = old.get(state)
        if of is None:
            out.append({"state": state, "status": "added", "old": None, "new": nf.name, "how": ""})
            continue
        status, how = compare_png(of, nf, tolerance)
        out.append({"state": state, "status": status, "old": of.name, "new": nf.name, "how": how})
    for state, of in old.items():
        if state not in new:
            out.append({"state": state, "status": "removed", "old": of.name, "new": None, "how": ""})
    order = {r["new"]: i for i, r in enumerate(sorted((r for r in out if r["new"]), key=lambda r: r["new"]))}
    out.sort(key=lambda r: (order.get(r["new"], 10_000), r["old"] or ""))
    return out


def apply(plan, old_journal: Path, new_journal: Path, old_dir: Path, new_dir: Path):
    stage = old_dir.parent / f".{old_dir.name}.apply"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    for r in plan["screenshots"]:
        if r["status"] == "removed":
            continue
        src = (old_dir / r["old"]) if r["status"] == "same" else (new_dir / r["new"])
        shutil.copy2(src, stage / r["new"])
    if old_dir.exists():
        shutil.rmtree(old_dir)
    stage.rename(old_dir)
    old_journal.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(new_journal, old_journal)


def describe(row):
    if row is None:
        return "—"
    s = f"#{row.get('seq', '?')} {row['action']}"
    if row.get("step") is not None:
        s += f" (step {row['step']})"
    target = row.get("locator") or row.get("css") or row.get("url") or ""
    if target:
        s += f" {target}"
    if row.get("value") is not None:
        s += f" = {row['value']!r}"
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("old_journal")
    ap.add_argument("new_journal")
    ap.add_argument("old_shots")
    ap.add_argument("new_shots")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--tolerance", type=float, default=0.0002)
    a = ap.parse_args()

    oj, nj, od, nd = Path(a.old_journal), Path(a.new_journal), Path(a.old_shots), Path(a.new_shots)
    for p in (nj, nd):
        if not p.exists():
            print(f"ERROR: not found: {p}", file=sys.stderr)
            return 1
    old_rows = load_journal(oj) if oj.exists() else []
    new_rows = load_journal(nj)

    actions = diff_actions(old_rows, new_rows)
    screenshots = diff_shots(od, nd, a.tolerance)
    captions_same = all((o or {}).get("caption") == (n or {}).get("caption") for s, o, n in actions if s == "same")
    unchanged = (captions_same and all(s == "same" for s, _, _ in actions)
                 and all(r["status"] == "same" for r in screenshots))
    plan = {
        "first_walk": not oj.exists(),
        "actions": [
            {"status": s, "old": o, "new": n,
             "step": (n or o).get("step")} for s, o, n in actions
        ],
        "screenshots": screenshots,
        "steps_to_rewrite": sorted({(n or o).get("step") for s, o, n in actions
                                     if s != "same" and (n or o).get("step") is not None}),
        "video": "keep" if unchanged else "re-record",
        "unchanged": unchanged,
    }
    if a.apply:
        apply(plan, oj, nj, od, nd)
        plan["applied"] = True

    if a.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0
    counts = {}
    for s, _, _ in actions:
        counts[s] = counts.get(s, 0) + 1
    print("ACTIONS  " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    for s, o, n in actions:
        if s != "same":
            print(f"  {s:8} {describe(o)}  →  {describe(n)}")
    print("SCREENSHOTS")
    for r in screenshots:
        print(f"  {r['status']:8} {r['old'] or '—'} → {r['new'] or '—'}" + (f"  ({r['how']})" if r["how"] else ""))
    print(f"STEPS TO REWRITE  {plan['steps_to_rewrite'] or 'none (only screenshots, if any)'}")
    print(f"VIDEO  {plan['video']}")
    if a.apply:
        print(f"APPLIED  {od} now matches the new walk; {oj} replaced")
    return 0


if __name__ == "__main__":
    sys.exit(main())
